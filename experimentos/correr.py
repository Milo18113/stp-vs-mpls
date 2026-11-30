#!/usr/bin/env python3
"""Fase 3: mide los dos escenarios N veces y deja los JSON que lee el dashboard.

Uso (desde la raíz del repo, en la VM):
    sudo python3 -m experimentos.correr                    # STP y MPLS, 5 repeticiones de 30 s
    sudo python3 -m experimentos.correr --escenarios mpls --repeticiones 1 --duracion 10
                                                           # prueba rápida de un escenario

Cada repetición arma la red desde cero (construir → preparar → medir → destruir),
así ninguna hereda colas, cachés ARP ni estado TCP de la anterior. Los escenarios
se intercalan (stp 1, mpls 1, stp 2, mpls 2...) para que cualquier cambio de
carga en la VM durante la corrida afecte a los dos por igual. Si una repetición
falla se reintenta una vez, y queda anotado en la bitácora.

Deja en resultados/ (formato en infrastructure/resultados.py):
    stp/rep_01.json ... mpls/rep_05.json   una repetición por archivo
    resumen.json                           media, desviación y CV por escenario
    bitacora_correr.txt                    todo lo que se imprimió
Las repeticiones de una corrida anterior se mueven a <escenario>/anteriores/<fecha>/.
"""

import argparse
import datetime
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable

from mininet.log import setLogLevel

from experimentos.config import DIR_RESULTADOS, DURACION_IPERF_S, REPETICIONES
from experimentos.domain.estadistica import resumir
from experimentos.domain.modelos import ESCENARIOS, Repeticion, ResumenEscenario
from experimentos.infrastructure import resultados
from experimentos.infrastructure.archivos import entregar_a_usuario
from experimentos.infrastructure.bitacora import Bitacora
from experimentos.infrastructure.escenarios.base import Escenario
from experimentos.infrastructure.escenarios.mpls import EscenarioMpls
from experimentos.infrastructure.escenarios.stp import EscenarioStp
from experimentos.infrastructure.medicion import medir

FABRICAS: dict[str, Callable[[], Escenario]] = {'stp': EscenarioStp, 'mpls': EscenarioMpls}
INTENTOS = 2
PAUSA_ENTRE_REPETICIONES_S = 2
HERRAMIENTAS = {'stp': ['ovs-vsctl'], 'mpls': ['modprobe']}


def medir_repeticion(bitacora: Bitacora, nombre: str, numero: int,
                     duracion_s: int) -> Repeticion | None:
    """Arma la red, mide y la destruye. Devuelve None si falla en todos los intentos."""
    for intento in range(1, INTENTOS + 1):
        inicio = time.monotonic()
        try:
            with FABRICAS[nombre]() as escenario:
                listo = time.monotonic() - inicio
                repeticion = medir(escenario, numero, duracion_s)
        except Exception as error:  # una repetición fallida no debe tirar las demás
            bitacora.log(f'  intento {intento} de {INTENTOS} falló: '
                         f'{type(error).__name__}: {error}')
            subprocess.run(['mn', '-c'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            continue
        flujos = '  '.join(f'{f.flujo}: {f.mbps_recibidos:6.2f} Mbps ({f.retransmisiones} retr.)'
                           for f in repeticion.flujos)
        bitacora.log(f'  {flujos}  | suma {repeticion.suma_mbps:6.2f} Mbps'
                     f' | RTT {repeticion.latencia.rtt_promedio_ms:7.1f} ms'
                     f' | red lista en {listo:.0f} s')
        bitacora.guardar(f'  metadatos: {repeticion.metadatos}')
        return repeticion
    return None


def mostrar_resumen(bitacora: Bitacora, resumenes: dict[str, ResumenEscenario]) -> None:
    bitacora.log(f"  {'escenario':<10}{'flujo A':>16}{'flujo B':>16}{'suma':>18}{'RTT (ms)':>18}")
    for nombre, resumen in resumenes.items():
        a, b = (resumen.mbps_por_flujo.get(f) for f in ('A', 'B'))
        celdas = [f'{e.media:7.2f} ± {e.desviacion:5.2f}' if e else '-' for e in (a, b)]
        suma, rtt = resumen.suma_mbps, resumen.rtt_promedio_ms
        bitacora.log(f'  {nombre:<10}{celdas[0]:>16}{celdas[1]:>16}'
                     f'{suma.media:10.2f} ± {suma.desviacion:5.2f}'
                     f'{rtt.media:10.1f} ± {rtt.desviacion:5.1f}')
        bitacora.log(f'  {"":<10}CV de la suma: {suma.cv_pct:.1f} %  (n = {suma.n})')
    if 'stp' in resumenes and 'mpls' in resumenes and resumenes['stp'].suma_mbps.media:
        razon = resumenes['mpls'].suma_mbps.media / resumenes['stp'].suma_mbps.media
        bitacora.log(f'  MPLS aprovecha {razon:.2f} veces la capacidad que aprovecha STP')


def main() -> None:
    parser = argparse.ArgumentParser(description='Fase 3: medición de STP y MPLS')
    parser.add_argument('--escenarios', nargs='+', choices=ESCENARIOS, default=list(ESCENARIOS),
                        help='escenarios a medir (por defecto: stp mpls)')
    parser.add_argument('--repeticiones', type=int, default=REPETICIONES,
                        help=f'repeticiones por escenario (por defecto {REPETICIONES})')
    parser.add_argument('--duracion', type=int, default=DURACION_IPERF_S,
                        help=f'segundos de cada flujo iperf3 (por defecto {DURACION_IPERF_S})')
    args = parser.parse_args()
    if args.repeticiones < 1 or args.duracion < 5:
        parser.error('se necesita al menos 1 repetición y 5 s de duración')

    if os.geteuid() != 0:
        sys.exit('Ejecuta con sudo: sudo python3 -m experimentos.correr')
    necesarias = ['mn', 'iperf3', 'ping', 'ss', 'ethtool'] + [h for e in args.escenarios
                                                             for h in HERRAMIENTAS[e]]
    for herramienta in necesarias:
        if not shutil.which(herramienta):
            sys.exit(f'Falta {herramienta}. Corran: sudo bash etapa1/verificar_entorno.sh')

    setLogLevel('warning')
    # Limpia restos de una corrida interrumpida (interfaces, bridges, procesos)
    subprocess.run(['mn', '-c'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    DIR_RESULTADOS.mkdir(parents=True, exist_ok=True)
    fallidas: list[str] = []

    with Bitacora(DIR_RESULTADOS / 'bitacora_correr.txt') as bitacora:
        bitacora.log(f'Fase 3 - medición | {datetime.datetime.now():%Y-%m-%d %H:%M:%S}')
        bitacora.log(f'  escenarios: {", ".join(args.escenarios)} | '
                     f'{args.repeticiones} repeticiones | {args.duracion} s por flujo')
        for nombre in args.escenarios:
            archivadas = resultados.archivar_anteriores(nombre)
            if archivadas:
                bitacora.log(f'  repeticiones anteriores de {nombre} movidas a {archivadas}')

        for numero in range(1, args.repeticiones + 1):
            for nombre in args.escenarios:
                bitacora.titulo(f'{nombre.upper()} · repetición {numero} de {args.repeticiones}')
                repeticion = medir_repeticion(bitacora, nombre, numero, args.duracion)
                if repeticion is None:
                    fallidas.append(f'{nombre} {numero}')
                else:
                    bitacora.log(f'  -> {resultados.guardar_repeticion(repeticion)}')
                time.sleep(PAUSA_ENTRE_REPETICIONES_S)

        # El resumen incluye también los escenarios que no se corrieron ahora pero
        # ya tienen repeticiones guardadas con la misma duración (ej. STP ayer, MPLS hoy).
        bitacora.titulo('Resumen (media ± desviación estándar)')
        resumenes = {}
        for nombre in ESCENARIOS:
            repeticiones = resultados.leer_repeticiones(nombre)
            if not repeticiones:
                continue
            duraciones = {r.duracion_s for r in repeticiones}
            if duraciones != {args.duracion}:
                bitacora.log(f'  se omite {nombre}: sus repeticiones guardadas son de '
                             f'{sorted(duraciones)} s y esta corrida es de {args.duracion} s')
                continue
            resumenes[nombre] = resumir(repeticiones)
        if resumenes:
            mostrar_resumen(bitacora, resumenes)
            bitacora.log(f'\n  -> {resultados.guardar_resumen(resumenes, args.duracion)}')
        if fallidas:
            bitacora.log(f'\n  Repeticiones que fallaron: {", ".join(fallidas)}')

    entregar_a_usuario(DIR_RESULTADOS)
    sys.exit(1 if fallidas or not resumenes else 0)


if __name__ == '__main__':
    main()

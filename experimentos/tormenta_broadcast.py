#!/usr/bin/env python3
"""Fase 1: demo breve de la tormenta de broadcast, solo dentro de Mininet.

Arma la topología de STP dos veces y en las dos hace lo mismo: H1 envía UN solo
ARP broadcast (arping a una IP que no existe, así nadie responde) y se cuentan
los paquetes que envían los puertos de los switches durante 5 s.

    Sin STP: el núcleo tiene un ciclo (s1-s2-s4-s3-s1). Una trama Ethernet no
             tiene TTL, así que el broadcast da vueltas sin fin y se multiplica
             en s1 y s4, que lo copian a dos puertos: los contadores no paran.
    Con STP: s4-eth2 está bloqueado, no hay ciclo y el broadcast llega una sola
             vez a cada switch: los contadores casi no se mueven (solo las BPDU).

Uso (desde la raíz del repo, en la VM):
    sudo python3 -m experimentos.tormenta_broadcast

Todo pasa dentro de Mininet: switches y enlaces virtuales, sin la red física de
la VM. La red sin STP se destruye a los 5 s, y eso corta la tormenta.

Tramas automáticas: al levantar las interfaces, el sistema envía tramas de
broadcast o multicast por su cuenta. Sin STP, cualquiera de ellas basta para
desatar la tormenta, incluso antes del arping. Para reducirlas, el script apaga
IPv6 en las interfaces nuevas mientras corre y al final devuelve los valores
originales. Aun así, en la VM (2 dic) se coló un Neighbor Advertisement de IPv6
a todos los nodos (ff02::1) y desató la tormenta antes del arping. Por eso,
sin STP, el script captura unas tramas en s2 durante la tormenta, para mostrar
qué es lo que da vueltas, y el resumen indica si empezó antes del arping.

Deja en resultados/tormenta/: tabla.txt, resumen.json y bitacora.txt.
"""

import datetime
import json
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from mininet.log import setLogLevel

from experimentos.config import DIR_RESULTADOS
from experimentos.domain.parseo import paquetes_enviados
from experimentos.infrastructure.archivos import entregar_a_usuario
from experimentos.infrastructure.bitacora import Bitacora
from experimentos.infrastructure.escenarios.stp import EscenarioStp

DIR_SALIDA = DIR_RESULTADOS / 'tormenta'
SWITCHES = ('s1', 's2', 's3', 's4')
IP_INEXISTENTE = '10.0.0.99'   # en la subred de STP, pero nadie la tiene: nadie responde el ARP
SEGUNDOS_ANTES = 2             # línea base antes del arping
SEGUNDOS_DESPUES = 5
TRAMAS_A_CAPTURAR = 10      # durante la tormenta, para ver qué trama da vueltas
# Umbrales del veredicto (paquetes en los 5 s posteriores al arping). Con STP solo
# hay BPDU (una cada 2 s por puerto designado) y el ARP, que cruza cada enlace una vez.
TORMENTA_MINIMA = 10_000
ESTABLE_MAXIMO = 200

# Apagar IPv6 en las interfaces que se creen mientras corre el script. Con
# devconf_inherit_init_net=1, los namespaces nuevos (los hosts) copian la
# configuración del namespace raíz en vez de usar los valores por defecto.
AJUSTES_IPV6 = {
    'net/core/devconf_inherit_init_net': '1',
    'net/ipv6/conf/default/disable_ipv6': '1',
}


@dataclass(frozen=True)
class Caso:
    """Contadores de una prueba: segundo (0 = arping) → paquetes enviados por cada switch."""

    nombre: str
    stp_activo: bool
    muestras: dict[int, dict[str, int]]

    def total(self, segundo: int) -> int:
        """Paquetes enviados por s1-s4 en conjunto, acumulados hasta ese segundo."""
        return sum(self.muestras[segundo].values())

    @property
    def paquetes_antes(self) -> int:
        """Paquetes en los 2 s previos al arping. Si ya es enorme, la tormenta empezó antes."""
        return self.total(0) - self.total(-SEGUNDOS_ANTES)

    @property
    def paquetes_despues(self) -> int:
        """Paquetes en los 5 s posteriores al arping: la cifra que se compara con los umbrales."""
        return self.total(SEGUNDOS_DESPUES) - self.total(0)

    def a_dict(self) -> dict[str, object]:
        """El caso como diccionario para resumen.json (los segundos pasan a texto)."""
        return {'caso': self.nombre, 'stp_activo': self.stp_activo,
                'paquetes_antes': self.paquetes_antes, 'paquetes_despues': self.paquetes_despues,
                'muestras': {str(s): c for s, c in self.muestras.items()}}


@contextmanager
def ipv6_apagado_en_interfaces_nuevas() -> Iterator[None]:
    """Apaga IPv6 en las interfaces nuevas y restaura los valores al salir, aunque algo falle.

    Solo cambia valores por defecto: las interfaces que ya existían en la VM no se tocan.
    """
    originales: dict[Path, str] = {}
    try:
        for clave, valor in AJUSTES_IPV6.items():
            ruta = Path('/proc/sys') / clave
            if ruta.exists():  # un kernel sin IPv6 no tiene estos archivos
                originales[ruta] = ruta.read_text().strip()
                ruta.write_text(valor)
        yield
    finally:
        for ruta, valor in originales.items():
            ruta.write_text(valor)


def paquetes_por_switch() -> dict[str, int]:
    """Paquetes enviados por los puertos de cada switch, acumulados desde que se creó.

    Los puertos de OVS viven en el namespace raíz, así que basta con leer el
    /proc/net/dev de este proceso.
    """
    totales = dict.fromkeys(SWITCHES, 0)
    for interfaz, paquetes in paquetes_enviados(Path('/proc/net/dev').read_text()).items():
        switch = interfaz.split('-')[0]
        if switch in totales:
            totales[switch] += paquetes
    return totales


def enviar_un_broadcast(bitacora: Bitacora, escenario: EscenarioStp) -> None:
    """Un solo ARP broadcast desde H1 hacia una IP que nadie tiene."""
    intf = escenario.host('h1').defaultIntf().name
    bitacora.ejecutar(escenario.host('h1'), f'arping -c 1 -w 1 -I {intf} {IP_INEXISTENTE}')


def capturar_tramas(bitacora: Bitacora, escenario: EscenarioStp) -> list[str]:
    """Unas tramas del enlace s2 → s4: muestran qué es lo que da vueltas en la tormenta."""
    intf = escenario.interfaz_hacia('s2', 's4')
    # Los puertos de OVS están en el namespace raíz: tcpdump corre directo, sin nodo.cmd
    salida = subprocess.run(['timeout', '3', 'tcpdump', '-i', intf, '-nn', '-e',
                             '-c', str(TRAMAS_A_CAPTURAR)],
                            capture_output=True, text=True).stdout
    tramas = [linea for linea in salida.splitlines() if linea.strip()]
    bitacora.log(f'  Tramas capturadas en {intf} durante la tormenta:')
    for trama in tramas:
        bitacora.log(f'    {trama}')
    return tramas


def probar(bitacora: Bitacora, stp_activo: bool) -> tuple[Caso, list[str]]:
    """Arma la red, toma la línea base, envía el broadcast y cuenta durante 5 s."""
    caso = 'con STP' if stp_activo else 'sin STP'
    bitacora.titulo(f'{caso.upper()}: un ARP broadcast desde H1 a {IP_INEXISTENTE}')
    muestras: list[tuple[int, dict[str, int]]] = []
    with EscenarioStp(stp_activo=stp_activo) as escenario:
        if stp_activo:
            estado = escenario.estado_final
            bitacora.log(f'  STP convergió en {escenario.segundos_convergencia} s | raíz: '
                         f'{estado.raiz if estado else "?"} | bloqueados: '
                         f'{estado.bloqueados if estado else "?"}')
        else:
            bitacora.log('  STP apagado en s1-s4: el núcleo tiene un ciclo')
        for segundo in range(-SEGUNDOS_ANTES, 0):
            muestras.append((segundo, paquetes_por_switch()))
            time.sleep(1)
        muestras.append((0, paquetes_por_switch()))
        enviar_un_broadcast(bitacora, escenario)
        for segundo in range(1, SEGUNDOS_DESPUES + 1):
            time.sleep(1)
            muestras.append((segundo, paquetes_por_switch()))
        tramas = [] if stp_activo else capturar_tramas(bitacora, escenario)
    # Al salir del with la red se destruye, y con ella la tormenta.

    resultado = Caso(caso, stp_activo, dict(muestras))
    for segundo, conteo in muestras:
        marca = '   <- arping' if segundo == 0 else ''
        bitacora.log(f'  t = {segundo:+d} s   total {sum(conteo.values()):>10,}   '
                     + '  '.join(f'{s}: {n:>9,}' for s, n in conteo.items()) + marca)
    despues = resultado.paquetes_despues
    bitacora.log(f'  Paquetes en los {SEGUNDOS_ANTES} s previos: {resultado.paquetes_antes:,} | '
                 f'en los {SEGUNDOS_DESPUES} s después del arping: {despues:,} '
                 f'({despues / SEGUNDOS_DESPUES:,.0f} por segundo)')
    return resultado, tramas


def escribir_tabla(sin_stp: Caso, con_stp: Caso) -> str:
    """Tabla de los contadores totales, segundo a segundo, de los dos casos."""
    lineas = ['Paquetes enviados por los puertos de s1-s4 (acumulados desde que se creó la red)',
              'Estímulo en t = 0: un solo ARP broadcast desde H1 a una IP que nadie tiene', '',
              f"{'t (s)':>6} {'sin STP':>12} {'con STP':>12}"]
    for segundo in range(-SEGUNDOS_ANTES, SEGUNDOS_DESPUES + 1):
        fila = [caso.total(segundo) for caso in (sin_stp, con_stp)]
        marca = '   <- arping' if segundo == 0 else ''
        lineas.append(f'{segundo:>+6d} {fila[0]:>12,} {fila[1]:>12,}{marca}')
    lineas += ['', f"Paquetes en los {SEGUNDOS_DESPUES} s posteriores al arping: "
               f'sin STP {sin_stp.paquetes_despues:,}, con STP {con_stp.paquetes_despues:,}']
    return '\n'.join(lineas) + '\n'


def main() -> None:
    """Corre los dos casos y guarda tabla.txt, resumen.json y bitacora.txt.

    Sale con 0 solo si sin STP hay tormenta y con STP los contadores quedan estables.
    """
    if os.geteuid() != 0:
        sys.exit('Ejecuta con sudo: sudo python3 -m experimentos.tormenta_broadcast')
    paquetes_apt = {'ovs-vsctl': 'openvswitch-switch', 'arping': 'iputils-arping',
                    'tcpdump': 'tcpdump'}
    for herramienta, paquete in paquetes_apt.items():
        if not shutil.which(herramienta):
            sys.exit(f'Falta {herramienta}. Instálalo con: sudo apt install -y {paquete}')

    setLogLevel('warning')
    DIR_SALIDA.mkdir(parents=True, exist_ok=True)
    with Bitacora(DIR_SALIDA / 'bitacora.txt') as bitacora, ipv6_apagado_en_interfaces_nuevas():
        bitacora.log('Fase 1 - tormenta de broadcast | '
                     f'{datetime.datetime.now():%Y-%m-%d %H:%M:%S}')
        sin_stp, tramas = probar(bitacora, stp_activo=False)
        con_stp, _ = probar(bitacora, stp_activo=True)
        empezo_antes = sin_stp.paquetes_antes >= TORMENTA_MINIMA / SEGUNDOS_DESPUES

        tormenta = sin_stp.paquetes_despues >= TORMENTA_MINIMA
        estable = con_stp.paquetes_despues <= ESTABLE_MAXIMO
        tabla = escribir_tabla(sin_stp, con_stp)
        (DIR_SALIDA / 'tabla.txt').write_text(tabla, encoding='utf-8')
        bitacora.titulo('Resultado')
        bitacora.log(tabla)
        bitacora.log(f"  [{'PASA ' if tormenta else 'FALLA'}] Sin STP, un solo broadcast genera"
                     f' más de {TORMENTA_MINIMA:,} paquetes en {SEGUNDOS_DESPUES} s')
        bitacora.log(f"  [{'PASA ' if estable else 'FALLA'}] Con STP, el mismo broadcast deja los"
                     f' contadores estables (≤ {ESTABLE_MAXIMO} paquetes en {SEGUNDOS_DESPUES} s)')
        if empezo_antes:
            bitacora.log(f'  Nota: sin STP la tormenta empezó antes del arping '
                         f'({sin_stp.paquetes_antes:,} paquetes en los {SEGUNDOS_ANTES} s previos):'
                         ' la desató una trama automática del sistema al levantar las interfaces.'
                         ' Las tramas capturadas muestran cuál.')

        resumen = {
            'fecha': datetime.datetime.now().isoformat(timespec='seconds'),
            'estimulo': f'arping -c 1 a {IP_INEXISTENTE} desde h1',
            'segundos_despues': SEGUNDOS_DESPUES,
            'casos': [sin_stp.a_dict(), con_stp.a_dict()],
            'tormenta_empezo_antes_del_arping': empezo_antes,
            'tramas_durante_la_tormenta': tramas,
            'tormenta_sin_stp': tormenta,
            'estable_con_stp': estable,
        }
        (DIR_SALIDA / 'resumen.json').write_text(
            json.dumps(resumen, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        bitacora.log(f'\nResultados en {DIR_SALIDA}')

    entregar_a_usuario(DIR_RESULTADOS)
    sys.exit(0 if tormenta and estable else 1)


if __name__ == '__main__':
    main()

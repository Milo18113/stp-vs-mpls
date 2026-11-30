#!/usr/bin/env python3
"""Fase 2: verifica que el escenario MPLS funciona y que cada flujo va por su LSP.

Es el paso C de la etapa 1, ahora sobre `EscenarioMpls` (el mismo que mide
correr.py), y el equivalente de verificar_stp.py. Comprueba, en orden:

    M1. La configuración (rutas, LSP y sysctl) se aplica sin errores.
    M2. H1 alcanza 10.0.2.11 (flujo A).
    M3. H1 alcanza 10.0.2.12 (flujo B).
    M4. LSP-A por R2: entra con la etiqueta 100 y sale con la 101.
    M5. LSP-B por R3: entra con la etiqueta 200 y sale con la 201.
    M6. Los flujos no se mezclan: nada etiquetado hacia .12 en R2 ni hacia .11 en R3.
    M7. R4 quita las etiquetas: a H2 llega IP sin etiqueta de los dos flujos.
    M8. Los dos flujos TCP a la vez suman más de 15 Mbps, algo imposible con
        un solo camino de 10 Mbps (prueba corta de 5 s con medicion.py).

Uso (desde la raíz del repo):
    sudo python3 -m experimentos.verificar_mpls
    sudo python3 -m experimentos.verificar_mpls --cli        # abre la CLI de Mininet al final
    sudo python3 -m experimentos.verificar_mpls --sin-iperf  # omite M8

Deja en resultados/mpls/verificacion/:
    resumen.json     PASA/FALLA de cada prueba y los LSP configurados
    bitacora.txt     cada comando de configuración y su salida
    capturas/*.pcap  pings en las interfaces de R2, R3 y R4 (para Wireshark)
"""

import argparse
import datetime
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass

from mininet.cli import CLI
from mininet.log import setLogLevel

from experimentos.config import DIR_RESULTADOS
from experimentos.infrastructure import captura
from experimentos.infrastructure.archivos import entregar_a_usuario
from experimentos.infrastructure.bitacora import Bitacora
from experimentos.infrastructure.captura import Captura
from experimentos.infrastructure.escenarios.mpls import (EGRESO, INGRESO, LSPS, MTU_NUCLEO,
                                                        EscenarioMpls, nombre_router)
from experimentos.infrastructure.medicion import medir
from experimentos.topologia import BW_NUCLEO_MBPS, FLUJOS

DIR_SALIDA = DIR_RESULTADOS / 'mpls' / 'verificacion'
PINGS_POR_DESTINO = 5
DURACION_PRUEBA_TCP_S = 5


@dataclass(frozen=True)
class Prueba:
    """Resultado de una comprobación."""

    id: str
    descripcion: str
    esperado: str
    ok: bool
    detalle: str = ''


def registrar(bitacora: Bitacora, pruebas: list[Prueba], prueba: Prueba) -> None:
    pruebas.append(prueba)
    bitacora.log(f"  >> [{'PASA ' if prueba.ok else 'FALLA'}] {prueba.id}: {prueba.descripcion}")
    if not prueba.ok and prueba.detalle:
        bitacora.log(f'     detalle: {prueba.detalle}')


def ping(bitacora: Bitacora, escenario: EscenarioMpls, destino: str) -> float:
    """Hace ping desde H1 y devuelve el porcentaje de pérdida."""
    salida = bitacora.ejecutar(escenario.host('h1'),
                               f'ping -c {PINGS_POR_DESTINO} -i 0.2 -W 1 {destino}', mostrar=False)
    coincidencia = re.search(r'(\d+(?:\.\d+)?)% packet loss', salida)
    perdida = float(coincidencia.group(1)) if coincidencia else 100.0
    bitacora.log(f'  [h1] ping {destino} -> {perdida:.0f} % de pérdida')
    return perdida


def mostrar_configuracion(bitacora: Bitacora, escenario: EscenarioMpls) -> None:
    """Copia los comandos de configuración a la bitácora y muestra las tablas de cada router."""
    bitacora.guardar('\n'.join(f'[{nodo}] $ {comando}\n{salida}'.rstrip()
                               for nodo, comando, salida in escenario.comandos))
    bitacora.log(f'  {len(escenario.comandos)} comandos de configuración (detalle en la bitácora)')
    bitacora.ejecutar(escenario.host(nombre_router(INGRESO)), 'ip route show')
    for lsp in LSPS:
        bitacora.ejecutar(escenario.host(nombre_router(lsp.medio)), 'ip -f mpls route show')
    bitacora.ejecutar(escenario.host(nombre_router(EGRESO)), 'ip -f mpls route show')


def comprobar_lsp(bitacora: Bitacora, escenario: EscenarioMpls, pruebas: list[Prueba]) -> None:
    """Pings a ambos destinos mientras se captura en R2, R3 (entrada y salida) y R4 (hacia H2)."""
    dir_capturas = DIR_SALIDA / 'capturas'
    r1, r4 = nombre_router(INGRESO), nombre_router(EGRESO)
    capturas: dict[str, Captura] = {}
    for lsp in LSPS:
        medio = nombre_router(lsp.medio)
        for vecino in (r1, r4):
            intf = escenario.interfaz_hacia(medio, vecino)
            capturas[intf] = Captura(intf, dir_capturas / f'{intf}.pcap', escenario.host(medio))
    intf_h2 = escenario.interfaz_hacia(r4, 'h2')
    capturas[intf_h2] = Captura(intf_h2, dir_capturas / f'{intf_h2}.pcap', escenario.host(r4))
    captura.iniciar(list(capturas.values()))

    perdidas = {flujo.nombre: ping(bitacora, escenario, escenario.ip_destino(flujo))
                for flujo in FLUJOS}
    captura.detener(list(capturas.values()))
    for intf, cap in capturas.items():
        icmp = captura.contar_paquetes(cap.ruta, 'icmp')
        etiquetados = captura.contar_paquetes(cap.ruta, 'mpls')
        bitacora.log(f"  captura {intf + '.pcap':<14} {icmp:3d} ICMP |"
                     f' {etiquetados:3d} con etiqueta')

    for numero, flujo in enumerate(FLUJOS, start=2):
        destino = escenario.ip_destino(flujo)
        registrar(bitacora, pruebas, Prueba(
            f'M{numero}', f'H1 alcanza {destino} (flujo {flujo.nombre})', '0 % de pérdida',
            perdidas[flujo.nombre] == 0, f'{perdidas[flujo.nombre]:.0f} % de pérdida'))

    def contar(intf: str, filtro: str) -> int:
        return captura.contar_paquetes(capturas[intf].ruta, filtro)

    destinos = {lsp.flujo: escenario.destino_lsp(lsp) for lsp in LSPS}
    cruzados = 0
    for numero, lsp in enumerate(LSPS, start=4):
        medio = nombre_router(lsp.medio)
        entra, sale = escenario.interfaz_hacia(medio, r1), escenario.interfaz_hacia(medio, r4)
        destino = destinos[lsp.flujo]
        n_entra = contar(entra, f'mpls {lsp.push} and icmp and dst host {destino}')
        n_sale = contar(sale, f'mpls {lsp.swap} and icmp and dst host {destino}')
        registrar(bitacora, pruebas, Prueba(
            f'M{numero}', f'LSP-{lsp.flujo} por {medio}: entra con {lsp.push} y sale con'
            f' {lsp.swap}, hacia {destino}', f'pings con {lsp.push} en {entra} y con {lsp.swap}'
            f' en {sale}', n_entra > 0 and n_sale > 0,
            f'{entra} ({lsp.push}): {n_entra}, {sale} ({lsp.swap}): {n_sale}'))
        ajenos = [d for f, d in destinos.items() if f != lsp.flujo]
        cruzados += sum(contar(intf, f'mpls and dst host {d}') for intf in (entra, sale)
                        for d in ajenos)

    registrar(bitacora, pruebas, Prueba(
        'M6', 'Los flujos no se mezclan: cada router del medio solo lleva etiquetas de su LSP',
        '0 paquetes etiquetados hacia el otro destino', cruzados == 0,
        f'paquetes cruzados: {cruzados}'))

    sin_etiqueta = {f: contar(intf_h2, f'icmp and dst host {d}') for f, d in destinos.items()}
    con_etiqueta = contar(intf_h2, 'mpls')
    registrar(bitacora, pruebas, Prueba(
        'M7', f'R4 quita las etiquetas: a H2 ({intf_h2}) llega IP sin etiqueta de los dos flujos',
        'IP hacia .11 y .12, nada con etiqueta',
        all(n > 0 for n in sin_etiqueta.values()) and con_etiqueta == 0,
        f'sin etiqueta: {sin_etiqueta}, con etiqueta: {con_etiqueta}'))


def comprobar_tcp(bitacora: Bitacora, escenario: EscenarioMpls, pruebas: list[Prueba]) -> None:
    """Prueba de humo de la medición: los dos flujos a la vez durante unos segundos."""
    minimo = 1.5 * BW_NUCLEO_MBPS
    try:
        repeticion = medir(escenario, numero=0, duracion_s=DURACION_PRUEBA_TCP_S)
    except RuntimeError as error:
        registrar(bitacora, pruebas, Prueba('M8', 'Los dos flujos TCP a la vez', f'> {minimo:.0f}'
                                            ' Mbps en total', False, str(error)))
        return
    for flujo in repeticion.flujos:
        bitacora.log(f'  iperf3 flujo {flujo.flujo} -> {flujo.ip_destino}: '
                     f'{flujo.mbps_recibidos:.2f} Mbps, {flujo.retransmisiones} retransmisiones')
    bitacora.log(f'  RTT bajo carga: {repeticion.latencia.rtt_promedio_ms:.1f} ms | '
                 f"MB por r2: {repeticion.metadatos.get('mb_por_r2')}, "
                 f"por r3: {repeticion.metadatos.get('mb_por_r3')}")
    registrar(bitacora, pruebas, Prueba(
        'M8', f'Los dos flujos TCP a la vez ({DURACION_PRUEBA_TCP_S} s) suman más de'
        f' {minimo:.0f} Mbps (un solo camino da como máximo {BW_NUCLEO_MBPS})',
        f'> {minimo:.0f} Mbps en total y > {BW_NUCLEO_MBPS / 2:.0f} por flujo',
        repeticion.suma_mbps > minimo
        and all(f.mbps_recibidos > BW_NUCLEO_MBPS / 2 for f in repeticion.flujos),
        f'suma {repeticion.suma_mbps:.2f} Mbps: '
        + ', '.join(f'{f.flujo} = {f.mbps_recibidos:.2f}' for f in repeticion.flujos)))


def version_iproute2() -> str:
    try:
        return subprocess.run(['ip', '-V'], capture_output=True, text=True).stdout.strip()
    except OSError:
        return ''


def main() -> None:
    parser = argparse.ArgumentParser(description='Fase 2: verificación del escenario MPLS')
    parser.add_argument('--cli', action='store_true', help='abre la CLI de Mininet al terminar')
    parser.add_argument('--sin-iperf', action='store_true', help='omite la prueba TCP (M8)')
    args = parser.parse_args()

    if os.geteuid() != 0:
        sys.exit('Ejecuta con sudo: sudo python3 -m experimentos.verificar_mpls')
    herramientas = ['ip', 'tcpdump', 'ethtool', 'modprobe'] + ([] if args.sin_iperf else ['iperf3'])
    for herramienta in herramientas:
        if not shutil.which(herramienta):
            sys.exit(f'Falta {herramienta}. Corran: sudo bash etapa1/verificar_entorno.sh')

    setLogLevel('warning')
    DIR_SALIDA.mkdir(parents=True, exist_ok=True)
    pruebas: list[Prueba] = []
    escenario = EscenarioMpls()

    with Bitacora(DIR_SALIDA / 'bitacora.txt') as bitacora:
        bitacora.log(f'Fase 2 - verificación de MPLS | {datetime.datetime.now():%Y-%m-%d %H:%M:%S}')
        bitacora.log(f'  kernel {platform.release()} | {version_iproute2()}')
        try:
            bitacora.titulo('Construcción: 4 routers Linux y los mismos enlaces que STP')
            try:
                escenario.construir()
                for enlace in escenario.net.links:
                    bitacora.log(f'  {enlace.intf1.name:<10} <-> {enlace.intf2.name}')

                bitacora.titulo(f'M1: configuración (MTU {MTU_NUCLEO} en el núcleo, rutas y LSP)')
                escenario.preparar()
                configurado, detalle = True, ''
            except RuntimeError as error:
                configurado, detalle = False, str(error)
            if escenario.comandos:
                mostrar_configuracion(bitacora, escenario)
            registrar(bitacora, pruebas, Prueba(
                'M1', 'Rutas, LSP y sysctl se aplican sin errores y H1 recibe respuesta de'
                ' .11 y .12',
                'ningún comando con error', configurado, detalle))

            if configurado:
                bitacora.titulo('M2-M7: conectividad y etiquetas de cada LSP')
                comprobar_lsp(bitacora, escenario, pruebas)
                if not args.sin_iperf:
                    bitacora.titulo('M8: los dos flujos TCP a la vez')
                    comprobar_tcp(bitacora, escenario, pruebas)

            if args.cli and escenario._net is not None:
                bitacora.log('\nCLI de Mininet. Pruebe: r2 ip -f mpls route | '
                             'h1 ping -c 3 10.0.2.12 | exit')
                CLI(escenario.net)
        finally:
            escenario.destruir()

            aprobadas = sum(p.ok for p in pruebas)
            bitacora.titulo(f'Resumen: {aprobadas} de {len(pruebas)} pruebas pasan')
            for prueba in pruebas:
                estado = 'PASA' if prueba.ok else 'FALLA'
                bitacora.log(f'  {estado:<6}{prueba.id:<4}{prueba.descripcion}')

            resumen = {
                'fecha': datetime.datetime.now().isoformat(timespec='seconds'),
                'kernel': platform.release(),
                'iproute2': version_iproute2(),
                'mtu_nucleo': MTU_NUCLEO,
                'lsp': [asdict(lsp) for lsp in LSPS],
                'pruebas': [asdict(p) for p in pruebas],
                'aprobadas': aprobadas,
                'total': len(pruebas),
            }
            (DIR_SALIDA / 'resumen.json').write_text(
                json.dumps(resumen, indent=2, ensure_ascii=False), encoding='utf-8')
            bitacora.log(f'\nResultados en {DIR_SALIDA}')

    entregar_a_usuario(DIR_RESULTADOS)
    sys.exit(0 if pruebas and all(p.ok for p in pruebas) else 1)


if __name__ == '__main__':
    main()

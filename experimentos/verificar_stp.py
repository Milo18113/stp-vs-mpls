#!/usr/bin/env python3
"""Fase 1: verifica que el escenario STP funciona y demuestra qué enlace bloquea.

Es el equivalente de la etapa 1 para STP. Comprueba, en orden:

    S1. STP converge (ningún puerto en listening/learning) y cuánto tarda.
    S2. La raíz es s1, como se forzó con las prioridades.
    S3. Hay un solo puerto bloqueado y es el de s4 hacia s3.
    S4. H1 alcanza 10.0.0.11.
    S5. H1 alcanza 10.0.0.12.
    S6. Los pings pasan por s2 y ninguno por s3: un solo camino para todo.

Uso (desde la raíz del repo):
    sudo python3 -m experimentos.verificar_stp
    sudo python3 -m experimentos.verificar_stp --cli    # abre la CLI de Mininet al final

Deja en resultados/stp/verificacion/:
    resumen.json     PASA/FALLA de cada prueba, raíz, puertos y tiempo de convergencia
    bitacora.txt     cada comando y su salida
    stp_show.txt     `ovs-appctl stp/show` de cada switch (para capturas de pantalla)
    capturas/*.pcap  tráfico en las interfaces del núcleo de s2 y s3
"""

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass

from mininet.cli import CLI
from mininet.log import setLogLevel

from experimentos.config import DIR_RESULTADOS
from experimentos.infrastructure import captura, ovs_stp
from experimentos.infrastructure.archivos import entregar_a_usuario
from experimentos.infrastructure.bitacora import Bitacora
from experimentos.infrastructure.captura import Captura
from experimentos.infrastructure.escenarios.stp import PRIORIDADES, EscenarioStp
from experimentos.topologia import FLUJOS

DIR_SALIDA = DIR_RESULTADOS / 'stp' / 'verificacion'
RAIZ_ESPERADA = 's1'
PINGS_POR_DESTINO = 5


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


def ping(bitacora: Bitacora, escenario: EscenarioStp, destino: str) -> float:
    """Hace ping desde H1 y devuelve el porcentaje de pérdida."""
    salida = bitacora.ejecutar(escenario.host('h1'),
                               f'ping -c {PINGS_POR_DESTINO} -i 0.2 -W 1 {destino}', mostrar=False)
    coincidencia = re.search(r'(\d+(?:\.\d+)?)% packet loss', salida)
    perdida = float(coincidencia.group(1)) if coincidencia else 100.0
    bitacora.log(f'  [h1] ping {destino} -> {perdida:.0f} % de pérdida')
    return perdida


def vecinos_por_interfaz(escenario: EscenarioStp) -> dict[str, str]:
    """Para mostrar 's4-eth2 (→ s3)' en vez de solo 's4-eth2'."""
    vecinos = {}
    for enlace in escenario.net.links:
        vecinos[enlace.intf1.name] = enlace.intf2.node.name
        vecinos[enlace.intf2.name] = enlace.intf1.node.name
    return vecinos


def mostrar_arbol(bitacora: Bitacora, escenario: EscenarioStp, estado: ovs_stp.EstadoStp) -> None:
    vecinos = vecinos_por_interfaz(escenario)
    bitacora.log(f'  Raíz: {estado.raiz}   Prioridades: {PRIORIDADES}')
    bitacora.log(f"  {'interfaz':<16}{'rol':<13}{'estado':<12}")
    for puerto in estado.puertos:
        nombre = f'{puerto.interfaz} (→ {vecinos.get(puerto.interfaz, "?")})'
        marca = '   <-- bloqueado' if puerto.estado == 'blocking' else ''
        bitacora.log(f'  {nombre:<16}{puerto.rol:<13}{puerto.estado:<12}{marca}')


def guardar_stp_show(bitacora: Bitacora, escenario: EscenarioStp) -> None:
    textos = [ovs_stp.stp_show(switch.name) for switch in escenario.net.switches]
    (DIR_SALIDA / 'stp_show.txt').write_text('\n'.join(textos), encoding='utf-8')
    bitacora.guardar('\n'.join(textos))
    bitacora.log(f"  `ovs-appctl stp/show` guardado en {DIR_SALIDA / 'stp_show.txt'}")


def comprobar_camino(bitacora: Bitacora, escenario: EscenarioStp,
                     pruebas: list[Prueba]) -> None:
    """Pings a ambos destinos mientras se captura en las interfaces del núcleo de s2 y s3."""
    dir_capturas = DIR_SALIDA / 'capturas'
    interfaces = {
        's2': [escenario.interfaz_hacia('s2', 's1'), escenario.interfaz_hacia('s2', 's4')],
        's3': [escenario.interfaz_hacia('s3', 's1'), escenario.interfaz_hacia('s3', 's4')],
    }
    capturas = captura.iniciar([Captura(intf, dir_capturas / f'{intf}.pcap')
                                for lista in interfaces.values() for intf in lista])

    perdidas = {flujo.nombre: ping(bitacora, escenario, escenario.ip_destino(flujo))
                for flujo in FLUJOS}
    rutas = captura.detener(capturas)

    # Se cuenta solo ICMP: s3 sí ve ARP (broadcast que s1 inunda) y BPDUs de STP,
    # pero eso no es tráfico de datos.
    icmp = {ruta.stem: captura.contar_paquetes(ruta, 'icmp') for ruta in rutas}
    for intf, n in icmp.items():
        bitacora.log(f'  captura {intf + ".pcap":<16} {n:3d} paquetes ICMP')

    for numero, flujo in enumerate(FLUJOS, start=4):
        destino = escenario.ip_destino(flujo)
        registrar(bitacora, pruebas, Prueba(
            f'S{numero}', f'H1 alcanza {destino} (flujo {flujo.nombre})', '0 % de pérdida',
            perdidas[flujo.nombre] == 0, f'{perdidas[flujo.nombre]:.0f} % de pérdida'))

    por_s2 = sum(icmp[intf] for intf in interfaces['s2'])
    por_s3 = sum(icmp[intf] for intf in interfaces['s3'])
    registrar(bitacora, pruebas, Prueba(
        'S6', 'Todo el tráfico va por s2 y nada por s3 (un solo camino activo)',
        'ICMP en s2, ninguno en s3', por_s2 > 0 and por_s3 == 0,
        f's2: {por_s2} paquetes ICMP, s3: {por_s3}'))


def version_ovs() -> str:
    try:
        salida = subprocess.run(['ovs-vsctl', '--version'], capture_output=True, text=True).stdout
        return salida.splitlines()[0] if salida else ''
    except OSError:
        return ''


def main() -> None:
    parser = argparse.ArgumentParser(description='Fase 1: verificación del escenario STP')
    parser.add_argument('--cli', action='store_true', help='abre la CLI de Mininet al terminar')
    args = parser.parse_args()

    if os.geteuid() != 0:
        sys.exit('Ejecuta con sudo: sudo python3 -m experimentos.verificar_stp')
    for herramienta in ('ovs-vsctl', 'ovs-appctl', 'tcpdump', 'ethtool'):
        if not shutil.which(herramienta):
            sys.exit(f'Falta {herramienta}. Corran: sudo bash etapa1/verificar_entorno.sh')

    setLogLevel('warning')
    DIR_SALIDA.mkdir(parents=True, exist_ok=True)
    pruebas: list[Prueba] = []
    escenario = EscenarioStp()
    estado: ovs_stp.EstadoStp | None = None

    with Bitacora(DIR_SALIDA / 'bitacora.txt') as bitacora:
        bitacora.log(f'Fase 1 - verificación de STP | {datetime.datetime.now():%Y-%m-%d %H:%M:%S}')
        bitacora.log(f'  {version_ovs()}')
        try:
            bitacora.titulo('Construcción: 4 switches OVS con STP y los mismos enlaces que MPLS')
            escenario.construir()
            for enlace in escenario.net.links:
                bitacora.log(f'  {enlace.intf1.name:<10} <-> {enlace.intf2.name}')

            bitacora.titulo('S1-S3: convergencia de STP (~30 s con forward delay de 15 s)')
            try:
                escenario.preparar()
                convergio, detalle = True, ''
            except TimeoutError as error:
                convergio, detalle = False, str(error)
            registrar(bitacora, pruebas, Prueba(
                'S1', 'STP converge: ningún puerto en listening ni learning', 'converge en < 90 s',
                convergio, detalle or f'{escenario.segundos_convergencia} s'))
            if convergio:
                bitacora.log(f'  convergió en {escenario.segundos_convergencia} s')

            estado = escenario.estado_final or ovs_stp.leer_estado()
            mostrar_arbol(bitacora, escenario, estado)
            guardar_stp_show(bitacora, escenario)

            registrar(bitacora, pruebas, Prueba(
                'S2', f'La raíz es {RAIZ_ESPERADA} (prioridad {PRIORIDADES[RAIZ_ESPERADA]})',
                RAIZ_ESPERADA, estado.raiz == RAIZ_ESPERADA, f'raíz: {estado.raiz}'))
            esperado = escenario.interfaz_hacia('s4', 's3')
            registrar(bitacora, pruebas, Prueba(
                'S3', f'Un solo puerto bloqueado: {esperado} (s4 hacia s3)', esperado,
                estado.bloqueados == [esperado], f'bloqueados: {estado.bloqueados}'))

            if convergio:
                bitacora.titulo('S4-S6: conectividad y camino del tráfico')
                comprobar_camino(bitacora, escenario, pruebas)

            if args.cli:
                bitacora.log('\nCLI de Mininet. Pruebe: sh ovs-appctl stp/show s4 | '
                             'h1 ping -c 3 10.0.0.12 | exit')
                CLI(escenario.net)
        finally:
            escenario.destruir()

            aprobadas = sum(p.ok for p in pruebas)
            bitacora.titulo(f'Resumen: {aprobadas} de {len(pruebas)} pruebas pasan')
            for prueba in pruebas:
                bitacora.log(f"  {'PASA' if prueba.ok else 'FALLA':<6}{prueba.id:<4}{prueba.descripcion}")

            resumen = {
                'fecha': datetime.datetime.now().isoformat(timespec='seconds'),
                'ovs': version_ovs(),
                'prioridades': PRIORIDADES,
                'segundos_convergencia': escenario.segundos_convergencia,
                'raiz': estado.raiz if estado else None,
                'puertos': [asdict(p) for p in estado.puertos] if estado else [],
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

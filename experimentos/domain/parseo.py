"""Lectura de las salidas de iperf3, ping y /proc/net/dev.

Funciones puras, sin Mininet: se prueban en Windows con salidas de ejemplo
(ver tests/).
"""

import json
import re

from experimentos.domain.modelos import Latencia, ResultadoFlujo

_PING_PAQUETES = re.compile(r'(\d+) packets transmitted, (\d+) received.*?([\d.]+)% packet loss')
_PING_RTT = re.compile(r'= ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms')


def parsear_iperf3(salida: str, flujo: str, ip_destino: str) -> ResultadoFlujo:
    """Convierte la salida de `iperf3 -c ... -J` en el resultado de un flujo.

    Args:
        salida: Texto JSON que imprime el cliente.
        flujo: 'A' o 'B'.
        ip_destino: Dirección de H2 a la que fue el flujo.

    Returns:
        La tasa que recibió el servidor (`end.sum_received`) y las
        retransmisiones del emisor (`end.sum_sent.retransmits`).

    Raises:
        ValueError: Si la salida no es JSON o iperf3 reporta un error.
    """
    inicio = salida.find('{')
    if inicio < 0:
        raise ValueError(f'iperf3 (flujo {flujo}) no devolvió JSON: {salida.strip()[:200]!r}')
    try:
        datos = json.loads(salida[inicio:])
    except json.JSONDecodeError as error:
        raise ValueError(f'iperf3 (flujo {flujo}) devolvió JSON inválido: {error}') from error
    if 'error' in datos:
        raise ValueError(f"iperf3 (flujo {flujo}): {datos['error']}")
    try:
        recibidos = datos['end']['sum_received']['bits_per_second']
        retransmisiones = datos['end']['sum_sent'].get('retransmits', 0)
    except KeyError as error:
        raise ValueError(f'iperf3 (flujo {flujo}): falta {error} en el JSON') from error
    return ResultadoFlujo(flujo=flujo, ip_destino=ip_destino,
                          mbps_recibidos=round(recibidos / 1e6, 3),
                          retransmisiones=int(retransmisiones))


def parsear_ping(salida: str) -> Latencia:
    """Convierte el resumen final de `ping` en una `Latencia`.

    Raises:
        ValueError: Si no hay resumen o no volvió ninguna respuesta (sin RTT
            no hay nada que promediar; en esta red eso indica una falla).
    """
    paquetes = _PING_PAQUETES.search(salida)
    if paquetes is None:
        raise ValueError(f'ping no imprimió su resumen: {salida.strip()[-200:]!r}')
    rtt = _PING_RTT.search(salida)
    if rtt is None or int(paquetes.group(2)) == 0:
        raise ValueError(f'ping sin respuestas ({paquetes.group(3)} % de pérdida)')
    minimo, promedio, maximo, desviacion = (float(x) for x in rtt.groups())
    return Latencia(rtt_min_ms=minimo, rtt_promedio_ms=promedio, rtt_max_ms=maximo,
                    rtt_desviacion_ms=desviacion, perdida_pct=float(paquetes.group(3)))


def bytes_transmitidos(proc_net_dev: str, interfaz: str) -> int:
    """Bytes que envió `interfaz` según el contenido de /proc/net/dev.

    Formato de cada línea: `  nombre: <8 contadores de rx> <8 contadores de tx>`;
    el primero de tx son los bytes.

    Raises:
        ValueError: Si la interfaz no aparece.
    """
    for linea in proc_net_dev.splitlines():
        nombre, separador, contadores = linea.partition(':')
        if separador and nombre.strip() == interfaz:
            return int(contadores.split()[8])
    raise ValueError(f'{interfaz} no aparece en /proc/net/dev')


def paquetes_enviados(proc_net_dev: str) -> dict[str, int]:
    """Paquetes que envió cada interfaz según /proc/net/dev (el segundo contador de tx)."""
    paquetes = {}
    for linea in proc_net_dev.splitlines():
        nombre, separador, contadores = linea.partition(':')
        campos = contadores.split()
        if separador and len(campos) >= 10 and campos[0].isdigit():
            paquetes[nombre.strip()] = int(campos[9])
    return paquetes

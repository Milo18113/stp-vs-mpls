"""Contadores de bytes de las interfaces, para mostrar por dónde pasó el tráfico.

Se leen de /proc/net/dev y no de /sys/class/net: /proc/net depende del
namespace del proceso que lo lee, mientras que /sys sigue mostrando el
namespace raíz dentro de un host de Mininet. Con nodo.cmd sirve igual para
routers (cada uno en su namespace) y para switches OVS (en el raíz).
"""

from mininet.node import Node

from experimentos.domain.parseo import bytes_transmitidos


def megabytes_enviados(nodo: Node, interfaz: str) -> float:
    """MB (10^6 bytes) que envió `interfaz` desde que se creó. -1 si no se pudo leer."""
    try:
        return round(bytes_transmitidos(nodo.cmd('cat /proc/net/dev'), interfaz) / 1e6, 3)
    except ValueError:
        return -1.0

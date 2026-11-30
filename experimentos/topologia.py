"""Fuente única de la topología base, compartida por los escenarios STP y MPLS.

Los nodos del núcleo tienen nombres lógicos (n1..n4). Cada escenario los
traduce a su tipo: switches s1..s4 en STP, routers r1..r4 en MPLS. Como los
dos escenarios construyen los enlaces desde esta misma lista, las capacidades
son idénticas por construcción y no por disciplina.

         ┌── n2 ──┐
h1 ══ n1          n4 ══ h2
         └── n3 ──┘
"""

from dataclasses import dataclass

BW_NUCLEO_MBPS = 10   # cuello de botella: es lo que se compara
BW_ACCESO_MBPS = 100  # > 20 Mbps para que los accesos nunca limiten


@dataclass(frozen=True)
class Enlace:
    """Enlace entre dos nodos lógicos.

    Attributes:
        a: Nodo lógico de un extremo (h1, h2, n1..n4).
        b: Nodo lógico del otro extremo.
        bw_mbps: Capacidad que impone TCLink en ambos sentidos.
        es_nucleo: True si es uno de los cuatro enlaces entre n1..n4.
    """

    a: str
    b: str
    bw_mbps: int
    es_nucleo: bool


# El orden importa: Mininet numera las interfaces de cada nodo en el orden en
# que se agregan los enlaces. Con este orden, el escenario MPLS reproduce los
# nombres de la etapa 1 (r1-eth0 hacia h1, r1-eth1 hacia r2, r1-eth2 hacia r3...).
ENLACES: tuple[Enlace, ...] = (
    Enlace('h1', 'n1', BW_ACCESO_MBPS, es_nucleo=False),
    Enlace('n1', 'n2', BW_NUCLEO_MBPS, es_nucleo=True),
    Enlace('n1', 'n3', BW_NUCLEO_MBPS, es_nucleo=True),
    Enlace('n2', 'n4', BW_NUCLEO_MBPS, es_nucleo=True),
    Enlace('n3', 'n4', BW_NUCLEO_MBPS, es_nucleo=True),
    Enlace('n4', 'h2', BW_ACCESO_MBPS, es_nucleo=False),
)

HOSTS: tuple[str, ...] = ('h1', 'h2')
NODOS_NUCLEO: tuple[str, ...] = ('n1', 'n2', 'n3', 'n4')


@dataclass(frozen=True)
class Flujo:
    """Uno de los dos flujos de tráfico H1 → H2.

    H2 tiene dos direcciones y cada flujo va a una. En MPLS eso decide el LSP;
    en STP los dos flujos terminan compartiendo el único camino activo.

    Attributes:
        nombre: 'A' o 'B'.
        ultimo_octeto_h2: Último octeto de la IP de destino en H2 (11 o 12).
        puerto_iperf: Puerto del servidor iperf3 de este flujo en H2.
    """

    nombre: str
    ultimo_octeto_h2: int
    puerto_iperf: int


FLUJOS: tuple[Flujo, ...] = (
    Flujo('A', ultimo_octeto_h2=11, puerto_iperf=5201),
    Flujo('B', ultimo_octeto_h2=12, puerto_iperf=5202),
)

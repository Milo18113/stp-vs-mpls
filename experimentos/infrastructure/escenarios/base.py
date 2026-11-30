"""Interfaz común de los escenarios (patrón Strategy).

correr.py no sabe si mide STP o MPLS: recibe un `Escenario`, lo arranca, mide
entre H1 y las IPs que el escenario le da, y lo destruye. Por eso STP y MPLS se
pueden intercambiar sin tocar el código de medición.

Uso típico:

    with EscenarioStp() as escenario:     # construir() + preparar()
        h1 = escenario.host('h1')
        destino = escenario.ip_destino(FLUJOS[0])
        ...                               # medir
                                          # al salir: destruir(), aunque falle algo
"""

from abc import ABC, abstractmethod
from collections.abc import Callable
from types import TracebackType
from typing import ClassVar, Self

from mininet.link import TCLink
from mininet.net import Mininet
from mininet.node import Node

from experimentos.domain.modelos import ValorMetadato
from experimentos.topologia import ENLACES, Enlace, Flujo

# kwargs extra para net.addLink de un enlace (ej. intfName1, params1 con la IP en MPLS)
ParametrosEnlace = dict[str, object]


class Escenario(ABC):
    """Un escenario arma la topología base con su tecnología y la deja lista para medir."""

    nombre: ClassVar[str]

    def __init__(self) -> None:
        self._net: Mininet | None = None

    # -- Ciclo de vida -------------------------------------------------------

    def __enter__(self) -> Self:
        try:
            self.construir()
            self.preparar()
        except BaseException:
            # Si falla a medias, igual hay que limpiar: si no, quedan interfaces
            # y bridges colgados y la siguiente corrida falla con "File exists".
            self.destruir()
            raise
        return self

    def __exit__(self, tipo: type[BaseException] | None, error: BaseException | None,
                 traza: TracebackType | None) -> None:
        self.destruir()

    @abstractmethod
    def construir(self) -> None:
        """Crea los nodos y los enlaces de `topologia.ENLACES` y arranca la red."""

    @abstractmethod
    def preparar(self) -> None:
        """Deja la red lista para medir: al terminar, H1 debe alcanzar ambos destinos."""

    def destruir(self) -> None:
        """Detiene la red. Se puede llamar varias veces."""
        if self._net is not None:
            self._net.stop()
            self._net = None

    # -- Lo que necesita la medición -----------------------------------------

    @abstractmethod
    def ip_h1(self) -> str:
        """IP de origen de los flujos."""

    @abstractmethod
    def ip_destino(self, flujo: Flujo) -> str:
        """IP de H2 a la que va un flujo en este escenario."""

    def metadatos(self) -> dict[str, ValorMetadato]:
        """Datos propios del escenario para guardar en cada repetición."""
        return {}

    @property
    def net(self) -> Mininet:
        """Red de Mininet activa."""
        if self._net is None:
            raise RuntimeError('La red no está construida: llama a construir() primero')
        return self._net

    def host(self, nombre: str) -> Node:
        """Nodo por nombre (h1, h2, s1, r1...)."""
        return self.net[nombre]

    def interfaz_hacia(self, nodo: str, vecino: str) -> str:
        """Nombre de la interfaz de `nodo` que va hacia `vecino` (ej. s4 → s3 = 's4-eth2')."""
        enlaces = self.net.linksBetween(self.net[nodo], self.net[vecino])
        if not enlaces:
            raise ValueError(f'No hay enlace entre {nodo} y {vecino}')
        enlace = enlaces[0]
        return enlace.intf1.name if enlace.intf1.node.name == nodo else enlace.intf2.name

    # -- Ayudas compartidas: lo que debe ser IGUAL en ambos escenarios -------

    @staticmethod
    def _agregar_enlaces(net: Mininet, nodos: dict[str, Node],
                         parametros: Callable[[Enlace], ParametrosEnlace] | None = None) -> None:
        """Agrega los enlaces de la topología base con su capacidad.

        Args:
            net: Red sin arrancar.
            nodos: Nodo de Mininet por nombre lógico (h1, h2, n1..n4).
            parametros: Opcional, kwargs extra por enlace (nombres de interfaz, IPs).
        """
        for enlace in ENLACES:
            extra = parametros(enlace) if parametros else {}
            net.addLink(nodos[enlace.a], nodos[enlace.b], cls=TCLink, bw=enlace.bw_mbps, **extra)

    def _desactivar_offloads(self) -> None:
        """Sin TSO/GSO/GRO: cada paquete viaja con su tamaño real.

        Con offloads, el kernel arma "paquetes" de hasta 64 KB que el limitador
        HTB mide mal, y las capturas muestran checksums incorrectos. Se aplica
        igual en los dos escenarios para que la comparación sea justa.
        """
        for nodo in self.net.hosts + self.net.switches:
            for intf in nodo.intfNames():
                if intf != 'lo':
                    nodo.cmd(f'ethtool -K {intf} tx off tso off gso off gro off 2>/dev/null')

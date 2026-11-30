"""Escenario MPLS: los nodos del núcleo son routers Linux con dos LSP estáticos.

Es la configuración de la etapa 1 (etapa1/validar_mpls.py, paso C) pasada a la
interfaz `Escenario`. Decisiones (sección 3 de etapa1/README.md):
    - Una subred /24 por enlace, con las mismas direcciones de la etapa 1.
      H1 = 10.0.1.10, H2 = 10.0.2.11 y 10.0.2.12.
    - R1 clasifica por destino: lo que va a .11 entra al LSP-A (por R2,
      etiquetas 100 → 101) y lo que va a .12 entra al LSP-B (por R3,
      etiquetas 200 → 201). R4 quita la etiqueta y entrega a H2 por IP.
    - Las respuestas de H2 (y los ACK de TCP) vuelven por IP normal y siempre
      por R2. Por eso rp_filter=0: la vuelta de .12 entra a R1 por R2 aunque
      la ida salió por R3.
    - MTU 1600 solo en el núcleo: un paquete IP de 1500 bytes más los 4 de la
      etiqueta pasa sin fragmentarse. Los accesos quedan en 1500, como en STP,
      así que los dos escenarios envían segmentos TCP del mismo tamaño.
"""

import os
import subprocess
from dataclasses import dataclass
from typing import ClassVar

from mininet.net import Mininet
from mininet.node import Node

from experimentos.domain.modelos import ValorMetadato
from experimentos.infrastructure.contadores import megabytes_enviados
from experimentos.infrastructure.escenarios.base import Escenario, ParametrosEnlace
from experimentos.topologia import ENLACES, FLUJOS, NODOS_NUCLEO, Enlace, Flujo

MTU_NUCLEO = 1600
PLATFORM_LABELS = 1000  # tamaño de la tabla de etiquetas de cada router (debe superar 201)
INGRESO, EGRESO = 'n1', 'n4'  # R1 inserta las etiquetas, R4 las quita
PINGS_COMPROBACION = 3

# Prefijo /24 y último octeto de cada extremo, por enlace (a, b) de topologia.ENLACES.
DIRECCIONES: dict[tuple[str, str], tuple[str, int, int]] = {
    ('h1', 'n1'): ('10.0.1.', 10, 1),
    ('n1', 'n2'): ('10.0.12.', 1, 2),
    ('n1', 'n3'): ('10.0.13.', 1, 3),
    ('n2', 'n4'): ('10.0.24.', 2, 4),
    ('n3', 'n4'): ('10.0.34.', 3, 4),
    ('n4', 'h2'): ('10.0.2.', 1, FLUJOS[0].ultimo_octeto_h2),
}
SUBRED_H2 = DIRECCIONES[('n4', 'h2')][0]

# Camino IP sin etiquetas (paso A de la etapa 1). Con los LSP puestos, solo lo
# usan las respuestas de H2: la ida a .11 y .12 la deciden las rutas MPLS de R1,
# que son /32 y por eso ganan a 10.0.2.0/24.
RUTAS_IP: dict[str, tuple[str, ...]] = {
    'r1': ('10.0.2.0/24 via 10.0.12.2',),
    'r2': ('10.0.1.0/24 via 10.0.12.1', '10.0.2.0/24 via 10.0.24.4'),
    'r3': ('10.0.1.0/24 via 10.0.13.1', '10.0.2.0/24 via 10.0.34.4'),
    'r4': ('10.0.1.0/24 via 10.0.24.2',),
}


@dataclass(frozen=True)
class Lsp:
    """Camino etiquetado de un flujo.

    R1 inserta `push`, el router del medio la cambia por `swap` y R4 la quita.

    Attributes:
        flujo: Nombre del flujo de `topologia.FLUJOS` que viaja por este LSP.
        medio: Nodo lógico intermedio (n2 o n3).
        push: Etiqueta que inserta R1.
        swap: Etiqueta con la que el router del medio la reemplaza.
    """

    flujo: str
    medio: str
    push: int
    swap: int


LSPS: tuple[Lsp, ...] = (
    Lsp('A', 'n2', push=100, swap=101),
    Lsp('B', 'n3', push=200, swap=201),
)


def nombre_router(nodo_logico: str) -> str:
    """n1 → r1. Los hosts (h1, h2) conservan su nombre."""
    return 'r' + nodo_logico.removeprefix('n') if nodo_logico in NODOS_NUCLEO else nodo_logico


def ip_de(nodo: str, vecino: str) -> str:
    """IP de `nodo` en el enlace hacia `vecino`, con nombres lógicos.

    Ej.: ip_de('n2', 'n1') = '10.0.12.2'.
    """
    for (a, b), (subred, octeto_a, octeto_b) in DIRECCIONES.items():
        if (a, b) == (nodo, vecino):
            return f'{subred}{octeto_a}'
        if (b, a) == (nodo, vecino):
            return f'{subred}{octeto_b}'
    raise ValueError(f'No hay enlace entre {nodo} y {vecino}')


def cargar_modulos_mpls() -> None:
    """Carga MPLS en el kernel del anfitrión. Los sysctl se ajustan después en cada router.

    Raises:
        RuntimeError: Si el kernel no tiene los módulos de MPLS.
    """
    for modulo in ('mpls_router', 'mpls_iptunnel'):
        resultado = subprocess.run(['modprobe', modulo], capture_output=True, text=True)
        if resultado.returncode != 0:
            raise RuntimeError(f'No se pudo cargar {modulo}: {resultado.stderr.strip()}. '
                               'Corran: sudo bash etapa1/verificar_entorno.sh')
    # mpls_gso es opcional (con los offloads apagados no se usa)
    subprocess.run(['modprobe', 'mpls_gso'], capture_output=True)
    if not os.path.isdir('/proc/sys/net/mpls'):
        raise RuntimeError('/proc/sys/net/mpls no existe: el kernel no tiene MPLS habilitado')


class LinuxRouter(Node):
    """Nodo con reenvío IP activado. Cada router vive en su propio namespace de red."""

    def config(self, **params: object) -> None:
        super().config(**params)
        self.cmd('sysctl -qw net.ipv4.ip_forward=1')


class EscenarioMpls(Escenario):
    """Topología base con routers Linux y los dos LSP de la etapa 1.

    Args:
        con_lsp: False deja solo el camino IP por R2 (paso A de la etapa 1). Sirve
            para probar la medición en una máquina sin MPLS; no es uno de los
            escenarios que se comparan.

    Attributes:
        comandos: (nodo, comando, salida) de cada paso de la configuración, en
            orden, para copiarlos a la bitácora.
    """

    nombre: ClassVar[str] = 'mpls'

    def __init__(self, con_lsp: bool = True) -> None:
        super().__init__()
        self.con_lsp = con_lsp
        self.comandos: list[tuple[str, str, str]] = []

    def construir(self) -> None:
        if self.con_lsp:
            cargar_modulos_mpls()
        net = Mininet(controller=None, build=False)
        nodos: dict[str, Node] = {
            'h1': net.addHost('h1', ip=f"{ip_de('h1', INGRESO)}/24",
                              defaultRoute=f"via {ip_de(INGRESO, 'h1')}"),
            'h2': net.addHost('h2', ip=f"{ip_de('h2', EGRESO)}/24",
                              defaultRoute=f"via {ip_de(EGRESO, 'h2')}"),
        }
        for logico in NODOS_NUCLEO:
            # La IP inicial va en la primera interfaz del router; _parametros_enlace
            # pone la de cada interfaz.
            primero = next(e for e in ENLACES if logico in (e.a, e.b))
            vecino = primero.b if primero.a == logico else primero.a
            nodos[logico] = net.addHost(nombre_router(logico), cls=LinuxRouter,
                                        ip=f'{ip_de(logico, vecino)}/24')
        self._agregar_enlaces(net, nodos, self._parametros_enlace)
        net.start()
        self._net = net

    def preparar(self) -> None:
        self._ajustar_mtu_nucleo()
        self._desactivar_offloads()
        self._desactivar_rp_filter()
        h2 = self.host('h2')
        intf_h2 = self.interfaz_hacia('h2', nombre_router(EGRESO))
        for flujo in FLUJOS[1:]:
            self._config(h2, f'ip addr add {self.ip_destino(flujo)}/24 dev {intf_h2}')
        for router, rutas in RUTAS_IP.items():
            for ruta in rutas:
                self._config(self.host(router), f'ip route add {ruta}')
        if self.con_lsp:
            for logico in NODOS_NUCLEO:
                self._config(self.host(nombre_router(logico)),
                             f'sysctl -qw net.mpls.platform_labels={PLATFORM_LABELS}')
            for lsp in LSPS:
                self._configurar_lsp(lsp)
        self._comprobar_alcance()

    def ip_h1(self) -> str:
        return ip_de('h1', INGRESO)

    def ip_destino(self, flujo: Flujo) -> str:
        return f'{SUBRED_H2}{flujo.ultimo_octeto_h2}'

    def destino_lsp(self, lsp: Lsp) -> str:
        """IP de H2 a la que lleva un LSP (la del flujo que transporta)."""
        return self.ip_destino(next(f for f in FLUJOS if f.nombre == lsp.flujo))

    def metadatos(self) -> dict[str, ValorMetadato]:
        """LSP configurados y cuánto reenvió cada router del medio.

        Se llama al terminar la medición: los MB de R2 y R3 hacia R4 confirman
        que cada LSP llevó su flujo (en STP, el equivalente de R3 queda en ~0).
        """
        datos: dict[str, ValorMetadato] = {'mtu_nucleo': MTU_NUCLEO}
        if self.con_lsp:
            datos['lsp'] = [f'{lsp.flujo}: {self.destino_lsp(lsp)} por {nombre_router(lsp.medio)}'
                            f' ({lsp.push} -> {lsp.swap})' for lsp in LSPS]
        else:
            datos['lsp'] = 'sin LSP: un solo camino IP por r2'
        if self._net is not None:
            egreso = nombre_router(EGRESO)
            for medio in ('n2', 'n3'):
                router = nombre_router(medio)
                datos[f'mb_por_{router}'] = megabytes_enviados(
                    self.host(router), self.interfaz_hacia(router, egreso))
        return datos

    # -- Internos ------------------------------------------------------------

    @staticmethod
    def _parametros_enlace(enlace: Enlace) -> ParametrosEnlace:
        return {'params1': {'ip': f'{ip_de(enlace.a, enlace.b)}/24'},
                'params2': {'ip': f'{ip_de(enlace.b, enlace.a)}/24'}}

    def _config(self, nodo: Node, comando: str) -> None:
        """Ejecuta un paso de configuración. Estos comandos no imprimen nada si salen bien.

        Raises:
            RuntimeError: Si el comando escribió algo (un error de ip o sysctl).
        """
        salida = nodo.cmd(comando)
        self.comandos.append((nodo.name, comando, salida))
        if salida.strip():
            raise RuntimeError(f'[{nodo.name}] {comando}\n{salida.strip()}')

    def _ajustar_mtu_nucleo(self) -> None:
        for enlace in ENLACES:
            if not enlace.es_nucleo:
                continue
            for nodo, vecino in ((enlace.a, enlace.b), (enlace.b, enlace.a)):
                router = nombre_router(nodo)
                intf = self.interfaz_hacia(router, nombre_router(vecino))
                self._config(self.host(router), f'ip link set dev {intf} mtu {MTU_NUCLEO}')

    def _desactivar_rp_filter(self) -> None:
        """Sin filtro de ruta inversa: el camino de vuelta de .12 no es el de ida."""
        for nodo in self.net.hosts:
            ajustes = ['net.ipv4.conf.all.rp_filter=0', 'net.ipv4.conf.default.rp_filter=0']
            ajustes += [f'net.ipv4.conf.{intf}.rp_filter=0' for intf in nodo.intfNames()
                        if intf != 'lo']
            self._config(nodo, 'sysctl -qw ' + ' '.join(ajustes))

    def _configurar_lsp(self, lsp: Lsp) -> None:
        """Push en R1, swap en el router del medio, pop en R4, e input=1 donde entran etiquetas."""
        destino = self.destino_lsp(lsp)
        r1, medio, r4 = nombre_router(INGRESO), nombre_router(lsp.medio), nombre_router(EGRESO)
        self._config(self.host(r1),
                     f'ip route add {destino}/32 encap mpls {lsp.push}'
                     f' via {ip_de(lsp.medio, INGRESO)} dev {self.interfaz_hacia(r1, medio)}')
        self._config(self.host(medio),
                     f'ip -f mpls route add {lsp.push} as {lsp.swap}'
                     f' via inet {ip_de(EGRESO, lsp.medio)} dev {self.interfaz_hacia(medio, r4)}')
        # Sin 'as': R4 quita la etiqueta y el paquete sigue por IP hacia H2
        self._config(self.host(r4),
                     f'ip -f mpls route add {lsp.swap}'
                     f" via inet {destino} dev {self.interfaz_hacia(r4, 'h2')}")
        # Con input=0 (el valor por defecto) el kernel descarta lo etiquetado que entra
        self._config(self.host(medio),
                     f'sysctl -qw net.mpls.conf.{self.interfaz_hacia(medio, r1)}.input=1')
        self._config(self.host(r4),
                     f'sysctl -qw net.mpls.conf.{self.interfaz_hacia(r4, medio)}.input=1')

    def _comprobar_alcance(self) -> None:
        """Ping a cada destino. De paso llena las cachés ARP antes de medir.

        Raises:
            RuntimeError: Si H1 no recibe ninguna respuesta de algún destino.
        """
        h1 = self.host('h1')
        for flujo in FLUJOS:
            destino = self.ip_destino(flujo)
            salida = h1.cmd(f'ping -c {PINGS_COMPROBACION} -i 0.2 -W 1 {destino}')
            if ' 0 received' in salida or 'received' not in salida:
                raise RuntimeError(f'H1 no alcanza {destino} (flujo {flujo.nombre}):\n'
                                   f'{salida.strip()}')

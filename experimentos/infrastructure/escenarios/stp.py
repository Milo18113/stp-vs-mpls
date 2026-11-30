"""Escenario STP: los nodos del núcleo son switches Open vSwitch con Spanning Tree.

Decisiones (ver .claude/plan.md, sección 3.1):
    - Una sola subred 10.0.0.0/24: en capa 2 toda la red es un dominio de
      broadcast, así que no hay routers ni rutas. H1 = .10, H2 = .11 y .12.
    - STP clásico (802.1D), sin controlador: OVS en modo standalone se comporta
      como un switch con aprendizaje de MACs normal.
    - Raíz forzada con prioridades, para que el árbol sea siempre el mismo:
        s1 (4096) es la raíz → s2 (8192) gana el desempate frente a s3 (32768)
        → s4 elige su puerto raíz hacia s2 y bloquea su puerto hacia s3.
      Resultado: el único camino activo es h1 - s1 - s2 - s4 - h2, el mismo
      del LSP-A, y el enlace s3 - s4 queda ocioso.
"""

import time
from typing import ClassVar

from mininet.net import Mininet
from mininet.node import OVSSwitch

from experimentos.domain.modelos import ValorMetadato
from experimentos.infrastructure import ovs_stp
from experimentos.infrastructure.escenarios.base import Escenario
from experimentos.topologia import FLUJOS, NODOS_NUCLEO, Flujo

SUBRED = '10.0.0.'
ULTIMO_OCTETO_H1 = 10

# Prioridad de bridge: gana la MENOR. 32768 es el valor por defecto de 802.1D.
# Se usan múltiplos de 4096 porque 802.1D-2004 solo admite esos valores.
PRIORIDADES: dict[str, int] = {'s1': 4096, 's2': 8192, 's3': 32768, 's4': 32768}

# Valor por defecto de 802.1D, explícito para poder explicarlo: cada puerto pasa
# 15 s en listening y 15 s en learning antes de reenviar (~30 s en total).
FORWARD_DELAY_S = 15
TIMEOUT_CONVERGENCIA_S = 90
LECTURAS_ESTABLES = 3  # lecturas seguidas (1 por segundo) sin cambios para dar por convergido


def nombre_switch(nodo_logico: str) -> str:
    """n1 → s1."""
    return 's' + nodo_logico.removeprefix('n')


class EscenarioStp(Escenario):
    """Topología base con switches OVS y STP.

    Args:
        stp_activo: False solo para la demo de tormenta de broadcast.
    """

    nombre: ClassVar[str] = 'stp'

    def __init__(self, stp_activo: bool = True) -> None:
        super().__init__()
        self.stp_activo = stp_activo
        self.segundos_convergencia: float | None = None
        self.estado_final: ovs_stp.EstadoStp | None = None

    def construir(self) -> None:
        net = Mininet(controller=None, build=False)
        nodos = {
            'h1': net.addHost('h1', ip=f'{SUBRED}{ULTIMO_OCTETO_H1}/24'),
            # La primera IP de H2 se asigna aquí; las demás en preparar()
            'h2': net.addHost('h2', ip=f'{SUBRED}{FLUJOS[0].ultimo_octeto_h2}/24'),
        }
        for logico in NODOS_NUCLEO:
            # failMode='standalone': sin controlador, OVS actúa como switch L2 normal.
            # Con 'secure' (el valor por defecto de Mininet) no reenviaría nada.
            nodos[logico] = net.addSwitch(nombre_switch(logico), cls=OVSSwitch,
                                          failMode='standalone', stp=self.stp_activo)
        self._agregar_enlaces(net, nodos)
        net.start()
        self._net = net

    def preparar(self) -> None:
        self._configurar_stp()
        self._desactivar_offloads()
        h2 = self.host('h2')
        for flujo in FLUJOS[1:]:
            h2.cmd(f'ip addr add {self.ip_destino(flujo)}/24 dev h2-eth0')
        if self.stp_activo:
            self._esperar_convergencia()

    def ip_h1(self) -> str:
        return f'{SUBRED}{ULTIMO_OCTETO_H1}'

    def ip_destino(self, flujo: Flujo) -> str:
        return f'{SUBRED}{flujo.ultimo_octeto_h2}'

    def metadatos(self) -> dict[str, ValorMetadato]:
        if not self.stp_activo:
            return {'stp': 'desactivado'}
        estado = self.estado_final or ovs_stp.leer_estado()
        return {
            'raiz': estado.raiz or '?',
            'puertos_bloqueados': estado.bloqueados,
            'segundos_convergencia': self.segundos_convergencia if self.segundos_convergencia
            is not None else -1,
        }

    # -- Internos ------------------------------------------------------------

    def _configurar_stp(self) -> None:
        """Activa (o apaga) STP y fija prioridades y temporizadores de forma explícita.

        Mininet ya activa STP con stp=True, pero se vuelve a poner aquí para que
        la configuración no dependa de detalles internos de Mininet y quede
        visible en un solo lugar.
        """
        for switch in self.net.switches:
            if not self.stp_activo:
                switch.cmd(f'ovs-vsctl set Bridge {switch.name} stp_enable=false')
                continue
            switch.cmd(f'ovs-vsctl set Bridge {switch.name} stp_enable=true'
                       f' other_config:stp-priority={PRIORIDADES[switch.name]}'
                       f' other_config:stp-forward-delay={FORWARD_DELAY_S}')

    def _esperar_convergencia(self) -> None:
        """Espera a que el árbol STP sea estable. Sin esto, se mediría con puertos todavía cerrados.

        Raises:
            TimeoutError: Si no converge en TIMEOUT_CONVERGENCIA_S segundos.
        """
        inicio = time.monotonic()
        primer_estable: float | None = None
        estables = 0
        estado = ovs_stp.leer_estado()
        while time.monotonic() - inicio < TIMEOUT_CONVERGENCIA_S:
            estado = ovs_stp.leer_estado()
            if estado.convergido():
                if estables == 0:
                    primer_estable = time.monotonic()
                estables += 1
                if estables >= LECTURAS_ESTABLES and primer_estable is not None:
                    self.segundos_convergencia = round(primer_estable - inicio, 1)
                    self.estado_final = estado
                    return
            else:
                estables = 0
            time.sleep(1)
        self.estado_final = estado
        raise TimeoutError(f'STP no convergió en {TIMEOUT_CONVERGENCIA_S} s. '
                           f'Último estado: {estado.puertos}')

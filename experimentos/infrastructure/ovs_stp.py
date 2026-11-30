"""Lectura del estado STP de Open vSwitch.

Separado de stp.py y sin importar Mininet, para poder probar el parseo en
Windows con salidas de ejemplo.

Fuente: `ovs-vsctl --format=json list Port/Bridge`, columna `status`. Es más
estable de parsear que el texto de `ovs-appctl stp/show`, que se usa solo
como evidencia legible en la bitácora.
"""

import json
import subprocess
from dataclasses import dataclass

# Estados de un puerto en STP clásico (802.1D). blocking y forwarding son
# estables; listening y learning son transitorios (15 s cada uno por defecto).
ESTADOS_TRANSITORIOS = frozenset({'listening', 'learning'})


@dataclass(frozen=True)
class PuertoStp:
    """Estado STP de un puerto de switch.

    Attributes:
        switch: Nombre del switch (s1..s4).
        interfaz: Nombre del puerto (ej. 's4-eth2').
        rol: root, designated, alternate o disabled.
        estado: blocking, listening, learning, forwarding o disabled.
    """

    switch: str
    interfaz: str
    rol: str
    estado: str


@dataclass(frozen=True)
class EstadoStp:
    """Foto del árbol STP en un instante.

    Attributes:
        raiz: Switch que se considera raíz (None si todavía no hay acuerdo).
        puertos: Estado de cada puerto de los switches.
    """

    raiz: str | None
    puertos: tuple[PuertoStp, ...]

    @property
    def bloqueados(self) -> list[str]:
        """Interfaces en blocking: los enlaces que STP apaga para cortar el bucle."""
        return sorted(p.interfaz for p in self.puertos if p.estado == 'blocking')

    def convergido(self) -> bool:
        """True si ningún puerto está en transición y cada switch reenvía por algún puerto.

        La segunda condición evita un falso positivo al arrancar: en ese
        instante todos los puertos están en blocking, que también es estable.
        """
        if not self.puertos or self.raiz is None:
            return False
        if any(p.estado in ESTADOS_TRANSITORIOS for p in self.puertos):
            return False
        switches = {p.switch for p in self.puertos}
        con_forwarding = {p.switch for p in self.puertos if p.estado == 'forwarding'}
        return switches == con_forwarding


def _mapa_ovsdb(valor: list[object]) -> dict[str, str]:
    """Convierte un mapa de OVSDB en JSON (["map", [[k, v], ...]]) a dict."""
    if isinstance(valor, list) and len(valor) == 2 and valor[0] == 'map':
        return {str(k): str(v) for k, v in valor[1]}
    return {}


def parsear_puertos(salida_json: str) -> list[PuertoStp]:
    """Parsea `ovs-vsctl --format=json --columns=name,status list Port`.

    Ignora los puertos internos de cada bridge (se llaman igual que el switch)
    y los que no tienen estado STP.
    """
    datos = json.loads(salida_json)
    puertos = []
    for nombre, status in datos['data']:
        if '-eth' not in nombre:
            continue
        estado = _mapa_ovsdb(status)
        if 'stp_state' not in estado:
            continue
        puertos.append(PuertoStp(switch=nombre.split('-eth')[0], interfaz=nombre,
                                 rol=estado.get('stp_role', '?'), estado=estado['stp_state']))
    return sorted(puertos, key=lambda p: p.interfaz)


def parsear_raiz(salida_json: str) -> str | None:
    """Parsea `ovs-vsctl --format=json --columns=name,status list Bridge`.

    La raíz es el bridge cuyo propio ID coincide con el ID de raíz que anuncia
    (stp_bridge_id == stp_designated_root).
    """
    datos = json.loads(salida_json)
    for nombre, status in datos['data']:
        estado = _mapa_ovsdb(status)
        propio = estado.get('stp_bridge_id')
        if propio and propio == estado.get('stp_designated_root'):
            return str(nombre)
    return None


def _ovs_vsctl(*argumentos: str) -> str:
    resultado = subprocess.run(['ovs-vsctl', *argumentos], capture_output=True, text=True,
                               check=True)
    return resultado.stdout


def leer_estado() -> EstadoStp:
    """Lee el estado STP actual de todos los bridges de OVS."""
    puertos = parsear_puertos(_ovs_vsctl('--format=json', '--columns=name,status', 'list', 'Port'))
    raiz = parsear_raiz(_ovs_vsctl('--format=json', '--columns=name,status', 'list', 'Bridge'))
    return EstadoStp(raiz=raiz, puertos=tuple(puertos))


def stp_show(switch: str) -> str:
    """Salida legible de `ovs-appctl stp/show` para la bitácora y las capturas de pantalla."""
    resultado = subprocess.run(['ovs-appctl', 'stp/show', switch], capture_output=True, text=True)
    return resultado.stdout or resultado.stderr

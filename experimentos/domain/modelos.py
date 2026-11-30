"""Contrato de resultados: lo que escribe correr.py y lo que lee el dashboard.

Se usan dataclasses y no Pydantic porque este código corre con `sudo python3`
(el Python del sistema, donde no queremos instalar paquetes de pip) y porque
los datos los genera nuestro propio código: no hay entrada externa que validar.

Un archivo JSON por repetición: resultados/<escenario>/rep_<NN>.json
"""

from dataclasses import asdict, dataclass, field
from typing import Any

ESCENARIOS: tuple[str, ...] = ('stp', 'mpls')

# Valores que admite `Repeticion.metadatos`. Cada escenario guarda ahí lo que
# explica su resultado (STP: raíz y puerto bloqueado; MPLS: etiquetas de los LSP).
ValorMetadato = str | int | float | list[str]
JsonDict = dict[str, Any]


@dataclass(frozen=True)
class ResultadoFlujo:
    """Lo que midió iperf3 para un flujo durante una repetición.

    Attributes:
        flujo: 'A' o 'B'.
        ip_destino: Dirección de H2 a la que iba el flujo.
        mbps_recibidos: Tasa recibida por el servidor (sum_received de iperf3).
        retransmisiones: Retransmisiones TCP del emisor.
    """

    flujo: str
    ip_destino: str
    mbps_recibidos: float
    retransmisiones: int


@dataclass(frozen=True)
class Latencia:
    """Resumen de `ping` H1 → H2 medido mientras corren los dos flujos.

    Attributes:
        rtt_min_ms: RTT mínimo.
        rtt_promedio_ms: RTT promedio.
        rtt_max_ms: RTT máximo.
        rtt_desviacion_ms: `mdev` de ping.
        perdida_pct: Porcentaje de paquetes perdidos.
    """

    rtt_min_ms: float
    rtt_promedio_ms: float
    rtt_max_ms: float
    rtt_desviacion_ms: float
    perdida_pct: float


@dataclass(frozen=True)
class Repeticion:
    """Una corrida completa de un escenario: red nueva, dos flujos simultáneos y ping.

    Attributes:
        escenario: 'stp' o 'mpls'.
        numero: 1..N.
        fecha: ISO 8601, momento de inicio.
        duracion_s: Duración de los flujos iperf3.
        flujos: Un resultado por flujo (A y B).
        latencia: Ping durante la carga.
        metadatos: Datos propios del escenario que explican el resultado.
    """

    escenario: str
    numero: int
    fecha: str
    duracion_s: int
    flujos: tuple[ResultadoFlujo, ...]
    latencia: Latencia
    metadatos: dict[str, ValorMetadato] = field(default_factory=dict)

    @property
    def suma_mbps(self) -> float:
        """Capacidad total aprovechada: la métrica central del proyecto."""
        return sum(f.mbps_recibidos for f in self.flujos)

    def a_dict(self) -> JsonDict:
        """Serializa a un dict listo para json.dump.

        `suma_mbps` se guarda explícita aunque se pueda calcular, para que el
        JSON se entienda solo al abrirlo.
        """
        datos = asdict(self)
        datos['flujos'] = [asdict(f) for f in self.flujos]
        datos['suma_mbps'] = round(self.suma_mbps, 3)
        return datos

    @classmethod
    def desde_dict(cls, datos: JsonDict) -> 'Repeticion':
        """Reconstruye una repetición desde el JSON (ignora `suma_mbps`, que es derivada)."""
        return cls(
            escenario=datos['escenario'],
            numero=int(datos['numero']),
            fecha=datos['fecha'],
            duracion_s=int(datos['duracion_s']),
            flujos=tuple(ResultadoFlujo(**f) for f in datos['flujos']),
            latencia=Latencia(**datos['latencia']),
            metadatos=dict(datos.get('metadatos', {})),
        )


@dataclass(frozen=True)
class Estadistica:
    """Resumen de una métrica sobre N repeticiones.

    Attributes:
        media: Promedio.
        desviacion: Desviación estándar muestral.
        cv_pct: Coeficiente de variación (desviación / media × 100).
        n: Número de repeticiones.
    """

    media: float
    desviacion: float
    cv_pct: float
    n: int


@dataclass(frozen=True)
class ResumenEscenario:
    """Agregado de todas las repeticiones de un escenario (va en resultados/resumen.json).

    Attributes:
        escenario: 'stp' o 'mpls'.
        mbps_por_flujo: Estadística de la tasa recibida, por nombre de flujo.
        suma_mbps: Estadística de la suma de ambos flujos.
        rtt_promedio_ms: Estadística del RTT promedio bajo carga.
    """

    escenario: str
    mbps_por_flujo: dict[str, Estadistica]
    suma_mbps: Estadistica
    rtt_promedio_ms: Estadistica

    def a_dict(self) -> JsonDict:
        """Serializa a un dict listo para json.dump."""
        return asdict(self)

    @classmethod
    def desde_dict(cls, datos: JsonDict) -> 'ResumenEscenario':
        """Reconstruye el resumen desde el JSON."""
        return cls(
            escenario=datos['escenario'],
            mbps_por_flujo={k: Estadistica(**v) for k, v in datos['mbps_por_flujo'].items()},
            suma_mbps=Estadistica(**datos['suma_mbps']),
            rtt_promedio_ms=Estadistica(**datos['rtt_promedio_ms']),
        )

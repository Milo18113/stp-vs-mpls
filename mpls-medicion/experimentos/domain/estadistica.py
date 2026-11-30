"""Estadística de las repeticiones: media, desviación estándar muestral y coeficiente de
variación."""

import statistics
from collections.abc import Sequence

from experimentos.domain.modelos import Estadistica, Repeticion, ResumenEscenario


def estadistica(valores: Sequence[float]) -> Estadistica:
    """Resume una métrica.

    La desviación es la muestral (divide entre n - 1), porque las 5
    repeticiones son una muestra de todas las corridas posibles. Con una
    sola repetición vale 0.

    Raises:
        ValueError: Si no hay valores.
    """
    if not valores:
        raise ValueError('No hay valores para resumir')
    media = statistics.fmean(valores)
    desviacion = statistics.stdev(valores) if len(valores) > 1 else 0.0
    cv_pct = desviacion / media * 100 if media else 0.0
    return Estadistica(media=round(media, 3), desviacion=round(desviacion, 3),
                       cv_pct=round(cv_pct, 2), n=len(valores))


def resumir(repeticiones: Sequence[Repeticion]) -> ResumenEscenario:
    """Agrega las repeticiones de un escenario.

    Raises:
        ValueError: Si no hay repeticiones, mezclan escenarios o duraciones, o
            no todas tienen los mismos flujos.
    """
    if not repeticiones:
        raise ValueError('No hay repeticiones para resumir')
    escenarios = {r.escenario for r in repeticiones}
    if len(escenarios) != 1:
        raise ValueError(f'Las repeticiones mezclan escenarios: {sorted(escenarios)}')
    duraciones = {r.duracion_s for r in repeticiones}
    if len(duraciones) != 1:
        raise ValueError(f'Las repeticiones tienen duraciones distintas: {sorted(duraciones)} s')
    nombres = [f.flujo for f in repeticiones[0].flujos]
    if any([f.flujo for f in r.flujos] != nombres for r in repeticiones):
        raise ValueError('No todas las repeticiones tienen los mismos flujos')

    por_flujo = {nombre: estadistica([f.mbps_recibidos for r in repeticiones for f in r.flujos
                                      if f.flujo == nombre])
                 for nombre in nombres}
    return ResumenEscenario(
        escenario=repeticiones[0].escenario,
        mbps_por_flujo=por_flujo,
        suma_mbps=estadistica([r.suma_mbps for r in repeticiones]),
        rtt_promedio_ms=estadistica([r.latencia.rtt_promedio_ms for r in repeticiones]),
    )

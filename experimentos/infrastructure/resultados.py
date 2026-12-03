"""Dónde y cómo se guardan los JSON de resultados. Lo usan correr.py y el dashboard.

No importa Mininet, así que el dashboard lo puede usar en Windows.

    resultados/
    ├── stp/rep_01.json ... rep_05.json     una `Repeticion` por archivo
    ├── mpls/rep_01.json ... rep_05.json
    ├── resumen.json                        ver guardar_resumen()
    └── tormenta/resumen.json               lo escribe tormenta_broadcast.py; ver leer_tormenta()
"""

import datetime
import json
from pathlib import Path

from experimentos.config import DIR_RESULTADOS
from experimentos.domain.modelos import Repeticion, ResumenEscenario

ARCHIVO_RESUMEN = 'resumen.json'


def ruta_repeticion(escenario: str, numero: int, directorio: Path = DIR_RESULTADOS) -> Path:
    """resultados/<escenario>/rep_<NN>.json"""
    return directorio / escenario / f'rep_{numero:02d}.json'


def guardar_repeticion(repeticion: Repeticion, directorio: Path = DIR_RESULTADOS) -> Path:
    """Escribe una repetición y devuelve su ruta."""
    ruta = ruta_repeticion(repeticion.escenario, repeticion.numero, directorio)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(repeticion.a_dict(), indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    return ruta


def leer_repeticiones(escenario: str, directorio: Path = DIR_RESULTADOS) -> list[Repeticion]:
    """Todas las repeticiones guardadas de un escenario, ordenadas por número."""
    rutas = sorted((directorio / escenario).glob('rep_*.json'))
    repeticiones = [Repeticion.desde_dict(json.loads(r.read_text(encoding='utf-8')))
                    for r in rutas]
    return sorted(repeticiones, key=lambda r: r.numero)


def archivar_anteriores(escenario: str, directorio: Path = DIR_RESULTADOS) -> Path | None:
    """Mueve las repeticiones de una corrida anterior a <escenario>/anteriores/<fecha>/.

    Así resumen.json nunca mezcla corridas (por ejemplo, una prueba de 10 s con
    las mediciones de 30 s), y no se borra nada.

    Returns:
        La carpeta a la que se movieron, o None si no había nada.
    """
    rutas = sorted((directorio / escenario).glob('rep_*.json'))
    if not rutas:
        return None
    destino = directorio / escenario / 'anteriores' / f'{datetime.datetime.now():%Y%m%d_%H%M%S}'
    destino.mkdir(parents=True, exist_ok=True)
    for ruta in rutas:
        ruta.rename(destino / ruta.name)
    return destino


def guardar_resumen(resumenes: dict[str, ResumenEscenario], duracion_s: int,
                    directorio: Path = DIR_RESULTADOS) -> Path:
    """Escribe resultados/resumen.json con el resumen de cada escenario.

    Formato: {"fecha": ..., "duracion_s": 30,
              "escenarios": {"stp": <ResumenEscenario.a_dict()>, "mpls": ...}}
    """
    datos = {
        'fecha': datetime.datetime.now().isoformat(timespec='seconds'),
        'duracion_s': duracion_s,
        'escenarios': {nombre: resumen.a_dict() for nombre, resumen in resumenes.items()},
    }
    ruta = directorio / ARCHIVO_RESUMEN
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return ruta


def leer_resumen(directorio: Path = DIR_RESULTADOS) -> dict[str, ResumenEscenario]:
    """Resumen de cada escenario guardado en resumen.json."""
    datos = json.loads((directorio / ARCHIVO_RESUMEN).read_text(encoding='utf-8'))
    return {nombre: ResumenEscenario.desde_dict(resumen)
            for nombre, resumen in datos['escenarios'].items()}


def leer_tormenta(directorio: Path = DIR_RESULTADOS) -> dict[str, int]:
    """Paquetes en los 5 s posteriores al arping de la demo de la tormenta de broadcast.

    Returns:
        {'sin_stp': ..., 'con_stp': ...}, o un diccionario vacío si la demo no se ha corrido.
    """
    ruta = directorio / 'tormenta' / 'resumen.json'
    if not ruta.exists():
        return {}
    casos = json.loads(ruta.read_text(encoding='utf-8'))['casos']
    claves = {'sin STP': 'sin_stp', 'con STP': 'con_stp'}
    return {claves[caso['caso']]: caso['paquetes_despues'] for caso in casos}

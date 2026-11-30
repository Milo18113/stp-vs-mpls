"""Parámetros de ejecución y rutas. Se pueden sobreescribir con variables de entorno."""

import os
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parent.parent
DIR_RESULTADOS = Path(os.environ.get('STP_MPLS_RESULTADOS', RAIZ_REPO / 'resultados'))

DURACION_IPERF_S = int(os.environ.get('STP_MPLS_DURACION_S', '30'))
REPETICIONES = int(os.environ.get('STP_MPLS_REPETICIONES', '5'))

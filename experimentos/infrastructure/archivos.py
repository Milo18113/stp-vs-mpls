"""Utilidades de archivos para scripts que corren con sudo."""

import os
from pathlib import Path


def entregar_a_usuario(ruta: Path) -> None:
    """Devuelve la propiedad de `ruta` (y su contenido) al usuario que corrió sudo.

    Sin esto, los resultados quedan como propiedad de root dentro del repo y
    después git no puede modificarlos ni borrarlos sin sudo.
    """
    uid = os.environ.get('SUDO_UID')
    gid = os.environ.get('SUDO_GID')
    if uid is None or gid is None or not ruta.exists():
        return
    rutas = [ruta, *ruta.rglob('*')] if ruta.is_dir() else [ruta]
    for actual in rutas:
        os.chown(actual, int(uid), int(gid))

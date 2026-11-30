"""Capturas con tcpdump, en el namespace de un host o en el namespace raíz.

Los switches de OVS en Mininet viven en el namespace raíz, así que sus
interfaces (s3-eth1, etc.) se capturan sin pasar por un nodo.
"""

import os
import signal
import subprocess
import time
from pathlib import Path
from subprocess import DEVNULL, PIPE

from mininet.node import Node

ESPERA_ARRANQUE_S = 1.5  # tcpdump tarda en abrir la interfaz; sin esto se pierden los primeros paquetes
ESPERA_CIERRE_S = 1.0    # deja llegar los últimos paquetes antes de cortar


class Captura:
    """tcpdump sobre una interfaz, guardado en un .pcap.

    Args:
        interfaz: Nombre de la interfaz.
        ruta: Archivo .pcap de salida (se sobreescribe).
        nodo: Host de Mininet si la interfaz está en su namespace; None para el namespace raíz.
    """

    def __init__(self, interfaz: str, ruta: Path, nodo: Node | None = None) -> None:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.unlink(missing_ok=True)
        self.ruta = ruta
        # -Z root: tcpdump en Ubuntu baja privilegios antes de abrir el archivo.
        # --immediate-mode: entrega cada paquete al instante, sin esperar a llenar el búfer.
        comando = ['tcpdump', '-i', interfaz, '-nn', '-U', '--immediate-mode',
                   '-s', '256', '-Z', 'root', '-w', str(ruta)]
        if nodo is None:
            self._proceso = subprocess.Popen(comando, stdout=DEVNULL, stderr=PIPE)
        else:
            self._proceso = nodo.popen(comando, stdout=DEVNULL, stderr=PIPE)

    def detener(self) -> Path:
        """Detiene tcpdump y devuelve la ruta del .pcap."""
        self._proceso.send_signal(signal.SIGINT)
        try:
            self._proceso.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._proceso.kill()
        if self.ruta.exists():
            os.chmod(self.ruta, 0o644)  # legible para abrirlo en Wireshark sin sudo
        return self.ruta


def iniciar(capturas: list[Captura]) -> list[Captura]:
    """Espera a que las capturas ya lanzadas estén escuchando."""
    time.sleep(ESPERA_ARRANQUE_S)
    return capturas


def detener(capturas: list[Captura]) -> list[Path]:
    """Detiene todas las capturas."""
    time.sleep(ESPERA_CIERRE_S)
    return [c.detener() for c in capturas]


def contar_paquetes(ruta: Path, filtro: str) -> int:
    """Cuenta los paquetes de un .pcap que cumplen un filtro de tcpdump (ej. 'icmp')."""
    if not ruta.exists():
        return 0
    salida = subprocess.run(['tcpdump', '-nn', '-r', str(ruta), filtro], stdout=PIPE,
                            stderr=DEVNULL, text=True).stdout
    # Las líneas que empiezan con espacio son continuación del paquete anterior
    return sum(1 for linea in salida.splitlines() if linea and not linea[0].isspace())

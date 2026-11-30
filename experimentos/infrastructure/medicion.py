"""Una repetición de la medición: los dos flujos iperf3 a la vez y ping bajo carga.

No sabe qué escenario mide: solo usa la interfaz `Escenario` (host, ip_destino,
metadatos). Por eso STP y MPLS se miden con el mismo código.

    H2: un servidor iperf3 por flujo (puertos 5201 y 5202, uno por destino)
    H1: los dos clientes arrancan juntos, TCP durante `duracion_s`
    H1: ping cada 0,2 s a la IP del flujo A, desde el segundo 2 hasta 1 s antes
        del final, para medir la latencia con los enlaces llenos
"""

import datetime
import subprocess
import time
from subprocess import DEVNULL, PIPE, STDOUT

from experimentos.domain.modelos import Repeticion
from experimentos.domain.parseo import parsear_iperf3, parsear_ping
from experimentos.infrastructure.escenarios.base import Escenario
from experimentos.topologia import FLUJOS

ESPERA_SERVIDOR_S = 5.0   # máximo para que iperf3 -s empiece a escuchar
INICIO_PING_S = 2.0       # el ping arranca cuando TCP ya salió del arranque lento
INTERVALO_PING_S = 0.2
MARGEN_S = 20             # tiempo extra antes de dar un proceso por colgado
TIMEOUT_CONEXION_MS = 3000


def medir(escenario: Escenario, numero: int, duracion_s: int) -> Repeticion:
    """Mide una repetición sobre un escenario ya preparado.

    Args:
        escenario: Red construida y lista (dentro de un `with Escenario...`).
        numero: Número de repetición (1..N).
        duracion_s: Duración de los flujos iperf3.

    Raises:
        RuntimeError: Si un proceso no termina a tiempo o una salida no se puede leer.
    """
    fecha = datetime.datetime.now().isoformat(timespec='seconds')
    h1, h2 = escenario.host('h1'), escenario.host('h2')
    procesos: list[subprocess.Popen[str]] = []
    try:
        # -1: el servidor atiende un solo cliente y termina
        procesos += [h2.popen(['iperf3', '-s', '-1', '-p', str(f.puerto_iperf)],
                              stdout=DEVNULL, stderr=DEVNULL, text=True) for f in FLUJOS]
        _esperar_servidores(escenario, [f.puerto_iperf for f in FLUJOS])

        clientes = {}
        for flujo in FLUJOS:
            clientes[flujo.nombre] = h1.popen(
                ['iperf3', '-c', escenario.ip_destino(flujo), '-p', str(flujo.puerto_iperf),
                 '-t', str(duracion_s), '-J', '--connect-timeout', str(TIMEOUT_CONEXION_MS)],
                stdout=PIPE, stderr=STDOUT, text=True)
        procesos += clientes.values()

        time.sleep(INICIO_PING_S)
        cantidad = max(1, int((duracion_s - INICIO_PING_S - 1) / INTERVALO_PING_S))
        ping = h1.popen(['ping', '-c', str(cantidad), '-i', str(INTERVALO_PING_S),
                         escenario.ip_destino(FLUJOS[0])], stdout=PIPE, stderr=STDOUT, text=True)
        procesos.append(ping)

        salidas = {nombre: _esperar(cliente, duracion_s + MARGEN_S, f'iperf3 flujo {nombre}')
                   for nombre, cliente in clientes.items()}
        salida_ping = _esperar(ping, MARGEN_S, 'ping')
    finally:
        for proceso in procesos:
            if proceso.poll() is None:
                proceso.kill()
                proceso.wait()

    try:
        flujos = tuple(parsear_iperf3(salidas[f.nombre], f.nombre, escenario.ip_destino(f))
                       for f in FLUJOS)
        latencia = parsear_ping(salida_ping)
    except ValueError as error:
        raise RuntimeError(str(error)) from error
    return Repeticion(escenario=escenario.nombre, numero=numero, fecha=fecha,
                      duracion_s=duracion_s, flujos=flujos, latencia=latencia,
                      metadatos=escenario.metadatos())


def _esperar_servidores(escenario: Escenario, puertos: list[int]) -> None:
    """Espera a que H2 escuche en todos los puertos (sin esto, el cliente puede llegar antes)."""
    h2 = escenario.host('h2')
    limite = time.monotonic() + ESPERA_SERVIDOR_S
    while time.monotonic() < limite:
        escuchando = h2.cmd('ss -ltnH')
        if all(f':{puerto} ' in escuchando for puerto in puertos):
            return
        time.sleep(0.1)
    raise RuntimeError(f'iperf3 -s no empezó a escuchar en {puertos} dentro de H2')


def _esperar(proceso: subprocess.Popen[str], timeout_s: float, nombre: str) -> str:
    try:
        salida, _ = proceso.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f'{nombre} no terminó en {timeout_s:.0f} s') from error
    return salida or ''

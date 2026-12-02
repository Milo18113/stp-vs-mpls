"""Pruebas del dominio y de los archivos de resultados. No necesitan Mininet ni la VM.

Correr desde la raíz del repo (también en Windows):
    python -m unittest discover -s tests -v

Las salidas de ejemplo de tests/datos/ son reales: iperf3 3.16 y ping de
iputils dentro de Mininet.
"""

import json
import tempfile
import unittest
from pathlib import Path

from experimentos.domain.estadistica import estadistica, resumir
from experimentos.domain.modelos import Latencia, Repeticion, ResultadoFlujo, ResumenEscenario
from experimentos.domain.parseo import (bytes_transmitidos, paquetes_enviados, parsear_iperf3,
                                        parsear_ping)
from experimentos.infrastructure import resultados

DATOS = Path(__file__).parent / 'datos'


def leer(nombre: str) -> str:
    return (DATOS / nombre).read_text(encoding='utf-8')


def repeticion(escenario: str, numero: int, a: float, b: float, rtt: float = 20.0,
               duracion_s: int = 30) -> Repeticion:
    return Repeticion(
        escenario=escenario, numero=numero, fecha='2026-11-30T10:00:00', duracion_s=duracion_s,
        flujos=(ResultadoFlujo('A', '10.0.2.11', a, 3), ResultadoFlujo('B', '10.0.2.12', b, 5)),
        latencia=Latencia(rtt - 5, rtt, rtt + 5, 1.5, 0.0),
        metadatos={'lsp': ['A: ...', 'B: ...'], 'mb_por_r2': 36.5})


class ParseoIperf3(unittest.TestCase):

    def test_salida_real(self) -> None:
        flujo = parsear_iperf3(leer('iperf3_cliente.json'), 'A', '10.0.2.11')
        self.assertEqual(flujo, ResultadoFlujo('A', '10.0.2.11', 9.171, 0))

    def test_ignora_texto_antes_del_json(self) -> None:
        flujo = parsear_iperf3('aviso de mnexec\n' + leer('iperf3_cliente.json'), 'B', '10.0.2.12')
        self.assertEqual(flujo.mbps_recibidos, 9.171)

    def test_error_de_conexion(self) -> None:
        with self.assertRaisesRegex(ValueError, 'Connection refused'):
            parsear_iperf3(leer('iperf3_error.json'), 'A', '10.0.2.11')

    def test_sin_json(self) -> None:
        with self.assertRaisesRegex(ValueError, 'no devolvió JSON'):
            parsear_iperf3('iperf3: command not found', 'A', '10.0.2.11')


class ParseoPing(unittest.TestCase):

    def test_salida_real(self) -> None:
        self.assertEqual(parsear_ping(leer('ping.txt')), Latencia(0.018, 0.045, 0.071, 0.017, 0.0))

    def test_perdida_parcial_con_errores(self) -> None:
        salida = ('--- 10.0.2.11 ping statistics ---\n'
                  '135 packets transmitted, 131 received, +2 errors, 2.96296% packet loss,'
                  ' time 27s\n'
                  'rtt min/avg/max/mdev = 12.1/48.7/97.3/15.2 ms, pipe 2\n')
        latencia = parsear_ping(salida)
        self.assertAlmostEqual(latencia.perdida_pct, 2.96296)
        self.assertEqual(latencia.rtt_promedio_ms, 48.7)

    def test_sin_respuestas(self) -> None:
        with self.assertRaisesRegex(ValueError, 'sin respuestas'):
            parsear_ping(leer('ping_sin_respuesta.txt'))

    def test_sin_resumen(self) -> None:
        with self.assertRaises(ValueError):
            parsear_ping('ping: connect: Network is unreachable')


class ParseoProcNetDev(unittest.TestCase):

    def test_bytes_transmitidos(self) -> None:
        self.assertEqual(bytes_transmitidos(leer('proc_net_dev.txt'), 'h1-eth0'), 2543525)
        self.assertEqual(bytes_transmitidos(leer('proc_net_dev.txt'), 'lo'), 0)

    def test_interfaz_inexistente(self) -> None:
        with self.assertRaises(ValueError):
            bytes_transmitidos(leer('proc_net_dev.txt'), 'r9-eth0')

    def test_paquetes_enviados(self) -> None:
        paquetes = paquetes_enviados(leer('proc_net_dev.txt'))
        self.assertEqual(set(paquetes), {'lo', 'h1-eth0'})
        self.assertEqual(paquetes['lo'], 0)
        self.assertEqual(paquetes['h1-eth0'], 91)


class Estadistica(unittest.TestCase):

    def test_desviacion_muestral(self) -> None:
        # media 10, desviación muestral sqrt(2.5) = 1.581
        e = estadistica([8, 9, 10, 11, 12])
        self.assertEqual((e.media, e.desviacion, e.cv_pct, e.n), (10.0, 1.581, 15.81, 5))

    def test_un_valor(self) -> None:
        self.assertEqual(estadistica([9.4]).desviacion, 0.0)

    def test_media_cero(self) -> None:
        self.assertEqual(estadistica([0.0, 0.0]).cv_pct, 0.0)

    def test_vacio(self) -> None:
        with self.assertRaises(ValueError):
            estadistica([])

    def test_resumir(self) -> None:
        reps = [repeticion('mpls', 1, 9.0, 9.2, rtt=30), repeticion('mpls', 2, 9.4, 9.0, rtt=40)]
        resumen = resumir(reps)
        self.assertEqual(resumen.escenario, 'mpls')
        self.assertEqual(resumen.mbps_por_flujo['A'].media, 9.2)
        self.assertEqual(resumen.mbps_por_flujo['B'].media, 9.1)
        self.assertEqual(resumen.suma_mbps.media, 18.3)
        self.assertEqual(resumen.rtt_promedio_ms.media, 35.0)

    def test_no_mezcla_escenarios_ni_duraciones(self) -> None:
        with self.assertRaisesRegex(ValueError, 'escenarios'):
            resumir([repeticion('stp', 1, 5, 5), repeticion('mpls', 1, 9, 9)])
        with self.assertRaisesRegex(ValueError, 'duraciones'):
            resumir([repeticion('stp', 1, 5, 5), repeticion('stp', 2, 5, 5, duracion_s=10)])


class ArchivosDeResultados(unittest.TestCase):

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_ida_y_vuelta_de_una_repeticion(self) -> None:
        original = repeticion('stp', 3, 4.9, 4.8)
        ruta = resultados.guardar_repeticion(original, self.dir)
        self.assertEqual(ruta, self.dir / 'stp' / 'rep_03.json')
        datos = json.loads(ruta.read_text(encoding='utf-8'))
        self.assertEqual(datos['suma_mbps'], 9.7)
        self.assertEqual(resultados.leer_repeticiones('stp', self.dir), [original])

    def test_archivar_anteriores(self) -> None:
        resultados.guardar_repeticion(repeticion('mpls', 1, 9, 9), self.dir)
        destino = resultados.archivar_anteriores('mpls', self.dir)
        self.assertIsNotNone(destino)
        self.assertEqual(resultados.leer_repeticiones('mpls', self.dir), [])
        self.assertTrue((destino / 'rep_01.json').exists())
        self.assertIsNone(resultados.archivar_anteriores('mpls', self.dir))

    def test_resumen(self) -> None:
        resumenes = {'stp': resumir([repeticion('stp', 1, 4.9, 4.7)]),
                     'mpls': resumir([repeticion('mpls', 1, 9.3, 9.2)])}
        resultados.guardar_resumen(resumenes, 30, self.dir)
        leidos = resultados.leer_resumen(self.dir)
        self.assertEqual(leidos, resumenes)
        self.assertIsInstance(leidos['mpls'], ResumenEscenario)
        datos = json.loads((self.dir / 'resumen.json').read_text(encoding='utf-8'))
        self.assertEqual(datos['duracion_s'], 30)


if __name__ == '__main__':
    unittest.main()

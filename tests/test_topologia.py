"""Pruebas del dibujo de la topología del dashboard: no necesitan Streamlit ni Mininet."""

import unittest

from dashboard.topologia import MODOS, svg_topologia


class PruebasTopologia(unittest.TestCase):
    def test_stp_marca_el_enlace_bloqueado_y_no_usa_etiquetas(self) -> None:
        html = svg_topologia('stp', 4.75, 4.75)
        self.assertIn('s4-eth2 bloqueado', html)
        self.assertIn('raíz', html)
        self.assertNotIn('>100<', html)

    def test_mpls_muestra_las_cuatro_etiquetas_y_los_cuatro_routers(self) -> None:
        html = svg_topologia('mpls', 9.48, 9.48)
        for etiqueta in ('100', '101', '200', '201'):
            self.assertIn(f'>{etiqueta}<', html)
        self.assertIn('>r4<', html)
        self.assertNotIn('bloqueado', html)

    def test_cantidad_de_paquetes_es_proporcional_a_los_mbps(self) -> None:
        # Con STP cada flujo lleva ~4,75 Mbps (2 paquetes) y con MPLS ~9,48 (4 paquetes)
        stp = svg_topologia('stp', 4.75, 4.75).count('<circle r="6"')
        mpls = svg_topologia('mpls', 9.48, 9.48).count('<circle r="6"')
        self.assertEqual(stp, 4)
        self.assertEqual(mpls, 8)

    def test_cada_modo_genera_un_svg_y_uno_desconocido_falla(self) -> None:
        for modo in MODOS:
            self.assertIn('<svg', svg_topologia(modo, 5, 5))
        with self.assertRaises(ValueError):
            svg_topologia('rstp', 5, 5)


if __name__ == '__main__':
    unittest.main()

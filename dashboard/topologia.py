"""Dibujo animado de la topología para la pestaña «Topología» del dashboard.

Son funciones puras: reciben las tasas medidas y devuelven HTML con un SVG. No leen
archivos ni usan Streamlit, así que se pueden probar sin abrir el dashboard.

Los paquetes se mueven con animaciones SMIL del propio SVG (sin JavaScript). La
animación es ilustrativa: lo único que sale de las mediciones es cuántos paquetes
lleva cada flujo (proporcional a sus Mbps).
"""

MODOS = ('stp', 'tormenta', 'mpls')

# Posiciones de los nodos en el SVG: H1, n1, n2 (arriba), n3 (abajo), n4, H2
H1, N1, N2, N3, N4, H2 = (50, 170), (190, 170), (390, 70), (390, 270), (590, 170), (710, 170)

CAMINO_POR_N2 = 'M50,170 L190,170 L390,70 L590,170 L710,170'
CAMINO_POR_N3 = 'M50,170 L190,170 L390,270 L590,170 L710,170'
CICLO = 'M190,170 L390,70 L590,170 L390,270 Z'  # s1 - s2 - s4 - s3 - s1

COLOR_A, COLOR_B, COLOR_TORMENTA = '#1b9e77', '#7570b3', '#d62728'
MBPS_POR_PAQUETE = 2.4  # con ~9,5 Mbps por flujo se ven 4 paquetes; con ~4,75, 2
SEGUNDOS_POR_VUELTA = 4


def _paquetes(camino: str, cantidad: int, color: str, segundos: float = SEGUNDOS_POR_VUELTA) -> str:
    """`cantidad` puntos repartidos a lo largo del camino y moviéndose sin parar."""
    puntos = []
    for i in range(cantidad):
        inicio = -segundos * i / cantidad  # negativo: ya están repartidos desde el primer cuadro
        puntos.append(
            f'<circle r="6" fill="{color}"><animateMotion dur="{segundos}s" begin="{inicio:.2f}s" '
            f'repeatCount="indefinite" path="{camino}"/></circle>')
    return ''.join(puntos)


def _enlace(a: tuple[int, int], b: tuple[int, int], estilo: str = '') -> str:
    return (f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#9aa0a6" '
            f'stroke-width="4" {estilo}/>')


def _nodo(posicion: tuple[int, int], texto: str, nota: str = '') -> str:
    x, y = posicion
    figura = (f'<circle cx="{x}" cy="{y}" r="24" fill="#ffffff" stroke="#444" stroke-width="2"/>'
              f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-size="15" '
              f'font-weight="bold">{texto}</text>')
    if nota:
        figura += f'<text x="{x}" y="{y + 44}" text-anchor="middle" font-size="12" fill="#555">{nota}</text>'
    return figura


def _etiqueta(x: int, y: int, valor: str) -> str:
    """Etiqueta MPLS sobre un enlace del núcleo."""
    return (f'<rect x="{x - 20}" y="{y - 12}" width="40" height="22" rx="5" fill="#fff3cd" '
            f'stroke="#b8860b"/><text x="{x}" y="{y + 4}" text-anchor="middle" font-size="13" '
            f'font-weight="bold">{valor}</text>')


def svg_topologia(modo: str, mbps_a: float, mbps_b: float) -> str:
    """HTML con la topología animada de un modo: 'stp', 'tormenta' o 'mpls'.

    Args:
        modo: Qué se muestra (ver MODOS).
        mbps_a: Mbps medios del flujo A en este escenario (define cuántos paquetes lleva).
        mbps_b: Mbps medios del flujo B.
    """
    if modo not in MODOS:
        raise ValueError(f'modo desconocido: {modo!r} (usar uno de {MODOS})')
    paquetes_a = max(1, round(mbps_a / MBPS_POR_PAQUETE))
    paquetes_b = max(1, round(mbps_b / MBPS_POR_PAQUETE))
    nombre = 'r' if modo == 'mpls' else 's'

    enlaces = [_enlace(H1, N1), _enlace(N1, N2), _enlace(N1, N3), _enlace(N2, N4),
               _enlace(N4, H2)]
    # El enlace s3-s4 solo se dibuja bloqueado cuando STP está activo
    if modo == 'stp':
        enlaces.append(_enlace(N3, N4, 'stroke-dasharray="8 6" style="stroke:#d62728"'))
        extra = ('<text x="490" y="226" text-anchor="middle" font-size="20" fill="#d62728" '
                 'font-weight="bold">✕</text><text x="490" y="258" text-anchor="middle" '
                 'font-size="12" fill="#d62728">s4-eth2 bloqueado</text>')
        animacion = (_paquetes(CAMINO_POR_N2, paquetes_a, COLOR_A)
                     + _paquetes(CAMINO_POR_N2, paquetes_b, COLOR_B, SEGUNDOS_POR_VUELTA * 1.1))
        nodos = (_nodo(N1, f'{nombre}1', 'raíz') + _nodo(N2, f'{nombre}2')
                 + _nodo(N3, f'{nombre}3') + _nodo(N4, f'{nombre}4'))
    elif modo == 'tormenta':
        enlaces.append(_enlace(N3, N4))
        extra = ('<text x="390" y="175" text-anchor="middle" font-size="14" fill="#d62728" '
                 'font-weight="bold">el broadcast da vueltas sin fin</text>')
        animacion = _paquetes(CICLO, 14, COLOR_TORMENTA, 3)
        nodos = (_nodo(N1, f'{nombre}1', 'sin STP') + _nodo(N2, f'{nombre}2')
                 + _nodo(N3, f'{nombre}3') + _nodo(N4, f'{nombre}4'))
    else:
        enlaces.append(_enlace(N3, N4))
        extra = (_etiqueta(290, 105, '100') + _etiqueta(490, 105, '101')
                 + _etiqueta(290, 245, '200') + _etiqueta(490, 245, '201'))
        animacion = (_paquetes(CAMINO_POR_N2, paquetes_a, COLOR_A)
                     + _paquetes(CAMINO_POR_N3, paquetes_b, COLOR_B))
        nodos = (_nodo(N1, f'{nombre}1', 'push') + _nodo(N2, f'{nombre}2', 'swap')
                 + _nodo(N3, f'{nombre}3', 'swap') + _nodo(N4, f'{nombre}4', 'pop'))

    hosts = _nodo(H1, 'H1') + _nodo(H2, 'H2', '.11 y .12')
    leyenda = ''
    if modo != 'tormenta':
        leyenda = (f'<circle cx="60" cy="318" r="6" fill="{COLOR_A}"/><text x="72" y="323" '
                   f'font-size="13">flujo A (a .11)</text><circle cx="200" cy="318" r="6" '
                   f'fill="{COLOR_B}"/><text x="212" y="323" font-size="13">flujo B (a .12)</text>')
    return ('<div style="background:#fff;border-radius:8px;font-family:sans-serif">'
            # max-width: si no, en pantallas anchas el dibujo crece más que el marco y se corta
            '<svg viewBox="0 0 760 340" width="100%" xmlns="http://www.w3.org/2000/svg" '
            'style="max-width:860px;display:block;margin:0 auto">'
            + ''.join(enlaces) + extra + animacion + nodos + hosts + leyenda + '</svg></div>')

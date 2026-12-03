"""Dashboard de resultados STP vs MPLS (fase 4).

Solo lee los JSON de resultados/ con infrastructure/resultados.py: no corre
Mininet, así que funciona en Windows. Desde la raíz del repo:

    pip install -r dashboard/requirements.txt
    streamlit run dashboard/app.py

Vistas: topología animada (abre primero), comparación de las tasas, estabilidad
por repetición, latencia bajo carga, contexto (camino de STP y LSP de MPLS) y la
tabla con todos los datos.
"""

import sys
from pathlib import Path

# Streamlit corre este archivo desde dashboard/; la raíz del repo hace falta para importar experimentos/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402
import streamlit.components.v1 as components  # noqa: E402

from dashboard.topologia import svg_topologia  # noqa: E402
from experimentos.config import DIR_RESULTADOS  # noqa: E402
from experimentos.domain.estadistica import resumir  # noqa: E402
from experimentos.domain.modelos import ESCENARIOS, Repeticion, ResumenEscenario  # noqa: E402
from experimentos.infrastructure import resultados  # noqa: E402
from experimentos.topologia import BW_NUCLEO_MBPS  # noqa: E402

NOMBRES = {'stp': 'STP', 'mpls': 'MPLS'}
# Paleta categórica validada (azul y naranja): distinguibles también con daltonismo
COLORES = {'stp': '#257de0', 'mpls': '#f47230'}
GRIS = '#666666'
ESTILO = dict(template='plotly_white', font=dict(size=14), margin=dict(t=40, r=20, b=40, l=60),
              legend=dict(orientation='h', yanchor='bottom', y=1.02, x=0))


@st.cache_data
def cargar(directorio: str) -> tuple[dict[str, list[Repeticion]], dict[str, ResumenEscenario]]:
    """Repeticiones de cada escenario y su resumen (recalculado con domain/estadistica.py)."""
    reps = {e: resultados.leer_repeticiones(e, Path(directorio)) for e in ESCENARIOS}
    reps = {e: lista for e, lista in reps.items() if lista}
    return reps, {e: resumir(lista) for e, lista in reps.items()}


def tabla_completa(reps: dict[str, list[Repeticion]]) -> pd.DataFrame:
    filas = []
    for escenario, lista in reps.items():
        for r in lista:
            flujos = {f.flujo: f for f in r.flujos}
            filas.append({
                'Escenario': NOMBRES[escenario], 'Repetición': r.numero, 'Fecha': r.fecha,
                'Flujo A (Mbps)': flujos['A'].mbps_recibidos, 'Flujo B (Mbps)': flujos['B'].mbps_recibidos,
                'Suma (Mbps)': round(r.suma_mbps, 3),
                'Retransmisiones A': flujos['A'].retransmisiones,
                'Retransmisiones B': flujos['B'].retransmisiones,
                'RTT mín (ms)': r.latencia.rtt_min_ms, 'RTT prom (ms)': r.latencia.rtt_promedio_ms,
                'RTT máx (ms)': r.latencia.rtt_max_ms, 'Pérdida de ping (%)': r.latencia.perdida_pct,
            })
    return pd.DataFrame(filas)


def grafico_comparacion(resumenes: dict[str, ResumenEscenario]) -> go.Figure:
    """Barras por flujo y escenario, media ± desviación, con las referencias de 10 y 20 Mbps."""
    fig = go.Figure()
    categorias = ['Flujo A', 'Flujo B', 'Suma']
    for escenario, resumen in resumenes.items():
        valores = [resumen.mbps_por_flujo['A'], resumen.mbps_por_flujo['B'], resumen.suma_mbps]
        fig.add_bar(
            name=NOMBRES[escenario], x=categorias, y=[v.media for v in valores],
            error_y=dict(type='data', array=[v.desviacion for v in valores], color=GRIS, thickness=1.5),
            marker=dict(color=COLORES[escenario], cornerradius=4),
            # Etiqueta dentro de la barra, abajo, para no chocar con la barra de error
            text=[f'{v.media:.2f}' for v in valores], textposition='inside',
            insidetextanchor='start', textfont=dict(color='#191919'),
            customdata=[[v.desviacion, v.cv_pct, v.n] for v in valores],
            hovertemplate=(f'<b>{NOMBRES[escenario]}</b> · %{{x}}<br>%{{y:.2f}} ± %{{customdata[0]:.2f}}'
                           ' Mbps<br>CV %{customdata[1]:.1f} % · n = %{customdata[2]}<extra></extra>'))
    for valor, texto in ((BW_NUCLEO_MBPS, 'un camino (10 Mbps)'),
                         (2 * BW_NUCLEO_MBPS, 'dos caminos (20 Mbps)')):
        fig.add_hline(y=valor, line=dict(color=GRIS, dash='dash', width=1),
                      annotation_text=texto, annotation_position='top left',
                      annotation_font_color=GRIS)
    fig.update_layout(**ESTILO, barmode='group', bargap=0.3, bargroupgap=0.05,
                      yaxis=dict(title='Mbps recibidos por H2', range=[0, 2 * BW_NUCLEO_MBPS * 1.15]))
    return fig


def grafico_estabilidad(reps: dict[str, list[Repeticion]], metrica: str) -> go.Figure:
    """Un punto por repetición: muestra si las 5 corridas dieron lo mismo."""
    fig = go.Figure()
    for escenario, lista in reps.items():
        if metrica == 'Suma':
            valores = [r.suma_mbps for r in lista]
        else:
            flujo = metrica[-1]
            valores = [next(f.mbps_recibidos for f in r.flujos if f.flujo == flujo) for r in lista]
        fig.add_scatter(name=NOMBRES[escenario], x=[r.numero for r in lista], y=valores,
                        mode='lines+markers', line=dict(color=COLORES[escenario], width=2),
                        marker=dict(size=10, color=COLORES[escenario], line=dict(color='white', width=2)),
                        hovertemplate=f'<b>{NOMBRES[escenario]}</b> · repetición %{{x}}<br>'
                                      '%{y:.2f} Mbps<extra></extra>')
    fig.update_layout(**ESTILO, xaxis=dict(title='Repetición', dtick=1),
                      yaxis=dict(title=f'{metrica} (Mbps)', range=[0, 2 * BW_NUCLEO_MBPS * 1.1]))
    return fig


def grafico_latencia(reps: dict[str, list[Repeticion]]) -> go.Figure:
    """RTT promedio de cada repetición, como caja por escenario."""
    fig = go.Figure()
    for escenario, lista in reps.items():
        fig.add_box(name=NOMBRES[escenario], y=[r.latencia.rtt_promedio_ms for r in lista],
                    boxpoints='all', jitter=0.3, pointpos=0,
                    marker=dict(color=COLORES[escenario], size=10, line=dict(color='white', width=2)),
                    line=dict(color=COLORES[escenario], width=2),
                    hovertemplate=f'<b>{NOMBRES[escenario]}</b><br>RTT promedio %{{y:.1f}} ms<extra></extra>')
    fig.update_layout(**ESTILO, showlegend=False, yaxis=dict(title='RTT promedio bajo carga (ms)',
                                                             rangemode='tozero'))
    return fig


def mostrar_topologia(reps: dict[str, list[Repeticion]], resumenes: dict[str, ResumenEscenario]) -> None:
    """Topología animada de STP, de la tormenta sin STP y de MPLS, con las cifras medidas."""
    tormenta = resultados.leer_tormenta(Path(DIR_RESULTADOS))
    modos = {'stp': 'STP', 'tormenta': 'Sin STP (tormenta)', 'mpls': 'MPLS'}
    disponibles = [m for m in modos if (m in resumenes) or (m == 'tormenta' and tormenta)]
    modo = st.radio('Qué mostrar', disponibles, format_func=modos.get, horizontal=True)

    escenario = 'mpls' if modo == 'mpls' else 'stp'  # la tormenta usa la red de STP
    if escenario in resumenes:
        por_flujo = resumenes[escenario].mbps_por_flujo
        mbps_a, mbps_b = por_flujo['A'].media, por_flujo['B'].media
    else:
        mbps_a = mbps_b = 0
    components.html(svg_topologia(modo, mbps_a, mbps_b), height=400)

    if modo == 'stp':
        meta = reps['stp'][0].metadatos
        st.markdown(
            f"STP deja **un solo camino activo**: bloquea `s4-eth2` para romper el ciclo. Los dos "
            f"flujos comparten s1 → s2 → s4: **{mbps_a:.2f} + {mbps_b:.2f} = "
            f"{resumenes['stp'].suma_mbps.media:.2f} Mbps** (media de {resumenes['stp'].suma_mbps.n} "
            f"repeticiones). Tarda ~{meta.get('segundos_convergencia', '?')} s en converger.")
    elif modo == 'tormenta':
        sin_stp, con_stp = f"{tormenta['sin_stp']:,}".replace(',', ' '), tormenta['con_stp']
        st.markdown(
            f'Sin STP el ciclo s1 – s2 – s4 – s3 hace circular un solo broadcast sin fin: '
            f'**{sin_stp} paquetes en 5 s**, frente a **{con_stp}** con STP. Una trama Ethernet '
            f'no tiene TTL. Solo dentro de Mininet.')
    else:
        st.markdown(
            f"Cada flujo tiene su LSP, con la etiqueta que cambia en cada router (R1 inserta, "
            f"R2 y R3 intercambian, R4 quita): **{mbps_a:.2f} + {mbps_b:.2f} = "
            f"{resumenes['mpls'].suma_mbps.media:.2f} Mbps**"
            + (f" ({resumenes['mpls'].suma_mbps.media / resumenes['stp'].suma_mbps.media:.2f} "
               'veces STP).' if 'stp' in resumenes else '.'))
    st.caption('Animación ilustrativa: lo medido es la cantidad de paquetes por flujo '
               '(proporcional a sus Mbps) y las cifras de abajo.')


def main() -> None:
    st.set_page_config(page_title='STP vs MPLS', layout='wide')
    st.title('STP vs MPLS en Mininet')
    st.caption('Misma topología con dos caminos de 10 Mbps y el mismo tráfico: dos flujos TCP '
               'simultáneos de iperf3 de H1 a H2. Hipótesis: STP bloquea un camino y aprovecha '
               '~10 Mbps; MPLS reparte los flujos en dos LSP y aprovecha ~20 Mbps.')

    reps, resumenes = cargar(str(DIR_RESULTADOS))
    if not reps:
        st.warning(f'No hay resultados en {DIR_RESULTADOS}. En la VM, corran: '
                   '`sudo python3 -m experimentos.correr`')
        st.stop()

    # -- Cifras principales ------------------------------------------------------
    columnas = st.columns(len(resumenes) + 1)
    for columna, (escenario, resumen) in zip(columnas, resumenes.items(), strict=False):
        suma = resumen.suma_mbps
        columna.metric(f'Suma {NOMBRES[escenario]}', f'{suma.media:.2f} Mbps')
        columna.caption(f'± {suma.desviacion:.2f} Mbps · CV {suma.cv_pct:.1f} % · n = {suma.n}')
    if 'stp' in resumenes and 'mpls' in resumenes:
        razon = resumenes['mpls'].suma_mbps.media / resumenes['stp'].suma_mbps.media
        columnas[-1].metric('MPLS / STP', f'{razon:.2f} veces')
        columnas[-1].caption('capacidad aprovechada por MPLS frente a STP')
    duraciones = sorted({r.duracion_s for lista in reps.values() for r in lista})
    st.caption(f"{', '.join(f'{NOMBRES[e]}: {len(lista)} repeticiones' for e, lista in reps.items())}"
               f" de {', '.join(map(str, duraciones))} s, intercaladas, con la red armada desde cero.")

    topologia, comparacion, estabilidad, latencia, contexto, datos = st.tabs(
        ['Topología', 'Comparación', 'Estabilidad', 'Latencia', 'Contexto', 'Datos'])

    with topologia:
        mostrar_topologia(reps, resumenes)

    with comparacion:
        st.plotly_chart(grafico_comparacion(resumenes), width='stretch')
        st.markdown('Media ± desviación estándar muestral de las repeticiones. Las líneas marcan '
                    'la capacidad de un camino y de dos. En STP los dos flujos comparten el único '
                    'camino activo; en MPLS cada flujo tiene su LSP.')

    with estabilidad:
        metrica = st.radio('Métrica', ['Suma', 'Flujo A', 'Flujo B'], horizontal=True)
        st.plotly_chart(grafico_estabilidad(reps, metrica), width='stretch')
        st.markdown('La suma casi no cambia entre repeticiones (CV bajo). En STP, el reparto entre '
                    'los flujos sí puede variar: compiten por un solo enlace y TCP no garantiza un '
                    'reparto parejo. En MPLS no compiten.')

    with latencia:
        st.plotly_chart(grafico_latencia(reps), width='stretch')
        st.markdown('RTT de `ping` de H1 a 10.0.x.11 mientras corren los dos flujos. Con los enlaces '
                    'saturados, el RTT mide cuánto se llenó la cola del enlace de 10 Mbps '
                    '(*bufferbloat*), no lo largo del camino: no indica que un protocolo reenvíe '
                    'más rápido que el otro.')
        tabla = tabla_completa(reps)
        st.dataframe(tabla[['Escenario', 'Repetición', 'RTT mín (ms)', 'RTT prom (ms)',
                            'RTT máx (ms)', 'Pérdida de ping (%)', 'Retransmisiones A',
                            'Retransmisiones B']], hide_index=True, width='stretch')

    with contexto:
        izquierda, derecha = st.columns(2)
        if 'stp' in reps:
            meta = reps['stp'][0].metadatos
            izquierda.subheader('STP: un camino activo')
            izquierda.markdown(
                f"- Raíz: **{meta.get('raiz', '?')}**\n"
                f"- Puerto bloqueado: **{', '.join(meta.get('puertos_bloqueados', []) or ['?'])}**\n"
                f"- Convergencia: **{meta.get('segundos_convergencia', '?')} s**\n"
                '- Camino de los dos flujos: H1 → s1 → s2 → s4 → H2\n'
                '- El enlace s3 – s4 queda ocioso')
        if 'mpls' in reps:
            meta = reps['mpls'][0].metadatos
            derecha.subheader('MPLS: dos LSP')
            lsp = meta.get('lsp', [])
            lineas = '\n'.join(f'- LSP {x}' for x in (lsp if isinstance(lsp, list) else [lsp]))
            derecha.markdown(
                f"{lineas}\n- MTU del núcleo: **{meta.get('mtu_nucleo', '?')}**\n"
                f"- Tráfico por R2: **{meta.get('mb_por_r2', '?')} MB** · por R3: "
                f"**{meta.get('mb_por_r3', '?')} MB** (repetición 1)\n"
                '- Las respuestas de H2 vuelven por IP, siempre por R2')

    with datos:
        st.dataframe(tabla_completa(reps), hide_index=True, width='stretch')
        st.caption(f'Fuente: {DIR_RESULTADOS}')


main()

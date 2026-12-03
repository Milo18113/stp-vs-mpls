# Plan del informe y la presentación: todo listo hoy a las 00:00

Escrito el 2 dic, ~20:45, por Emilio (con agente). La lista de tareas sigue siendo [PLAN.md](../PLAN.md); este archivo solo ordena en el tiempo las tareas de las fases 5 y 6 y dice qué va en el informe y en las diapositivas. Al cerrar cada tarea, se marca en PLAN.md con su evidencia, no aquí.

**Meta:** todo listo **hoy, mié 2 dic, a medianoche** (00:00 del jue 3): informe subido a D2L, diapositivas terminadas, revisiones cruzadas hechas y un ensayo. Mañana (jue 3) solo queda presentar.

## Dónde se trabaja

Los dos archivos están en el Google Drive de Emilio. Se editan a mano o con Claude, usando el conector de Google Drive de claude.ai:

- **Informe (Google Docs):** <https://docs.google.com/document/d/1vnADmsv4tjfLqIAyCxn53eSdZDyTtfw8SshmbAjUxYM/edit>
- **Presentación (Google Slides):** <https://docs.google.com/presentation/d/1KwDCIbIFKf27bWi4qe9gERuaSNnNWdyLYd4btHPsSzk/edit>

Emilio debe compartir los dos con Andrés como editor.

Estado inicial de los archivos:

- **Informe:** las 12 secciones con su título. Las de Emilio (1, 3, 4, 8 y 12) ya están escritas, con la tabla de la tormenta llena. Las de Andrés (2, 5, 6, 7, 9, 10 y 11) tienen un bloque «✍️ Andrés:» con lo que va y las cifras. La sección 9 ya tiene la tabla de resultados. Las figuras están marcadas como `[Figura: ruta]` y hay que insertarlas a mano desde el repo.
- **Presentación:** las 12 diapositivas del guion, con sus viñetas, 5 imágenes (stp_show, swap en R2 y 3 capturas del dashboard) y, en las notas del orador, quién presenta, el tiempo y qué decir. Falta el diseño (tema, colores) y el diagrama de la topología.

## Esta noche

| Hora | Emilio | Andrés | Tareas |
|---|---|---|---|
| 20:45–20:55 | Compartir los dos archivos con Andrés. Revisar en D2L la hora de entrega y, si está, la hora y duración de la presentación | Abrir los dos archivos | T5.1, T6.1 |
| 20:55–21:45 | Releer sus secciones del informe (1, 3, 4, 8 y 12) e insertar sus figuras. Después, el diseño de la presentación y sus diapositivas (1–5, 9) | Reemplazar cada «✍️ Andrés:» por texto (secciones 2, 5, 6, 7, 9, 10 y 11) e insertar sus figuras | T5.2, T5.3, T5.4, T6.4 |
| 21:45–22:10 | Revisar las secciones 9–11 (T5.4) | Releer las secciones de Emilio y dejar comentarios | T5.4 |
| 22:10–22:20 | Juntos: recorrer los 10 requisitos del profesor y cerrar T5.6 | | T5.6 |
| 22:20–22:35 | Juntos: releer el informe completo, exportar a PDF y subirlo a D2L con el enlace al repo | | T5.8, T5.9 |
| 22:35–23:00 | Terminar sus diapositivas; dashboard abierto para la demo y plan B listo | Terminar sus diapositivas (6–8, 10–11) | T6.4, T6.5 |
| 23:00–23:30 | **Revisiones cruzadas como estudio:** lee `mpls.py`, `verificar_mpls.py`, `medicion.py`, `correr.py` y `domain/` | **Revisiones cruzadas como estudio:** lee `stp.py`, `ovs_stp.py`, `verificar_stp.py`, `tormenta_broadcast.py` y `dashboard/app.py` | T1.4, T2.3, T3.6, T4.5 |
| 23:30–23:45 | Juntos: explicación cruzada (Emilio explica MPLS y la medición; Andrés, STP, la tormenta y el dashboard) y las 10 preguntas de defensa | | T6.2, T6.3 |
| 23:45–00:00 | Juntos: un ensayo cronometrado | | T6.6 |

Mañana, antes de presentar: un segundo ensayo si hay tiempo, y 30 min antes dejar abiertos la VM, el dashboard y las diapositivas.

**Corte de seguridad:** a las 22:35 el informe se sube **sí o sí**, con lo que haya. Si la hora de D2L es antes, manda esa.

## Informe: estructura

Las cifras ya están en PLAN.md (resultados de T1.2, T1.3, T2.2, T3.5 y T5.6). Para el informe hay que copiarlas de ahí o de `resultados/`, no rehacerlas.

| # | Sección | Quién | Fuente | Estado en el Doc |
|---|---|---|---|---|
| 1 | Introducción y problema, hipótesis | Emilio | `informe/parte_emilio.md` §1 | Escrita |
| 2 | Etapa 1: validación de Mininet y MPLS, con las figuras 1–7 | Andrés | `etapa1/README.md`, `etapa1/corrida_andres/figuras/` | Guía |
| 3 | Escenario STP | Emilio | `parte_emilio.md` §2 | Escrita |
| 4 | Tormenta de broadcast | Emilio | `parte_emilio.md` §3, `resultados/tormenta/` | Escrita, con tabla |
| 5 | Escenario MPLS: LSP, etiquetas, sysctl, MTU 1600, respuestas por R2, `rp_filter=0` | Andrés | `TOPOLOGIA.md`, `mpls.py`, `resultados/mpls/verificacion/` | Guía |
| 6 | Diferencias con la propuesta v2 | Andrés | Propuesta, `TOPOLOGIA.md` | Guía |
| 7 | Metodología de medición | Andrés | `experimentos/README.md` | Guía |
| 8 | Visualización: el dashboard | Emilio | `parte_emilio.md` §4, `dashboard/capturas/` | Escrita |
| 9 | Resultados | Andrés (revisa Emilio) | `resultados/resumen.json` | Tabla lista; falta el texto |
| 10 | Resultados no esperados | Andrés (revisa Emilio) | PLAN.md T1.3, T3.5 y T5.6 | Guía |
| 11 | Conclusiones limitadas al montaje y trabajo futuro | Andrés (revisa Emilio) | Propuesta v2, «Límite de las conclusiones» | Guía |
| 12 | Reproducibilidad | Emilio | `README.md`, `experimentos/README.md` | Escrita |

**Antes de subir**, revisar contra la rúbrica: 2b resultados e indicadores, 2c escenarios de prueba (S1–S6, M1–M8, tormenta, medición), 2d reproducible (sección 12), 2e no esperados (sección 10), 3c tema investigado (*bufferbloat*, la trama IPv6), 3d frameworks (Mininet, Open vSwitch, iperf3, Streamlit, Plotly), 3e conclusiones.

## Presentación: guion

Unos 12 min (ajustar si D2L o el profesor dicen otra duración). Cada uno presenta su parte, pero **los dos deben poder explicar cualquier diapositiva**.

| # | Diapositiva | Presenta | Tiempo |
|---|---|---|---|
| 1 | Título | Emilio | 0:15 |
| 2 | El problema y la hipótesis | Emilio | 1:00 |
| 3 | Topología común (falta el diagrama) | Emilio | 1:00 |
| 4 | Escenario STP | Emilio | 1:15 |
| 5 | Tormenta de broadcast (pegar la tabla) | Emilio | 1:00 |
| 6 | MPLS: dos LSP | Andrés | 1:30 |
| 7 | Metodología | Andrés | 1:00 |
| 8 | Resultados | Andrés | 1:30 |
| 9 | Demo: dashboard | Emilio | 1:30 |
| 10 | Resultados no esperados | Andrés | 1:00 |
| 11 | Conclusiones | Andrés | 1:00 |
| 12 | Preguntas | Los dos | — |

**Demo:** el dashboard en vivo (corre en Windows, sin la VM): `streamlit run dashboard/app.py`. Abre en la pestaña «Topología»: se recorren sus tres modos (STP, tormenta, MPLS) y después las pestañas con las mediciones. **Plan B:** las capturas de `dashboard/capturas/`, que ya están en las diapositivas 8–10. La tormenta en vivo no entra: tarda unos 2 min y no hay tiempo de prepararla.

## Si falta tiempo, se recorta en este orden

1. El ensayo (se hace mañana antes de presentar).
2. El diseño de las diapositivas: contenido claro antes que bonito.
3. Las figuras secundarias del informe (las de `stp_show` y las de la etapa 1 que no sean la 3, la 4 y la 5).

**Nunca se recortan:** subir la entrega, las conclusiones limitadas al montaje y las revisiones cruzadas. Sin estas últimas no se puede defender el proyecto, y la nota es nula si alguno no puede explicar una parte.

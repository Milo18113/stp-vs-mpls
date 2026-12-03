# Plan del proyecto STP vs MPLS

Lista única de tareas del proyecto: quién hace cada una, quién la revisa y cuándo está lista. Sale de la [propuesta v2](indicaciones/Propuesta%20de%20Proyecto%20de%20Redes%20STP%20vs%20MPLS.md) (ya ajustada al feedback del profesor), de las instrucciones del proyecto y del estado real del repositorio.

**Última actualización:** 2026-12-02 23:15 · Emilio (con agente), PDF del informe y de la presentación en docs/entrega/ y enlazados en el README

## Fechas

| Hito | Fecha |
|---|---|
| Tercer parcial | Mar 1 dic |
| Congelar el código | Mié 2 dic, 18:00 |
| **Entrega** (código, resultados e informe) | **Jue 3 dic** (hora exacta en D2L: por confirmar) — cambio confirmado por Emilio el 2 dic |
| **Presentación final** | **Jue 3 dic** (hora y duración por confirmar) — cambio confirmado por Emilio el 2 dic |
| **Meta interna: todo listo** (informe subido, diapositivas, revisiones cruzadas y un ensayo) | **Mié 2 dic, medianoche** (00:00 del jue 3) — decidido por Emilio el 2 dic |

Horario de esta noche y de mañana, estructura del informe y guion de la presentación: [docs/plan_informe_presentacion.md](docs/plan_informe_presentacion.md). Las fechas de cada tarea de las fases 5 y 6 se rigen por ese horario.

**Enfoque:** hasta la entrega, que todo quede bien hecho y rápido, para terminar con una revisión completa del código. Después de entregar, estudiamos los detalles y preparamos la defensa.

## Reglas para personas y agentes

1. **Prioridad:** experimentos > informe > dashboard. Si falta tiempo, se recorta el dashboard antes que las mediciones (lo pidió el profesor).
2. **Cada tarea tiene un responsable y un revisor.** El revisor debe entender el código línea por línea. Las instrucciones del profesor dicen que si no podemos explicar cualquier parte del proyecto, la nota es nula.
3. **Marcar `[x]` solo con evidencia:** un archivo, una salida o un commit. Formato al cerrar:
   `- [x] **T1.3** … — ✅ 2026-12-02 · Emilio · evidencia: resultados/tormenta/tabla.txt`
4. **Bloqueos:** agregar al final de la línea `⚠️ BLOQUEADO: <motivo>` y anotarlo en la bitácora.
5. **Cada cambio de estado lleva una línea en la [bitácora](#bitácora).**
6. **Responsables, fechas y alcance** los deciden Emilio y Andrés. Un agente no los cambia: anota su propuesta en [Pendientes de decisión](#pendientes-de-decisión).
7. Al terminar una fase, actualizar la tabla de estado del [README](README.md).

## Estado por fase

| Fase | Responsable | Revisa | Estado |
|---|---|---|---|
| [0. Etapa 1: validar Mininet y MPLS](#fase-0--etapa-1-validar-mininet-y-mpls) | Ambos | — | ✅ Completa |
| [1. STP](#fase-1--escenario-stp) | Emilio | Andrés | 🟡 Código, verificación (6 de 6) y tormenta listos; falta revisión |
| [2. MPLS](#fase-2--escenario-mpls) | Andrés | Emilio | 🟡 Código y verificación listos (8 de 8); falta revisión |
| [3. Medición](#fase-3--medición) | Andrés | Emilio | 🟡 Corrida final lista (STP 9,48 Mbps, MPLS 18,96 Mbps); falta revisión |
| [4. Dashboard](#fase-4--dashboard) | Emilio | Andrés | 🟡 Funciona con los datos reales, con capturas (T4.6) y con la pestaña Topología (T4.7, revisada y aceptada por Andrés); falta la revisión completa (T4.5) |
| [5. Revisión final, informe y entrega](#fase-5--revisión-final-informe-y-entrega-mié-2-dic) | Ambos | — | 🟡 Clon limpio pasa en las dos VM (T5.6); las 12 secciones del informe escritas en el Google Doc; faltan las relecturas (T5.3, T5.4), recorrer los requisitos juntos, el PDF y la entrega |
| [6. Defensa](#fase-6--preparar-la-defensa-después-de-la-entrega) | Ambos | — | ⬜ Después de la entrega |

**Ruta crítica:** corridas de verificación (T1.2, T2.2) → corrida final (T3.4) → dashboard con datos reales (T4.4) y sección de resultados del informe (T5.4) → revisión final (T5.6) → entrega (T5.9).

## Requisitos del profesor

Para la revisión final (T5.6): cada requisito apunta a la tarea que lo cumple.

| Requisito | Origen | Tareas |
|---|---|---|
| Propuesta aprobada antes de presentar | Instrucciones | ✅ Propuesta v2 aprobada |
| Comprobar un camino, inserción y eliminación de etiquetas, los dos LSP y los parámetros MPLS del kernel | Feedback | ✅ Fase 0 |
| Priorizar los experimentos sobre la interfaz | Feedback | Regla 1; el dashboard solo lee JSON |
| Tormenta de broadcast solo dentro de la emulación | Propuesta v2 | T1.3 |
| Mismo tráfico y mismas condiciones en los dos escenarios | Propuesta v2 | T3.4 |
| Al menos 5 repeticiones por escenario, con promedio y variación | Feedback | T3.4, T3.5 |
| Capturas que muestren el camino y las etiquetas de cada flujo | Feedback | T1.2, T2.2 |
| Conclusiones limitadas al montaje evaluado | Feedback | T5.4 |
| Los dos pueden explicar cualquier parte del proyecto | Instrucciones | Revisiones cruzadas (T1.4, T2.3, T3.6, T4.5) y fase 6 |
| El código hecho con IA se revisa y se entiende antes de integrarlo | Propuesta v2 | Revisiones cruzadas y T5.6 |

---

## Fase 0 — Etapa 1: validar Mininet y MPLS

- [x] **T0.1** VM con Ubuntu 24.04, Mininet y Open vSwitch en los dos equipos — ✅ 21 nov · ambos · evidencia: tabla de corridas del README
- [x] **T0.2** `validar_mpls.py` 17 de 17 en el equipo de Emilio — ✅ 21 nov · Emilio · evidencia: `etapa1/resultados/`, `etapa1/capturas/`
- [x] **T0.3** `validar_mpls.py` 17 de 17 en el equipo de Andrés — ✅ 18 oct y 21 nov · Andrés · evidencia: `etapa1/corrida_andres/`
- [x] **T0.4** Figuras de Wireshark para el informe — ✅ Andrés · evidencia: `etapa1/corrida_andres/figuras/`
- [x] **T0.5** Contrato común: `topologia.py`, `domain/modelos.py` (esquema JSON) y `escenarios/base.py` — ✅ 30 nov · juntos · evidencia: commit 85dbce3

## Fase 1 — Escenario STP

Responsable: **Emilio** · Revisa: **Andrés**

- [x] **T1.1** `escenarios/stp.py`, `ovs_stp.py` y `verificar_stp.py` (pruebas S1–S6) — ✅ 30 nov · Emilio · evidencia: commit 85dbce3
- [x] **T1.2** Correr `sudo python3 -m experimentos.verificar_stp` en la VM y guardar la evidencia para el informe — ✅ 2026-12-01 · Emilio · evidencia: `resultados/stp/verificacion/` (commit a9c240f) y `capturas_pantalla/stp_show_s1…s4.png`
  - Listo cuando: S1–S6 pasan, `resultados/stp/verificacion/` está en el repo y hay una captura de pantalla de `ovs-appctl stp/show` con la raíz s1 y el puerto bloqueado s4-eth2.
  - Resultado: 6 de 6. Convergió en 31,3 s; raíz s1 (prioridad 4096); único puerto bloqueado s4-eth2 (alternate); ping a .11 y .12 sin pérdida; 40 paquetes ICMP por s2 y 0 por s3.
- [x] **T1.3** Demo de la tormenta de broadcast: `experimentos/tormenta_broadcast.py` (usa `stp_activo=False` de `stp.py`) — ✅ 2026-12-02 · Andrés (con agente) · evidencia: `resultados/tormenta/` (corrida en la VM de Andrés, 16:51) y commits 2ceb06b y 8666f06
  - Listo cuando: sin STP, un `arping` hace crecer los contadores durante 5 s; con STP, el mismo `arping` los deja estables; el script termina solo (`timeout` y `net.stop()`) y guarda una tabla de contadores antes y después.
  - Avance (Andrés, con agente, 2 dic): script en master (commit 2ceb06b, PR #4), probado solo en la nube con OVS en espacio de usuario (sin STP 351 423 paquetes en 5 s; con STP 17). En la VM, sin STP la tormenta empezó antes del `arping` (249 820 paquetes en los 2 s previos). El ajuste que captura qué trama da vueltas (commit 8666f06) se fusionó con el PR #6, junto con la corrida en la VM.
  - Resultado: sin STP, 1 050 153 paquetes en los 5 s posteriores al arping (~210 000 por segundo); con STP, 23 (las BPDU y el ARP). Con STP: raíz s1, s4-eth2 bloqueado, convergencia en 30,7 s.
  - Resultado no esperado, para el informe (rúbrica 2e): sin STP, la tormenta empezó **antes** del arping (335 605 paquetes en los 2 s previos). La trama que da vueltas es un *Neighbor Advertisement* de IPv6 a todos los nodos (`ff02::1`), que el sistema envía solo al levantar una interfaz. Sin STP, cualquier broadcast o multicast basta para tumbar la red, aunque nadie lo envíe a propósito.
  - Segunda corrida (Emilio, VM de Emilio, 2 dic 17:36, `resultados/tormenta_vm_emilio/tabla.txt`): sin STP, 975 182 paquetes en los 5 s posteriores al arping (195 036 por segundo); con STP, 23. Convergencia con STP en 30,4 s, raíz s1, bloqueado s4-eth2. Las dos condiciones pasan. `tormenta_empezo_antes_del_arping` = `true` (269 021 paquetes en los 2 s previos): las tramas capturadas en s2-eth2 son *Neighbor Advertisement* de IPv6 a `ff02::1`, igual que en la VM de Andrés. Después de correr: `sudo mn -c` sin errores, ninguna interfaz `s[1-4]-eth` colgada, `disable_ipv6` = 0 y `find resultados -user root` sin resultados.
- [ ] **T1.4** Andrés revisa `stp.py`, `ovs_stp.py`, `verificar_stp.py` y la tormenta, y anota sus dudas aquí abajo o en la bitácora — **para mié 2, mediodía**
  - Incluye comprobar que `tormenta_broadcast.py` tenga docstring de módulo y de cada función (ya los tiene; se completaron los de `Caso.total`, `paquetes_antes`, `paquetes_despues`, `a_dict` y `main`).

## Fase 2 — Escenario MPLS

Responsable: **Andrés** · Revisa: **Emilio**

- [x] **T2.1** `escenarios/mpls.py` y `verificar_mpls.py` (pruebas M1–M8), pasados de la etapa 1 — ✅ 30 nov · Andrés · evidencia: commit 350bfca
- [x] **T2.2** Correr `sudo python3 -m experimentos.verificar_mpls` en la VM y guardar la evidencia — ✅ 2026-11-30 · Andrés · evidencia: `resultados/mpls/verificacion/` (8 de 8, con los `.pcap` de R2, R3 y R4); capturas de pantalla de las etiquetas de cada LSP: `etapa1/corrida_andres/figuras/fig6*` y `fig7*`
  - Listo cuando: M1–M8 pasan, los dos flujos TCP juntos superan 15 Mbps y `resultados/mpls/verificacion/` (con los `.pcap` por flujo) está en el repo. Capturas de pantalla de Wireshark con las etiquetas de cada LSP.
  - Resultado: 8 de 8. LSP-A entra a R2 con 100 y sale con 101; LSP-B entra a R3 con 200 y sale con 201; nada cruzado; R4 entrega 20 ICMP sin etiqueta. M8: A = 9,34 y B = 9,35 Mbps (suma 18,7); 6,90 MB por R2 y 6,89 MB por R3.
- [ ] **T2.3** Emilio revisa `mpls.py` y `verificar_mpls.py` — **para mié 2, mediodía**

## Fase 3 — Medición

Responsable: **Andrés** · Revisa: **Emilio**

- [x] **T3.1** `medicion.py`, `correr.py`, `domain/estadistica.py`, `domain/parseo.py` y `resultados.py` — ✅ 30 nov · Andrés · evidencia: commit 350bfca
- [x] **T3.2** Pruebas del dominio sin la VM (`python -m unittest discover -s tests -v`) — ✅ 2026-12-01 · Emilio · evidencia: 19 de 19 pasan en Windows
- [x] **T3.3** Corrida de prueba: `sudo python3 -m experimentos.correr --repeticiones 1 --duracion 10` — ✅ 2026-11-30 · Andrés · evidencia: salida del 30 nov 16:53 (STP 9,46 Mbps, MPLS 18,92 Mbps); sus JSON quedaron en `resultados/*/anteriores/` de la VM de Andrés, fuera del repo
  - Listo cuando: termina sin errores y escribe un JSON por escenario con los dos flujos y el RTT.
- [x] **T3.4** Corrida final: `sudo python3 -m experimentos.correr` (5 repeticiones de 30 s por escenario, intercaladas, unos 10 min) — ✅ 2026-11-30 · Andrés · evidencia: `resultados/stp/rep_01…05.json`, `resultados/mpls/rep_01…05.json`, `resultados/resumen.json` y `resultados/bitacora_correr.txt`
  - Listo cuando: `resultados/stp/rep_01…05.json`, `resultados/mpls/rep_01…05.json`, `resultados/resumen.json` y `bitacora_correr.txt` están en el repo.
- [x] **T3.5** Comprobar que los resultados tengan sentido antes de usarlos — Andrés, con Emilio — ✅ 2026-11-30 · Andrés · evidencia: `resultados/resumen.json` recalculado a partir de los 10 JSON (coinciden)
  - Listo cuando: la suma en STP se acerca a 10 Mbps, en MPLS a 20 Mbps y el CV es bajo. Si no, se investiga y se anota la causa antes de seguir; no se ajustan los números.
  - Resultado: suma STP 9,48 ± 0,03 Mbps y MPLS 18,96 ± 0,06 Mbps (2,00 veces), CV 0,3 % en los dos. Los dos usan el 94,8 % de sus caminos, cerca del máximo de TCP con tramas de 1500 bytes (~95,5 %).
  - Resultados no esperados, para el informe (rúbrica 2e):
    - En STP, la repetición 2 repartió 9,09 / 0,42 Mbps entre A y B, mientras las otras cuatro repartieron ~4,75 / 4,75. Los dos flujos compiten por un solo enlace y TCP Cubic no garantiza un reparto parejo sin pérdidas; la suma no cambia.
    - El RTT bajo carga es mayor en MPLS (779 ms, máximo 1,21–1,23 s, 4–7 % de pings perdidos) que en STP (182 ms, sin pérdidas). Es *bufferbloat*: en MPLS cada flujo llena la cola de 1000 paquetes de su enlace (1000 × 1518 B a 10 Mbps = 1,214 s), con ~320 retransmisiones por flujo; en STP la cola no se llenó (0 retransmisiones). No es una propiedad de STP ni de MPLS al reenviar.
- [ ] **T3.6** Emilio revisa `medicion.py`, `correr.py` y `domain/` — **para mié 2, mediodía**

## Fase 4 — Dashboard

Responsable: **Emilio** · Revisa: **Andrés** · Corre en Windows, sin Mininet.

- [x] **T4.1** `dashboard/app.py` en Streamlit y Plotly que lee los resultados con `infrastructure/resultados.py`, y `requirements.txt` del dashboard — ✅ 2026-12-02 · Andrés (con agente) · evidencia: commit d6627d8 (PR #5)
- [ ] **T4.2** `dashboard/datos_falsos.py` que genera JSON con el mismo esquema, para avanzar sin esperar la corrida final — **para mar 1, noche** · no se hizo: los datos reales (T3.4) llegaron antes que el dashboard; ver [Pendientes de decisión](#pendientes-de-decisión)
- [x] **T4.3** Vistas — ✅ 2026-12-02 · Andrés (con agente) · evidencia: commit d6627d8; pestañas Comparación, Estabilidad, Latencia, Contexto y Datos de `dashboard/app.py`, más las cifras de cada escenario arriba
  - Comparación: barras por flujo y escenario, media ± desviación, líneas de referencia en 10 y 20 Mbps.
  - Estabilidad: puntos por repetición.
  - Latencia: boxplot del RTT de `ping` por escenario.
  - Contexto: el camino activo de STP frente a los dos LSP.
- [x] **T4.4** Funciona con los JSON reales de T3.4 sin cambiar el código — ✅ 2026-12-02 · Andrés y Emilio (cada uno con agente) · evidencia: con los 10 JSON del PR #3 muestra 9,48 y 18,96 Mbps (2,00 veces), igual que `resultados/resumen.json`; probado con `streamlit.testing` y en el navegador (Andrés) y con `AppTest` en Windows: 0 excepciones y las 5 pestañas renderizan (Emilio)
- [ ] **T4.5** Andrés revisa el dashboard — **para mié 2, 16:00**
- [x] **T4.6** Capturas de pantalla del dashboard para el informe — Emilio — ✅ 2026-12-02 · Emilio (con agente) · evidencia: `dashboard/capturas/1_comparacion.png` … `5_datos.png` (una por pestaña, Chrome headless a 2x con los 10 JSON reales)
- [x] **T4.7** Pestaña «Topología», la primera que se abre: la topología animada en tres modos (STP, tormenta sin STP y MPLS), con las cifras medidas de cada uno — Emilio (con agente) · revisa Andrés — ✅ 2026-12-02 · evidencia: `dashboard/topologia.py`, `dashboard/app.py` (`mostrar_topologia`), `resultados.leer_tormenta()`, `tests/test_topologia.py` (24 de 24 pruebas), `AppTest` con las 6 pestañas y los 3 modos sin excepciones, y `dashboard/capturas/0a_topologia_stp.png`, `0b_topologia_tormenta.png` y `0c_topologia_mpls.png`
  - Trabajo nuevo que no estaba en el plan, pedido por Emilio. Es un cambio **después del congelamiento de las 18:00**, pero solo del dashboard: no toca los escenarios, la medición ni los resultados. Andrés lo aceptó (ver [Pendientes de decisión](#pendientes-de-decisión)).
  - Revisión (Andrés, con agente, 2 dic 21:30, sobre 5e6e80c): 24 de 24 pruebas; `AppTest` abre las 6 pestañas y los 3 modos sin excepciones; las cifras coinciden con `resultados/` (9,48 + 9,48 = 18,96 Mbps, 2,00 veces STP; 1 050 153 paquetes sin STP frente a 23 con STP). Aviso: Streamlit marca `st.components.v1.html` como obsoleto; hoy funciona, pero conviene no actualizar Streamlit en el equipo de la demo.

## Fase 5 — Revisión final, informe y entrega (mié 2 dic)

- [x] **T5.1** Decidir el formato y el lugar del informe (ver [Pendientes de decisión](#pendientes-de-decisión)) — juntos — ✅ 2026-12-02 · Emilio · evidencia: [informe en Google Docs](https://docs.google.com/document/d/1vnADmsv4tjfLqIAyCxn53eSdZDyTtfw8SshmbAjUxYM/edit) y [presentación en Google Slides](https://docs.google.com/presentation/d/1KwDCIbIFKf27bWi4qe9gERuaSNnNWdyLYd4btHPsSzk/edit), en el Drive de Emilio, editables con Claude por el conector de Google Drive
- [ ] **T5.2** Informe, parte de Emilio — **para mié 2, tarde**
  - Introducción y problema: por qué STP deja un camino ocioso.
  - Escenario STP: topología, una sola subred, raíz forzada en s1, puerto bloqueado, tiempo de convergencia.
  - Tormenta de broadcast: tabla de contadores de T1.3.
  - Visualización: el dashboard y qué muestra cada vista.
  - Avance (Emilio, con agente, 2 dic): borrador completo en `docs/informe/parte_emilio.md` (no está en el repo: lo ignora `.gitignore`), con las cifras verificadas contra `resultados/`. Falta la tabla de la tormenta (**[PENDIENTE T1.3]**, depende de la VM), la relectura de Emilio y pasarlo al formato final (T5.1). Emilio debe leerlo y entenderlo antes de darlo por suyo.
  - Comentarios de Andrés (con agente) en el Google Doc, 2 dic 21:48, sin cambiar el texto de Emilio: sección 4, el broadcast no «se multiplica en s1 y s4» (dan vueltas dos copias, una en cada sentido del ciclo); sección 8, con T4.7 son seis pestañas y faltan la fila de «Topología» y sus capturas (`0a`–`0c`).
  - Avance (Emilio, con agente, 2 dic ~21:30): secciones 1, 3, 4, 8 y 12 pulidas con el estilo de Emilio en [docs/informe/parte_emilio_para_pegar.md](docs/informe/parte_emilio_para_pegar.md), para pegar en el Doc con «Pegar desde Markdown» (el conector de Drive no edita un Doc existente). Correcciones: §4 explica la tormenta como dos copias que recorren el ciclo en sentidos opuestos (no «se multiplica en s1 y s4», observación de la hoja 2); §8 ya no repite las cifras ni el *bufferbloat* de las secciones 9 y 10; §12 sin barras invertidas en los comandos. La tabla de la tormenta ya está en el Doc, así que el [PENDIENTE T1.3] de arriba ya no aplica. Atiende los dos comentarios de Andrés en el Doc: §4 ya corregida y §8 con seis pestañas, la fila de «Topología» y sus capturas (`0a`–`0c`). Falta pegarlas en el Doc e insertar las figuras.
- [ ] **T5.3** Informe, parte de Andrés — **para mié 2, tarde**
  - Etapa 1: decisiones y figuras (T0.4).
  - Escenario MPLS: LSP, etiquetas, sysctl, MTU 1600 y respuestas por IP a través de R2.
  - Diferencias con la propuesta v2: etiquetas 100→101 y 200→201 en lugar de los valores de ejemplo de la propuesta.
  - Metodología de medición: dos flujos `iperf3` simultáneos, `ping` bajo carga, repeticiones intercaladas y red armada desde cero en cada repetición.
  - Avance (Emilio, con agente, 2 dic 20:50): la hace Emilio en lugar de Andrés (decisión de Emilio, porque Andrés hizo tareas de Emilio: T1.3, T4.1, T4.3 y T4.4). Borrador completo en [docs/informe/mpls_y_metodologia.md](docs/informe/mpls_y_metodologia.md), con las cifras de `etapa1/`, `resultados/mpls/verificacion/` y el código. Falta que Emilio lo relea, que Andrés lo revise y pasarlo al formato final (T5.1).
  - Avance (Andrés, con agente, 2 dic 21:40): secciones 2 (etapa 1), 5 (escenario MPLS), 6 (diferencias con la propuesta) y 7 (metodología) redactadas en el [Google Doc](https://docs.google.com/document/d/1vnADmsv4tjfLqIAyCxn53eSdZDyTtfw8SshmbAjUxYM/edit) a partir del borrador, con subtítulos 2.1, 5.1–5.5 y 7.1–7.5 y las figuras 2, 3, 4, 5, 7a y 7b de `etapa1/corrida_andres/figuras/`. Cifras comprobadas contra `etapa1/`, `resultados/mpls/verificacion/bitacora.txt` y el código. Falta para cerrarla: que Andrés la relea antes del PDF (T5.8).
- [ ] **T5.4** Resultados y conclusiones — Andrés redacta, Emilio revisa — **para mié 2, tarde**
  - Tabla de media, desviación y CV por escenario, gráficos del dashboard y comparación con la hipótesis (10 frente a 20 Mbps).
  - Conclusiones limitadas a este montaje: rendimiento sí, calidad de servicio en general no.
  - Trabajo futuro: tiempo de recuperación ante fallas (STP, RSTP y LSP de respaldo), PVST/MSTP y herramienta extendida.
  - Avance (Emilio, con agente, 2 dic 20:50): la redacta Emilio en lugar de Andrés (misma decisión que T5.3), así que la revisa Andrés. Borrador completo en [docs/informe/resultados_y_conclusiones.md](docs/informe/resultados_y_conclusiones.md): tabla por escenario y por repetición (recalculada desde los 10 JSON; coincide con `resultados/resumen.json`), comparación con la hipótesis, cuatro resultados no esperados (reparto desigual en STP, *bufferbloat* en MPLS, tormenta antes del arping y corrida de prueba más baja en la VM de Emilio), conclusiones limitadas al montaje, recomendaciones y trabajo futuro. Falta que Emilio lo relea, que Andrés lo revise y pasarlo al formato final (T5.1).
  - Avance (Andrés, con agente, 2 dic 21:45): secciones 9 (resultados), 10 (resultados no esperados) y 11 (conclusiones y trabajo futuro) redactadas en el Google Doc a partir del borrador, junto a la tabla que ya tenía el Doc: tabla por repetición, comparación con la hipótesis, variación, los cuatro resultados no esperados, cinco conclusiones limitadas al montaje y trabajo futuro, con las capturas de las pestañas Comparación, Estabilidad y Latencia. Se usan 9,48 y 18,96 Mbps, como la tabla del Doc, el dashboard y `resultados/resumen.json` (el borrador redondeaba a 9,49 y 18,97). Falta para cerrarla: la revisión de Emilio de las secciones 9–11 y la relectura de Andrés.
- [ ] **T5.5** Actualizar el README: estado final, cómo correr todo de principio a fin y cómo abrir el dashboard — Emilio — **para mié 2, 17:00**
  - Avance (Emilio, con agente, 2 dic): tabla de estado actualizada, sección «Cómo abrir el dashboard» y estructura con `resultados/` y `dashboard/`. Falta: volver a actualizar la tabla de estado cuando se corra la tormenta en la VM (T1.3) y terminen las revisiones.
- [ ] **T5.6** Revisión final de código, juntos — **mié 2, antes de las 18:00**
  - Desde un `git clone` limpio en la VM: pruebas del dominio, `verificar_stp`, `verificar_mpls` y `correr --repeticiones 1 --duracion 10`.
    - ✅ 2026-12-02 17:19 · Andrés · evidencia: salida completa en la VM de Andrés (Ubuntu 24.04.5, kernel 7.0.0-38), sobre un clon de `master` en 843f71d. El código no cambió después: fa57320 solo agrega docstrings. Resultados: 20 de 20 pruebas; `verificar_stp` 6 de 6 (convergencia en 30,7 s, raíz s1, bloqueado s4-eth2, 20 ICMP por s2 y 0 por s3); `verificar_mpls` 8 de 8 (M8: 9,31 + 9,31 Mbps); `tormenta_broadcast` con los dos criterios en PASA (sin STP 1 049 622 paquetes en 5 s, con STP 23; de nuevo empezó antes del arping por un *Neighbor Advertisement* de IPv6); `correr` de prueba con STP 9,47 Mbps y MPLS 18,92 Mbps (2,00 veces). También corrió la tormenta, que no estaba en la lista.
    - Segunda corrida: 2026-12-02 19:56 · Emilio (con agente) · evidencia: `resultados/revision_final/salida_vm_emilio.txt`. VM de Emilio (VirtualBox, kernel 7.0.0-44), clon de `master` en c1d9617 (mismo código que fa57320). Resultados: 20 de 20 pruebas; `verificar_stp` 6 de 6 (convergencia en 31,9 s, raíz s1, bloqueado s4-eth2, 20 ICMP por s2 y 0 por s3); `verificar_mpls` 8 de 8 (M8: 8,76 + 8,95 = 17,71 Mbps); `correr` de prueba sin errores, pero con STP 8,44 Mbps y MPLS 14,43 Mbps (1,71 veces), más bajo que en la VM de Andrés (9,47 y 18,92). No se repitió y no se ajustó nada. Para T5.4: con una sola repetición de 10 s no se puede separar el ruido de la diferencia de máquina (VirtualBox frente a VMware); la medición final (T3.4) es la de la VM de Andrés. `find . -user root` vacío y `git status` solo con cambios en `resultados/`.
  - Recorrer la tabla de [requisitos del profesor](#requisitos-del-profesor).
    - Avance (Emilio, con agente, 2 dic 20:20): se comprobó que existe la evidencia de 7 de las 10 filas (propuesta y retroalimentación en `indicaciones/`; fase 0 en `etapa1/`; el dashboard solo lee `resultados/<escenario>/rep_*.json`; `resultados/tormenta/`; los 10 JSON de T3.4 con media, desviación y CV en `resultados/resumen.json`; capturas en `resultados/*/verificacion/` y `etapa1/corrida_andres/figuras/fig6*` y `fig7*`). Las otras 3 dependen de tareas abiertas: T5.4 (conclusiones limitadas al montaje) y las revisiones cruzadas (T1.4, T2.3, T3.6, T4.5). Falta recorrerla juntos.
  - Sin código muerto, rutas fijas ni archivos de root.
    - Avance: pasada de Emilio en Windows (`ruff` limpio, sin rutas fijas) y en su VM (`find resultados -user root` vacío), según la bitácora del 2 dic.
    - `stp.py` ya no cita `.claude/plan.md, sección 3.1`, que no está en el repo: el docstring dice «Decisiones de diseño:» y las decisiones siguen listadas ahí mismo. Es un cambio solo de texto, hecho después del congelamiento a pedido de Emilio; Andrés debe confirmarlo.
  - Falta para cerrarla: recorrer la tabla de requisitos juntos. Siguen abiertos T5.4 (conclusiones limitadas al montaje) y las revisiones cruzadas (T1.4, T2.3, T3.6, T4.5).
- [ ] **T5.7** Congelar el código: desde aquí solo informe — **mié 2, 18:00**
- [ ] **T5.8** Releer el informe completo y exportarlo a PDF — juntos — **mié 2, noche**
  - Avance (Emilio, con agente, 2 dic 23:15): PDF exportados en [docs/entrega/informe_stp_vs_mpls.pdf](docs/entrega/informe_stp_vs_mpls.pdf) (22 páginas) y [docs/entrega/presentacion_stp_vs_mpls.pdf](docs/entrega/presentacion_stp_vs_mpls.pdf) (13 diapositivas), enlazados desde el README. Revisado el texto del PDF: tiene la corrección de la tormenta (§6.4, «sentidos opuestos») y no quedan marcas de Markdown. Falta confirmar la relectura conjunta.
- [ ] **T5.9** Subir la entrega a D2L con el enlace al repositorio — Emilio — **mié 2, noche**

## Fase 6 — Preparar la defensa (después de la entrega)

Semana del 7 dic. Objetivo: cualquiera de los dos explica cualquier parte.

- [ ] **T6.1** Confirmar con el profesor el día, la duración y si pide diapositivas o demo en vivo — Emilio — **jue 3 dic**
- [ ] **T6.2** Explicación cruzada: Emilio explica MPLS y la medición; Andrés explica STP, la tormenta y el dashboard — juntos
- [ ] **T6.3** Responder sin apuntes las preguntas de defensa — juntos
  - ¿Por qué STP bloquea un puerto y cómo decide cuál? ¿Quién es la raíz y por qué la forzamos?
  - ¿Por qué STP tarda unos 30 s en converger?
  - ¿Por qué un solo broadcast tumba la red sin STP?
  - ¿Por qué los dos flujos se reparten 10 Mbps en STP y no en MPLS?
  - ¿Qué hacen push, swap y pop, y qué pasa con el TTL y el tamaño del paquete?
  - ¿Para qué sirven `platform_labels` e `input=1`, y qué pasa con `input=0`?
  - ¿Por qué las respuestas de H2 vuelven por R2 y por qué hace falta `rp_filter=0`?
  - ¿Qué pasaría si se cae el enlace activo en STP y en MPLS?
  - ¿Por qué 5 repeticiones intercaladas y qué dice el CV?
  - ¿Qué no se puede concluir con estos resultados?
- [ ] **T6.4** Diapositivas, solo si el profesor las pide (T6.1): estructura y diseño Emilio; contenido de MPLS y resultados Andrés
- [ ] **T6.5** Demo en vivo lista en la VM, con un plan B (capturas o una grabación) si la VM falla — juntos
- [ ] **T6.6** Ensayo cronometrado, cada uno presentando la parte del otro — juntos

---

## Pendientes de decisión

- ~~**Formato del informe**~~ Decidido por Emilio (2 dic): Google Docs para el informe y Google Slides para las diapositivas (T5.1).
- **Hora exacta de entrega** en D2L el jue 3 dic, y hora y duración de la presentación el mismo día.
- ~~**Pestaña Topología (T4.7) después del congelamiento.**~~ Decidido por Andrés (2 dic 21:47): entra en la entrega. La revisó y fusionó el PR #9.
- **T4.2 (`datos_falsos.py`):** propuesta (Andrés y Emilio, cada uno con agente, 2 dic): darla por no necesaria y sacarla del alcance, porque el dashboard se hizo directamente con los datos reales. Lo deciden Emilio y Andrés.
- **Revisión cruzada según quién escribió cada parte.** Propuesta (Emilio, con agente, 2 dic 20:50): como Andrés escribió la tormenta (T1.3) y el dashboard (T4.1, T4.3) y Emilio escribió T5.3 y T5.4, el revisor de esas partes debería ser el otro integrante. Lo deciden Emilio y Andrés.

  | Revisa | Qué | Lo escribió | Cambio frente al plan |
  |---|---|---|---|
  | Andrés | `stp.py`, `ovs_stp.py`, `verificar_stp.py` (T1.4) | Emilio | Sin cambio, pero sin la tormenta |
  | Andrés | Informe: `parte_emilio.md` (T5.2), `mpls_y_metodologia.md` (T5.3) y `resultados_y_conclusiones.md` (T5.4) | Emilio | Nuevo: T5.3 y T5.4 las escribió Emilio |
  | Emilio | `mpls.py`, `verificar_mpls.py` (T2.3) | Andrés | Sin cambio |
  | Emilio | `medicion.py`, `correr.py`, `domain/` (T3.6) | Andrés | Sin cambio |
  | Emilio | `tormenta_broadcast.py` | Andrés | Sale de T1.4 |
  | Emilio | `dashboard/app.py` (T4.5) | Andrés | T4.5 pasa de Andrés a Emilio |

  Si se acepta, T6.2 (explicación cruzada) también conviene ajustarla: hoy pone a Andrés a explicar la tormenta y el dashboard, que escribió él.
- **Presentación:** día confirmado (jue 3 dic); falta saber si se piden diapositivas. El plan de [docs/plan_informe_presentacion.md](docs/plan_informe_presentacion.md) las incluye. Las instrucciones solo dicen que en la presentación final hay que poder explicar cualquier parte; no mencionan diapositivas.
  - Propuesta (Andrés, con agente, 2 dic): la rúbrica, criterio 1a, evalúa «el uso de alguna herramienta TIC como PowerPoint» en la presentación, así que conviene preparar diapositivas aunque el profesor no las pida explícitamente.

## Bitácora

| Fecha | Quién | Cambio |
|---|---|---|
| 2026-12-01 | Emilio (con agente) | Se crea el plan a partir de la propuesta v2, los README y el plan del 29 nov. Estado inicial: fase 0 completa; fases 1–3 con código listo; T3.2 verificado (19 de 19 pruebas del dominio pasan). |
| 2026-12-01 | Emilio (con agente) | T1.2 completa: `verificar_stp` 6 de 6 en la VM, evidencia en `resultados/stp/verificacion/` y capturas de `ovs-appctl stp/show` de s1 a s4. |
| 2026-12-02 | Andrés (con agente) | T2.2, T3.3, T3.4 y T3.5 completas con las corridas del 30 nov en la VM de Andrés (Ubuntu 24.04.5, kernel 7.0.0-38, VMware): `verificar_mpls` 8 de 8 y medición final con STP 9,48 Mbps y MPLS 18,96 Mbps. Para T2.2 se usan como capturas de pantalla las figuras de la etapa 1 (`fig6*`, `fig7*`), que muestran los mismos LSP con las mismas etiquetas; los `.pcap` de la verificación están en el repo por si hacen falta capturas nuevas. La verificación de STP que también corrió Andrés el 30 nov (6 de 6) no se sube: queda la de Emilio (T1.2). |
| 2026-12-02 | Andrés (con agente) | Se corrige el enlace a la propuesta en PLAN.md y CLAUDE.md (se movió a `indicaciones/`). Para la revisión de T1.4: `stp.py` cita `.claude/plan.md, sección 3.1`, que no está en el repo. |
| 2026-12-02 | Emilio (con agente) | Se registra lo que avanzó Andrés (con agente) en tareas de Emilio: T4.1 y T4.3 completas (dashboard, PR #5); T1.3 con el script en master (PR #4) pero sin resultados de la VM en el repo, y con un ajuste sin fusionar en la rama `tormenta-broadcast` (8666f06). T4.4 verificada en Windows con `AppTest` de Streamlit (0 excepciones con los JSON reales). Pruebas del dominio: 20 de 20 (ahora incluyen `paquetes_enviados`). T4.2 no se hizo: propuesta en Pendientes de decisión. |
| 2026-12-02 | Emilio (con agente) | T4.6 completa (`dashboard/capturas/`). T5.5 con avance (README). El ajuste de la tormenta (8666f06) se aplicó en el árbol de trabajo de Emilio, sin commit. Se escribe `docs/handoff_vm.md` (no está en el repo: lo ignora `.gitignore`) con lo que solo se puede hacer en la VM: correr T1.3 y la revisión final desde un clon limpio (T5.6). Pasada de T5.6 en Windows: `ruff` limpio, sin rutas fijas, 20 de 20 pruebas; pendiente: `stp.py` cita `.claude/plan.md`, que no está en el repo. Borrador de la parte de Emilio del informe (T5.2) en `docs/informe/parte_emilio.md`. |
| 2026-12-02 | Andrés (con agente) | T1.3 completa: `tormenta_broadcast.py` (PR #4 y su ajuste) corrido en la VM de Andrés; sin STP 1 050 153 paquetes en 5 s, con STP 23. La tormenta sin STP empezó antes del arping por un *Neighbor Advertisement* de IPv6; queda en el resultado de T1.3. Responsable en el plan: Emilio; el borrador lo hizo Andrés con un agente, a pedido de Andrés, y Emilio lo fusionó (PR #4). |
| 2026-12-02 | Andrés (con agente) | T4.1, T4.3 y T4.4 completas: dashboard del PR #5, fusionado por Emilio. Responsable en el plan: Emilio; el borrador lo hizo Andrés con un agente. Faltan T4.5 (revisión) y T4.6 (capturas). T4.2 no se hizo: ver Pendientes de decisión. |
| 2026-12-02 | Emilio (con agente) | Se fusiona el PR #6 (tormenta) con los cambios locales de Emilio: conflictos de PLAN.md resueltos combinando los dos lados. T4.4 queda con la evidencia de los dos; se retira la propuesta sobre la tormenta después del congelamiento, porque T1.3 ya está hecha; fase 4 al día con T4.6. |
| 2026-12-02 | Emilio (con agente) | Docstrings de la tormenta: el plan no los cubría. El script ya tenía el de módulo y casi todos los de función; se agregan los de `Caso.total`, `paquetes_antes`, `paquetes_despues`, `a_dict` y `main` (solo texto, sin cambio de comportamiento) y se suma la revisión a T1.4. |
| 2026-12-02 | Emilio (con agente) | T1.3 repetida en la VM de Emilio (17:36): sin STP 975 182 paquetes en 5 s, con STP 23; `tormenta_empezo_antes_del_arping` = `true`, causado por *Neighbor Advertisement* de IPv6 a `ff02::1`, como en la VM de Andrés. Limpieza verificada: sin interfaces ni procesos colgados, `disable_ipv6` = 0 y sin archivos de root en `resultados/`. Los archivos de esta corrida quedan en `resultados/tormenta_vm_emilio/` para no pisar los de Andrés. |
| 2026-12-02 | Andrés (con agente) | T5.6, parte del clon limpio: hecha por Andrés a las 17:19, antes del congelamiento, sobre 843f71d (fa57320 solo agrega docstrings). Pasan las pruebas del dominio (20 de 20), `verificar_stp` (6 de 6), `verificar_mpls` (8 de 8), la tormenta y la corrida de prueba (STP 9,47 Mbps, MPLS 18,92 Mbps). T5.6 queda abierta: falta recorrer la tabla de requisitos juntos. Desde las 18:00 no hay commits de código: el último cambio de código es fa57320 (17:48). La salida no se sube al repo porque sus `resultados/` pisarían los de la corrida final; queda en la VM de Andrés (`~/revision-final`). |
| 2026-12-02 | Emilio (con agente) | T5.6, segunda corrida desde un clon limpio en la VM de Emilio (19:56, después del congelamiento, mismo código): todo pasa, pero la corrida de prueba da STP 8,44 y MPLS 14,43 Mbps, menos que en la VM de Andrés; se anota para las observaciones del informe (T5.4), sin repetir ni ajustar. Se sube solo la salida de texto (`resultados/revision_final/salida_vm_emilio.txt`), no los `resultados/` de ese clon. Se recorrió la tabla de requisitos: 7 de 10 filas con evidencia; las otras 3 esperan T5.4 y las revisiones cruzadas. Cambio de texto en `stp.py` (la referencia a `.claude/plan.md`) después de las 18:00, a pedido de Emilio: Andrés debe confirmarlo. T5.3 y T5.4 siguen sin marcar y sin archivo en el repo. |
| 2026-12-02 | Emilio (con agente) | Emilio confirma que la entrega y la presentación son el jue 3 dic (antes: entrega mié 2 y presentación la semana del 7). Se actualiza la tabla de fechas y se escribe [docs/plan_informe_presentacion.md](docs/plan_informe_presentacion.md): horario de esta noche y de mañana, estructura del informe por sección y responsable, guion de 12 diapositivas, demo con plan B y orden de recortes. Las revisiones cruzadas (T1.4, T2.3, T3.6, T4.5) quedan para mañana temprano, como estudio para la defensa. |
| 2026-12-02 | Emilio (con agente) | Emilio toma T5.3 y T5.4 (responsable en el plan: Andrés), porque Andrés hizo tareas de Emilio. Borradores en `docs/informe/mpls_y_metodologia.md` y `docs/informe/resultados_y_conclusiones.md`; las cifras de T5.4 se recalcularon desde los 10 JSON y coinciden con `resultados/resumen.json`. No se marcan: faltan la relectura de Emilio, la revisión de Andrés y el formato final (T5.1). Propuesta de revisión cruzada según quién escribió cada parte, en Pendientes de decisión. |
| 2026-12-02 | Emilio (con agente) | T5.1 completa: Emilio decide Google Docs y Google Slides, y la meta de tener todo listo hoy a las 00:00. Se crean en su Drive el informe (las 12 secciones; las de Emilio escritas, con la tabla de la tormenta ya llena con los datos de las dos VM; las de Andrés con guía y cifras; la tabla de resultados lista) y la presentación (12 diapositivas con viñetas, 5 imágenes y notas del orador). [docs/plan_informe_presentacion.md](docs/plan_informe_presentacion.md) se ajusta a la meta: revisiones cruzadas y ensayo pasan a esta noche. Falta compartir los dos archivos con Andrés. |
| 2026-12-02 | Emilio (con agente) | T4.7 (trabajo nuevo, después del congelamiento): pestaña «Topología» del dashboard, la primera que se abre. Dibuja la topología animada (SVG sin JavaScript) en tres modos: STP (s4-eth2 bloqueado), tormenta sin STP y MPLS (etiquetas 100 → 101 y 200 → 201); la cantidad de paquetes por flujo sale de los Mbps medidos y las cifras de la tormenta de `resultados/tormenta/resumen.json`. Código nuevo: `dashboard/topologia.py`, `leer_tormenta()` y `tests/test_topologia.py` (24 de 24 pruebas; `ruff` limpio). Se rehacen las capturas del dashboard (con la pestaña nueva) y se agregan tres de la topología. Se actualizan README, la parte de Emilio del informe y el plan del informe. Pendiente de decisión: que Andrés revise y acepte el cambio. |
| 2026-12-02 | Andrés (con agente) | Informe: las secciones de Andrés (2, 5, 6, 7, 9, 10 y 11) se redactan en el Google Doc a partir de los borradores de Emilio (`docs/informe/`), con 9 figuras (etapa 1: 2, 3, 4, 5, 7a y 7b; dashboard: Comparación, Estabilidad y Latencia) y las cifras de los JSON (9,48 y 18,96 Mbps). Las secciones de Emilio no se tocan: se dejan dos comentarios en el Doc (secciones 4 y 8, ver T5.2). T5.3 y T5.4 siguen abiertas: faltan la relectura de Andrés y la revisión de Emilio de 9–11. En `docs/informe/resultados_y_conclusiones.md` se cambian 9,49 y 18,97 por 9,48 y 18,96, para que coincida con el Doc y el dashboard. |
| 2026-12-02 | Andrés (con agente) | T4.7 revisada y aceptada por Andrés: fusionó el PR #9 (21:47); 24 de 24 pruebas y `AppTest` sin excepciones. PLAN.md vuelve a finales de línea LF (el PR #9 lo había pasado a CRLF) y se corrige la línea de la bitácora de T4.7, que tenía caracteres de control por los escapes de PowerShell. Se quitan las líneas de avance duplicadas de T5.3 y T5.4 y los enlaces a `docs/informe/parte_emilio.md` y `docs/handoff_vm.md`, que `.gitignore` deja fuera del repo. |
| 2026-12-02 | Emilio (con agente) | T5.2: secciones 1, 3, 4, 8 y 12 pulidas en `docs/informe/parte_emilio_para_pegar.md` para pegar en el Doc; corrige la explicación de la tormenta (hoja 2) y quita repeticiones de §8 y agrega la pestaña «Topología» de T4.7 (comentarios de Andrés en el Doc). Emilio indica que Andrés escribe sus secciones (2, 5, 6, 7, 9, 10 y 11) en el mismo Doc, así que T5.3 y T5.4 vuelven a Andrés; los borradores de Emilio quedan como base. No se marca T5.2: falta pegarla en el Doc. |
| 2026-12-02 | Emilio (con agente) | Se fusiona `origin/master` (PR #9 y #10) con el commit local d4087c9: conflictos de PLAN.md resueltos combinando los dos lados (última actualización, avance de T5.2 y bitácora). |
| 2026-12-02 | Emilio (con agente) | PDF del informe (22 páginas) y de la presentación (13 diapositivas) en `docs/entrega/`, con enlaces en el README (sección «Entrega» y árbol de estructura). Se revisó el texto de los PDF: §6.4 ya explica las dos copias en sentidos opuestos, no quedan marcas de Markdown y la diapositiva de la demo lista las seis pestañas. T5.8 y T5.9 siguen abiertas: falta la relectura conjunta y la subida a D2L. |

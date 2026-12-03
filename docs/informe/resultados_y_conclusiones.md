# Informe — Resultados y conclusiones (T5.4)

> Borrador para el informe final. Lo escribe Emilio (con agente) en lugar de Andrés; lo revisa Andrés. Todas las cifras salen de `resultados/` (corrida final del 30 de noviembre en la VM de Andrés) y se recalcularon a partir de los 10 JSON de las repeticiones. Numeración de secciones por ajustar al unir.

## Resultados

### Resumen por escenario

Cinco repeticiones de 30 s por escenario, intercaladas. Media ± desviación estándar muestral (`resultados/resumen.json`).

| Escenario | Flujo A (Mbps) | Flujo B (Mbps) | Suma (Mbps) | CV de la suma | RTT promedio bajo carga |
|---|---:|---:|---:|---:|---:|
| STP | 5,61 ± 1,95 | 3,88 ± 1,93 | **9,48 ± 0,03** | 0,29 % | 182 ± 46 ms |
| MPLS | 9,48 ± 0,03 | 9,49 ± 0,03 | **18,97 ± 0,06** | 0,30 % | 779 ± 7 ms |

MPLS entregó **2,00 veces** la tasa total de STP (18,97 / 9,48).

### Cada repetición

| Rep. | STP: A / B (Mbps) | STP: suma | STP: RTT | MPLS: A / B (Mbps) | MPLS: suma | MPLS: RTT | MPLS: retransmisiones A / B | MPLS: pings perdidos |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4,75 / 4,76 | 9,51 | 201 ms | 9,51 / 9,51 | 19,01 | 774 ms | 320 / 327 | 6,7 % |
| 2 | **9,09 / 0,42** | 9,51 | 100 ms | 9,51 / 9,51 | 19,01 | 781 ms | 321 / 330 | 5,2 % |
| 3 | 4,73 / 4,76 | 9,49 | 202 ms | 9,47 / 9,51 | 18,98 | 775 ms | 322 / 330 | 6,7 % |
| 4 | 4,75 / 4,72 | 9,47 | 203 ms | 9,47 / 9,47 | 18,94 | 773 ms | 321 / 329 | 7,4 % |
| 5 | 4,72 / 4,72 | 9,44 | 204 ms | 9,44 / 9,44 | 18,88 | 790 ms | 323 / 330 | 4,4 % |

En STP no hubo retransmisiones ni pings perdidos en ninguna repetición. Los gráficos de estas cifras están en el dashboard (`dashboard/capturas/1_comparacion.png` a `5_datos.png`).

### Comparación con la hipótesis

La hipótesis decía que con STP la suma se acercaría a 10 Mbps y con MPLS a 20 Mbps. Se cumplió en los dos casos:

| Escenario | Capacidad de los caminos usados | Suma medida | Aprovechamiento |
|---|---:|---:|---:|
| STP | 10 Mbps (un camino) | 9,48 Mbps | 94,8 % |
| MPLS | 20 Mbps (dos caminos) | 18,97 Mbps | 94,8 % |

Los dos escenarios aprovechan igual de bien cada camino que usan: la diferencia está en cuántos caminos usan. El 5 % restante es, en su mayor parte, el costo de las cabeceras: cada trama lleva 1448 bytes de datos de TCP en 1514 bytes (1518 con la etiqueta MPLS), lo que limita la tasa útil a cerca del 95,5 % de la capacidad del enlace.

Las capturas confirman por dónde fue el tráfico:

- **STP:** el árbol tuvo siempre raíz s1 y un solo puerto bloqueado, s4-eth2, con convergencia en 30,6–30,8 s. En la verificación se capturaron 20 paquetes ICMP en cada interfaz de s2 y ninguno en s3: el enlace s3–s4 queda ocioso (`resultados/stp/verificacion/`).
- **MPLS:** en cada repetición R2 y R3 reenviaron hacia R4 casi la misma cantidad de datos (entre 39,9 y 40,2 MB cada uno), así que cada LSP llevó su propio flujo (metadatos de `resultados/mpls/rep_*.json`).

### Variación

La suma es muy estable en los dos escenarios (CV de 0,29 % y 0,30 %). En STP, en cambio, el reparto entre los dos flujos varía mucho (CV de 34,7 % en A y de 49,9 % en B) por la repetición 2, que se explica abajo. Por eso, para comparar los escenarios, la métrica que importa es la suma.

## Resultados no esperados

### 1. Reparto desigual entre flujos en STP

En la repetición 2 de STP el flujo A recibió 9,09 Mbps y el B solo 0,42, mientras que en las otras cuatro se repartieron casi a la mitad (unos 4,75 cada uno). La suma no cambió (9,51 Mbps). En STP los dos flujos compiten por un solo enlace, y TCP (Cubic, el control de congestión por defecto de Linux) no garantiza un reparto parejo entre flujos, sobre todo cuando no hay pérdidas que obliguen al flujo más rápido a frenar: en STP hubo 0 retransmisiones. En esa misma repetición el RTT fue la mitad (100 ms frente a unos 202 ms). En MPLS esto no puede pasar, porque cada flujo tiene su propio camino.

### 2. Latencia mucho mayor en MPLS bajo carga

El RTT bajo carga fue de 779 ms en MPLS frente a 182 ms en STP, con máximos de 1,21 a 1,23 s, entre 4,4 % y 7,4 % de pings perdidos y unas 320 a 330 retransmisiones por flujo. Es *bufferbloat*: cada flujo de MPLS llena la cola de su enlace del núcleo, y una cola de 1000 paquetes de 1518 bytes tarda 1000 × 1518 × 8 / 10 000 000 = 1,214 s en vaciarse a 10 Mbps. Ese es justamente el RTT máximo medido. El ping va a la .11 y comparte la cola del flujo A en el LSP-A, así que espera detrás de ella.

En STP la cola no llegó a llenarse (0 retransmisiones ni pings perdidos). El efecto viene de cómo se llenan las colas de los enlaces en este montaje, no de cómo STP o MPLS reenvían los paquetes. Por eso estos resultados de latencia no permiten afirmar que un protocolo tenga mejor latencia que el otro en general.

### 3. La tormenta de broadcast empezó antes del arping

En la demo de la tormenta, sin STP, los contadores ya crecían antes de que H1 enviara el ARP. La trama que daba vueltas era un *Neighbor Advertisement* de IPv6 que el sistema envía solo al levantar una interfaz (detalle en la sección de la tormenta). Esto refuerza el resultado: sin STP, cualquier trama de broadcast o multicast basta para tumbar la red, aunque nadie la envíe a propósito.

### 4. Corrida de prueba más baja en la VM de Emilio

En la revisión final desde un clon limpio (T5.6), la corrida de prueba de una sola repetición de 10 s dio resultados distintos en cada máquina:

| Máquina virtual | STP | MPLS | MPLS / STP |
|---|---:|---:|---:|
| Andrés (VMware, kernel 7.0.0-38) | 9,47 Mbps | 18,92 Mbps | 2,00 |
| Emilio (VirtualBox, kernel 7.0.0-44) | 8,44 Mbps | 14,43 Mbps | 1,71 |

En la VM de Emilio la verificación de MPLS sí pasó (dos flujos de 5 s: 8,76 + 8,95 = 17,71 Mbps), así que la configuración funciona. Con una sola repetición de 10 s no se puede separar el ruido de un efecto de la máquina, y no se repitió ni se ajustó nada. La medición final (los 10 JSON de arriba) es la de la VM de Andrés. Esto muestra que los números absolutos dependen del equipo donde corre la emulación.

## Conclusiones

Las conclusiones valen para este montaje: la topología base emulada en Mininet, con dos caminos de 10 Mbps, accesos de 100 Mbps y dos flujos TCP de 30 s.

1. **MPLS con dos LSP estáticos aprovechó el doble de capacidad que STP:** 18,97 frente a 9,48 Mbps, con una variación muy baja en los dos (CV de 0,3 %). Esto confirma la hipótesis de la propuesta.
2. **STP evita los bucles a costa de dejar un camino ocioso.** Bloqueó s4-eth2, así que la mitad de la capacidad del núcleo no se usó y los dos flujos tuvieron que compartir 10 Mbps. La demo de la tormenta muestra por qué ese bloqueo es necesario: sin STP, una sola trama de broadcast o multicast genera unos 200 000 paquetes por segundo (1 050 153 en 5 s en la corrida de Andrés y 975 182 en la de Emilio).
3. **MPLS reparte el tráfico, pero a cambio de configuración manual:** una ruta /32 etiquetada por destino en R1, rutas de etiquetas en cada router, `platform_labels` e `input=1` por router, MTU mayor en el núcleo y `rp_filter=0`. Con LSP estáticos tampoco hay recuperación automática ante fallas, algo que este proyecto no midió.
4. **La latencia bajo carga no sirve para comparar los protocolos en este montaje:** la diferencia (779 frente a 182 ms) viene del llenado de las colas, no del reenvío. Como pedía la retroalimentación, la tasa de transferencia y la latencia permiten analizar rendimiento, pero no bastan para afirmar que un protocolo ofrece mejor calidad de servicio en general.
5. **Los resultados son reproducibles con el script, pero los valores absolutos dependen de la máquina.** La proporción de 2 a 1 se mantuvo en las tres corridas de la VM de Andrés (la final y dos de prueba); en la VM de Emilio la única corrida de prueba dio 1,71.

## Recomendaciones y trabajo futuro

- **Tiempo de recuperación ante fallas:** cortar el enlace activo y medir cuánto tardan en recuperarse STP, RSTP y un LSP de respaldo configurado a mano.
- **STP por VLAN (PVST, MSTP):** también reparte el tráfico entre caminos, así que es la comparación más justa frente a MPLS.
- **Colas:** repetir la medición de latencia con colas más cortas o con un gestor de colas como `fq_codel`, para separar el efecto del *bufferbloat*.
- **Más repeticiones en otras máquinas:** correr la medición completa también en la VM de Emilio, para saber si su resultado más bajo es ruido o un efecto de la máquina.
- **Herramienta extendida:** topología editable, una API con un botón para ejecutar los experimentos y topologías más grandes.

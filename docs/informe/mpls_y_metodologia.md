# Informe — Etapa 1, escenario MPLS y metodología (T5.3)

> Borrador para el informe final. Lo escribe Emilio (con agente) en lugar de Andrés; lo revisa Andrés. Todas las cifras salen de archivos del repositorio, citados al lado. Numeración de secciones por ajustar al unir con `parte_emilio.md`.

## Etapa 1: validación de Mininet y MPLS

Antes de construir los escenarios, el profesor pidió comprobar cuatro cosas en el equipo disponible: la conectividad de un solo camino, la inserción y eliminación de etiquetas, el funcionamiento de los dos LSP y los parámetros MPLS del kernel, que por defecto deshabilitan el reenvío por etiquetas.

El script `etapa1/validar_mpls.py` monta la topología base en Mininet y comprueba las cuatro cosas en tres pasos, con 17 pruebas automáticas:

| Paso | Qué hace | Pruebas |
|---|---|---|
| A | Rutas IP estáticas por R1 → R2 → R4, sin etiquetas | H1 alcanza .11 y .12; el tráfico pasa por R2 y nada por R3 |
| B | Solo el LSP-A, para ver cada operación por separado | Con `platform_labels=0` el kernel rechaza la ruta; con `input=0` R2 descarta lo etiquetado; con los dos ajustes, push en R1, swap en R2 y pop en R4 |
| C | Los dos LSP a la vez | Cada flujo por su camino y con sus etiquetas, sin mezclarse; R4 entrega IP sin etiqueta; TCP atraviesa cada LSP |

Los dos integrantes lo corrieron en sus máquinas virtuales y pasaron las 17 pruebas: Andrés el 18 de octubre y el 21 de noviembre (Ubuntu 24.04.5, kernel 7.0.0-38, VMware) y Emilio el 21 de noviembre (VirtualBox, kernel 7.0.0-43). Evidencia: `etapa1/corrida_andres/` y `etapa1/resultados/`.

### Figuras

Capturas de Wireshark de la corrida de Andrés (`etapa1/corrida_andres/figuras/`):

| Figura | Qué muestra |
|---|---|
| 1a, 1b | Paso A: los pings a .11 y .12 pasan por R2 sin etiqueta, y ninguno por R3 |
| 2 | Con `input=0`, R2 recibe la etiqueta 100 y descarta el paquete: no hay respuesta |
| 3 | Push en R1: etiqueta 100, TTL 63, 102 bytes |
| 4 | Swap en R2: etiqueta 101, TTL 62 |
| 5 | Pop en R4: IP sin etiqueta, 98 bytes, TTL 61 |
| 6a, 6b | LSP-A: etiqueta 100 al entrar a R2 y 101 al salir, hacia .11 |
| 7a, 7b | LSP-B: etiqueta 200 al entrar a R3 y 201 al salir, hacia .12 |

Entre las figuras 3 y 5 el paquete pierde 4 bytes, que son la etiqueta, y el TTL baja uno en cada salto. En las figuras 7a y 7b Wireshark marca «no response found!», pero el ping sí funcionó: la respuesta vuelve por R2 (ver «Camino de regreso») y por eso no aparece en las capturas de R3. En la figura 2, en cambio, no hay respuesta porque R2 descartó el paquete.

## Escenario MPLS

### Topología y direcciones

Los nodos del núcleo son routers Linux, cada uno en su propio namespace de red. Cada enlace es una subred /24. El núcleo tiene 10 Mbps y los accesos 100 Mbps, para que los accesos nunca limiten la comparación (el profesor pidió más de 20 Mbps).

| Enlace | Interfaces | Red | Capacidad |
|---|---|---|---|
| H1 – R1 | h1-eth0 / r1-eth0 | 10.0.1.0/24 | 100 Mbps |
| R1 – R2 | r1-eth1 / r2-eth0 | 10.0.12.0/24 | 10 Mbps |
| R1 – R3 | r1-eth2 / r3-eth0 | 10.0.13.0/24 | 10 Mbps |
| R2 – R4 | r2-eth1 / r4-eth0 | 10.0.24.0/24 | 10 Mbps |
| R3 – R4 | r3-eth1 / r4-eth1 | 10.0.34.0/24 | 10 Mbps |
| R4 – H2 | r4-eth2 / h2-eth0 | 10.0.2.0/24 | 100 Mbps |

Los dos escenarios construyen los enlaces desde la misma lista (`experimentos/topologia.py`), así que las capacidades son idénticas por construcción.

### Cómo R1 separa los flujos

Crear dos caminos no basta para repartir el tráfico: R1 necesita un criterio. Se usó la simplificación que sugirió el profesor: H2 tiene dos direcciones (10.0.2.11 y 10.0.2.12) y R1 tiene una ruta /32 etiquetada para cada una. Lo que va a .11 entra al LSP-A y lo que va a .12 entra al LSP-B. Como las rutas /32 son más específicas que la ruta 10.0.2.0/24, ganan para la ida.

| LSP | Destino | R1 inserta (push) | Intercambio (swap) | R4 quita (pop) | Camino |
|---|---|---|---|---|---|
| LSP-A | 10.0.2.11 | 100 | R2: 100 → 101 | 101 | R1 → R2 → R4 |
| LSP-B | 10.0.2.12 | 200 | R3: 200 → 201 | 201 | R1 → R3 → R4 |

Los comandos del LSP-A (el LSP-B es igual, por R3 y con 200 y 201):

```text
r1: ip route add 10.0.2.11/32 encap mpls 100 via 10.0.12.2 dev r1-eth1    # push
r2: ip -f mpls route add 100 as 101 via inet 10.0.24.4 dev r2-eth1        # swap
r4: ip -f mpls route add 101 via inet 10.0.2.11 dev r4-eth2               # pop
```

### Parámetros MPLS del kernel

Por defecto el kernel no reenvía por etiquetas. Hacen falta tres ajustes:

| Ajuste | Valor | Para qué |
|---|---|---|
| Módulos | `mpls_router` y `mpls_iptunnel` | Reenvío por etiquetas y rutas IP con `encap mpls` |
| `net.mpls.platform_labels` | 1000 en cada router | Tamaño de la tabla de etiquetas. Con 0 (por defecto) el kernel rechaza cualquier ruta MPLS; tiene que superar la etiqueta más alta, 201 |
| `net.mpls.conf.<interfaz>.input` | 1 en r2-eth0, r3-eth0, r4-eth0 y r4-eth1 | Aceptar paquetes etiquetados en las interfaces que los reciben. Con 0 (por defecto) se descartan, como muestra la figura 2 |

Estos valores son por namespace de red. En Mininet cada router tiene el suyo, así que se ajustan dentro de cada router y no una sola vez en la VM. Referencia: documentación de sysctl de MPLS del kernel (https://docs.kernel.org/networking/mpls-sysctl.html).

### Otras decisiones de configuración

- **Camino de regreso.** Las respuestas de H2 (los ICMP echo reply y los ACK de TCP) vuelven por IP normal, siempre por R2. Por eso se desactiva el filtro de ruta inversa (`rp_filter=0`): la respuesta de .12 entra a R1 por R2 aunque la ida salió por R3, y con el filtro estricto R1 la descartaría.
- **MTU 1600 solo en el núcleo.** Cada etiqueta agrega 4 bytes. Con MTU 1600 en el núcleo, un paquete IP de 1500 bytes etiquetado pasa sin fragmentarse, como en las redes MPLS reales. Los accesos se quedan en 1500, igual que en STP, así que los dos escenarios envían segmentos TCP del mismo tamaño.
- **Offloads desactivados** en los dos escenarios (`ethtool -K … tx off tso off gso off gro off`). Sin TSO, GSO ni GRO cada paquete viaja con su tamaño real, el limitador de ancho de banda lo mide bien y las capturas muestran los checksums correctos.

### Verificación del escenario

`experimentos/verificar_mpls.py` comprueba el escenario tal como lo usa la medición, con 8 pruebas. Resultado en la VM de Andrés el 30 de noviembre (`resultados/mpls/verificacion/`): 8 de 8.

| Prueba | Resultado |
|---|---|
| M1 | Rutas, LSP y sysctl se aplican sin errores |
| M2, M3 | H1 alcanza .11 y .12 con 0 % de pérdida |
| M4 | LSP-A: 5 pings con etiqueta 100 en r2-eth0 y 5 con 101 en r2-eth1 |
| M5 | LSP-B: 5 pings con etiqueta 200 en r3-eth0 y 5 con 201 en r3-eth1 |
| M6 | 0 paquetes etiquetados cruzados: los flujos no se mezclan |
| M7 | A H2 llegan 5 + 5 paquetes IP sin etiqueta y ninguno con etiqueta |
| M8 | Los dos flujos TCP a la vez durante 5 s: A = 9,34 y B = 9,35 Mbps (suma 18,69, más de 15) |

Las capturas `.pcap` de esa corrida están en `resultados/mpls/verificacion/capturas/`. La revisión final desde un clon limpio volvió a pasar 8 de 8 en las dos máquinas virtuales (T5.6).

## Diferencias con la propuesta v2

| Tema | Propuesta v2 | Implementado | Por qué |
|---|---|---|---|
| Etiquetas | LSP-A: 100 → 200; LSP-B: 101 → 201 | LSP-A: 100 → 101; LSP-B: 200 → 201 | La propuesta las daba como valores de ejemplo que se ajustarían al configurar. Con el esquema final, la centena indica el LSP (1xx para A y 2xx para B), lo que facilita leer las capturas |
| Plan B de STP | Bridges de Linux si Open vSwitch fallaba | No hizo falta: Open vSwitch con STP funcionó | — |

Además, se agregaron decisiones que la propuesta no detallaba y que surgieron al configurar: MTU 1600 en el núcleo, `rp_filter=0` por el camino de regreso, offloads apagados y la red armada desde cero en cada repetición (ver la metodología).

## Metodología de medición

### Mismo código para los dos escenarios

`experimentos/infrastructure/medicion.py` no sabe qué escenario mide: solo usa la interfaz común `Escenario` (`escenarios/base.py`), que implementan `stp.py` y `mpls.py`. Así STP y MPLS se miden exactamente con el mismo tráfico y el mismo código.

### Qué se mide en cada repetición

- **Tráfico:** dos flujos TCP de `iperf3` al mismo tiempo, durante 30 s y con salida en JSON (`-J`). El flujo A va a la .11 (puerto 5201) y el B a la .12 (puerto 5202). H2 tiene un servidor por puerto, que atiende un solo cliente y termina (`-1`).
- **Tasa recibida:** la que reporta iperf3 del lado de H2 para cada flujo, y su suma. También se guardan las retransmisiones de cada flujo.
- **Latencia bajo carga:** ping cada 0,2 s a la dirección del flujo A, desde el segundo 2 (cuando TCP ya salió del arranque lento) hasta 1 s antes del final: 135 pings por repetición. Se guarda el RTT mínimo, promedio y máximo, y la pérdida.
- **Metadatos del escenario:** en STP, la raíz, el puerto bloqueado y el tiempo de convergencia; en MPLS, los LSP y cuántos datos reenviaron R2 y R3 hacia R4.

### Cómo se repite

`experimentos/correr.py` hace 5 repeticiones por escenario y las intercala: STP 1, MPLS 1, STP 2, MPLS 2… Así, si la carga de la VM cambia durante la corrida, afecta a los dos escenarios por igual. Cada repetición arma la red desde cero (construir, preparar, medir y destruir), para que ninguna herede colas, cachés ARP ni estado de TCP de la anterior. En STP, la medición empieza solo después de que el árbol converge (unos 30 s). Si una repetición falla se reintenta una vez; en la corrida final no hizo falta ningún reintento.

Por escenario se calcula la media, la desviación estándar muestral y el coeficiente de variación (CV = desviación / media) de cada flujo, de la suma y del RTT promedio (`experimentos/domain/estadistica.py`, cubierto por las pruebas del dominio).

### Corrida final

30 de noviembre, de 16:57 a 17:05, en la VM de Andrés (Ubuntu 24.04.5, kernel 7.0.0-38, VMware). Evidencia: `resultados/stp/rep_01…05.json`, `resultados/mpls/rep_01…05.json`, `resultados/resumen.json` y `resultados/bitacora_correr.txt`.

### Herramientas

Mininet (API de Python) para emular la red, Open vSwitch para los switches con STP, iproute2 y el MPLS del kernel de Linux para los routers, `iperf3` y `ping` para medir, `tcpdump`, `tshark` y Wireshark para las capturas, y Streamlit con Plotly para el dashboard, que solo lee los JSON de resultados.

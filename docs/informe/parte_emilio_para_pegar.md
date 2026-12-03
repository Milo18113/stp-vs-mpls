## 1. Introducción y problema

Una red de capa 2 con enlaces redundantes tiene un problema: si dos caminos unen el mismo par de switches, una trama de broadcast puede dar vueltas sin fin. La trama Ethernet no tiene TTL, así que nada la descarta. El Spanning Tree Protocol (STP, IEEE 802.1D) lo resuelve bloqueando los puertos que cierran el ciclo y deja un solo árbol activo.

El precio es la capacidad. Mientras no falle nada, el enlace bloqueado no lleva tráfico: de dos caminos de 10 Mbps, solo se usa uno. MPLS reenvía por etiquetas y no por dirección MAC, así que puede mandar cada flujo por un camino distinto sin formar un ciclo.

Este proyecto mide esa diferencia en un montaje emulado con Mininet. Se usan la misma topología de cuatro nodos de núcleo y dos hosts, los mismos dos flujos TCP y las mismas capacidades, una vez con STP y otra con MPLS. **Hipótesis:** con STP la suma de los dos flujos se acerca a 10 Mbps y con MPLS a 20 Mbps. Las conclusiones valen solo para este montaje: miden rendimiento, no calidad de servicio en general.

## 3. Escenario STP

### 3.1 Topología

Los nodos del núcleo son cuatro switches Open vSwitch (s1 a s4), con los mismos enlaces que los routers del escenario MPLS. El acceso va a 100 Mbps y el núcleo a 10 Mbps, para que el acceso nunca limite la comparación.

| Enlace | Capacidad |
|---|---|
| h1 – s1, s4 – h2 | 100 Mbps |
| s1 – s2, s2 – s4, s1 – s3, s3 – s4 | 10 Mbps |

En capa 2 toda la red es un solo dominio de broadcast, así que el escenario usa **una sola subred, 10.0.0.0/24**, sin routers ni rutas. H1 es la .10 y H2 tiene dos direcciones, la .11 y la .12, una por flujo. Son los mismos destinos por los que R1 separa los flujos en MPLS, así que el tráfico es idéntico en los dos escenarios.

### 3.2 Raíz forzada

STP elige como raíz al switch con la menor prioridad de bridge. Con el valor por defecto (32768 en todos), la raíz dependería de la dirección MAC de cada bridge, que Open vSwitch genera al azar cada vez que crea uno. En `stp_show.txt` cada switch tiene un `stp-system-id` distinto, y el árbol podría cambiar de una repetición a otra. Para que el árbol sea siempre el mismo, se fijan las prioridades:

| Switch | Prioridad | Efecto |
|---|---|---|
| s1 | 4096 | Es la raíz |
| s2 | 8192 | Gana el desempate frente a s3 |
| s3, s4 | 32768 | Valor por defecto |

s4 llega a la raíz con el mismo costo por s2 que por s3, y desempata por el vecino con menor prioridad. Elige su puerto raíz hacia s2 y **bloquea su puerto hacia s3 (s4-eth2)**. El único camino activo entre los hosts es H1 → s1 → s2 → s4 → H2, el mismo del LSP-A, y el enlace s3 – s4 queda ocioso. Se usa STP clásico con OVS en modo *standalone*: sin controlador, se comporta como un switch normal que aprende direcciones MAC.

### 3.3 Verificación

`verificar_stp.py` corre seis pruebas (S1 a S6) en la VM. El 1 de diciembre pasaron las seis, con la evidencia en `resultados/stp/verificacion/`:

- **Convergencia en 31,3 s.** Es lo esperado en STP clásico: cada puerto pasa 15 s en *listening* y 15 s en *learning* antes de reenviar (15 + 15 = 30 s). Mientras tanto la red no reenvía datos, por eso los experimentos esperan a que STP converja antes de medir. En las cinco repeticiones de la corrida final tardó entre 30,6 y 30,8 s.
- **Raíz s1** (prioridad 4096) y **un solo puerto bloqueado, s4-eth2**, con rol *alternate*. Los demás puertos reenvían.
- **Un solo camino:** el ping a .11 y a .12 no pierde paquetes. Pasan 40 paquetes ICMP por s2 y ninguno por s3.

[Figura: resultados/stp/verificacion/capturas_pantalla/stp_show_s4.png]

Figura N. Salida de `ovs-appctl stp/show` en s4: puerto raíz s4-eth1 hacia s2 y s4-eth2 en *blocking*. Las capturas de s1 a s3 y los `.pcap` de s2 y s3 están en el repositorio.

## 4. Tormenta de broadcast

La demostración muestra *por qué* hace falta STP. Corre **solo dentro de Mininet**, con switches y enlaces virtuales sin conexión con la red física de la VM, y la red se destruye a los 5 s.

**Método.** El script `tormenta_broadcast.py` arma la topología del escenario STP dos veces: una con STP apagado y otra con STP activo. En las dos, H1 envía **un solo ARP broadcast** (`arping`) a una IP que nadie tiene, 10.0.0.99, así que nadie responde. Se cuentan los paquetes que envían los puertos de s1 a s4, una vez por segundo, durante 2 s antes y 5 s después del arping.

**Resultado esperado.** Sin STP, el núcleo tiene un ciclo (s1 – s2 – s4 – s3 – s1). Cada switch reenvía el broadcast por todos sus puertos menos por el que entró: s1 lo envía hacia s2 y hacia s3, y esas dos copias recorren el ciclo en sentidos opuestos sin parar. En cada vuelta, s1 y s4 entregan otra copia a H1 y a H2, así que los contadores crecen a un ritmo constante. Con STP, s4-eth2 está bloqueado, no hay ciclo y el broadcast llega una sola vez a cada switch. Los contadores casi no se mueven: solo suben con las BPDU, una cada 2 s por puerto designado.

**Resultado.** Paquetes enviados por los puertos de s1 a s4, acumulados desde que se creó la red (VM de Andrés, 2 de diciembre, `resultados/tormenta/tabla.txt`):

| t (s) | Sin STP | Con STP |
|---|---|---|
| −2 | 3 | 123 |
| −1 | 162 662 | 129 |
| 0 (arping) | 335 608 | 129 |
| +1 | 686 795 | 140 |
| +2 | 861 651 | 146 |
| +3 | 1 036 389 | 146 |
| +4 | 1 210 914 | 152 |
| +5 | 1 385 761 | 152 |

En los 5 s posteriores al arping pasaron **1 050 153 paquetes sin STP** (unos 210 000 por segundo) y **23 con STP** (las BPDU y el ARP). La corrida en la VM de Emilio dio el mismo orden de magnitud: 975 182 y 23 (`resultados/tormenta_vm_emilio/`).

**Resultado no esperado.** Sin STP, la tormenta empezó *antes* del arping en las dos VM: 335 605 paquetes en los 2 s previos en la de Andrés y 269 021 en la de Emilio. Las tramas capturadas muestran la causa: un *Neighbor Advertisement* de IPv6 a todos los nodos (ff02::1, MAC de multicast 33:33:00:00:00:01), que el sistema envía solo al levantar una interfaz. Es multicast, así que cada switch lo inunda como a un broadcast. En una red con un ciclo, basta una trama así para desatar la tormenta. El script apaga IPv6 en las interfaces nuevas mientras corre, pero esta trama sale igual. El resultado refuerza la conclusión: sin STP, la red cae aunque nadie envíe un broadcast a propósito, y con STP el mismo estímulo apenas mueve los contadores.

## 8. Visualización: el dashboard

El dashboard (`dashboard/app.py`, con Streamlit y Plotly) **solo lee los JSON de `resultados/`**. No ejecuta Mininet ni mide nada, así que corre en cualquier computador con `streamlit run dashboard/app.py`. Recalcula la media, la desviación y el CV de las repeticiones con el mismo código de dominio que usa la medición, y la lectura de los archivos está separada de los gráficos. La prioridad del proyecto son los experimentos; el dashboard es el complemento que reúne los resultados.

Arriba muestra las cifras principales: la suma de cada escenario con su desviación y CV, y la razón MPLS / STP. Debajo hay seis pestañas:

| Pestaña | Qué muestra | Para qué sirve |
|---|---|---|
| Topología (la primera que se abre) | La topología animada en tres modos: STP con s4-eth2 bloqueado, la tormenta sin STP y MPLS con sus etiquetas. La cantidad de paquetes de cada flujo es proporcional a sus Mbps medidos | Explicar en un minuto qué hace cada escenario antes de ver los números. La animación es ilustrativa: solo la cantidad de paquetes sale de las mediciones |
| Comparación | Barras por flujo (A, B y suma) y escenario, media ± desviación, con líneas en 10 y 20 Mbps | Ver de un vistazo si cada escenario llega a la capacidad de uno o de dos caminos |
| Estabilidad | Un punto por repetición (suma, flujo A o flujo B) | Ver si las cinco corridas dieron lo mismo y detectar repeticiones atípicas |
| Latencia | Caja del RTT promedio del ping bajo carga, y tabla de pings y retransmisiones | Comparar la latencia, con la advertencia de que bajo carga mide la cola del enlace |
| Contexto | En STP: raíz, puerto bloqueado, convergencia y camino activo. En MPLS: los dos LSP, el MTU y los MB por R2 y R3 | Relacionar los números con la configuración de cada escenario |
| Datos | Tabla con todas las repeticiones | Rastrear cualquier cifra hasta su JSON |

[Figura: dashboard/capturas/0a_topologia_stp.png]

[Figura: dashboard/capturas/0b_topologia_tormenta.png]

[Figura: dashboard/capturas/0c_topologia_mpls.png]

Figura N. Pestaña Topología en sus tres modos: STP, tormenta sin STP y MPLS. Las capturas de Comparación, Estabilidad y Latencia se leen en las secciones 9 y 10.

## 12. Reproducibilidad

Todo el código, los resultados y las capturas están en el repositorio: https://github.com/Milo18113/stp-vs-mpls. Hace falta Ubuntu 24.04 en una máquina virtual con Mininet, Open vSwitch, iperf3 y los módulos MPLS del kernel. Desde la raíz del repositorio:

| Paso | Comando | Qué produce |
|---|---|---|
| 1 | `sudo python3 -m experimentos.verificar_stp` | Verificación S1–S6 de STP |
| 2 | `sudo python3 -m experimentos.tormenta_broadcast` | Demo de la tormenta |
| 3 | `sudo python3 -m experimentos.verificar_mpls` | Verificación M1–M8 de MPLS |
| 4 | `sudo python3 -m experimentos.correr` | Medición final: 5 repeticiones de 30 s por escenario |
| 5 | `streamlit run dashboard/app.py` | Dashboard (corre también en Windows) |

La revisión final se hizo desde un clon limpio en las dos máquinas virtuales. En las dos pasaron las 20 pruebas del dominio, S1–S6, M1–M8 y una corrida de prueba de la medición, y la tormenta dio el mismo resultado en ambas.

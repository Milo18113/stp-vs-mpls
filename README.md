# STP vs MPLS en Mininet

Proyecto final de Redes de Computadoras · Andrés Lanchimba y Emilio Puga

Herramienta en Python y Mininet que compara STP (conmutación de capa 2 con Open vSwitch) y MPLS (reenvío por etiquetas del kernel de Linux) sobre la misma topología y con el mismo tráfico. Al final, un dashboard reúne los resultados de los dos escenarios.

## Entrega

- **Informe:** [docs/entrega/informe_stp_vs_mpls.pdf](docs/entrega/informe_stp_vs_mpls.pdf)
- **Presentación:** [docs/entrega/presentacion_stp_vs_mpls.pdf](docs/entrega/presentacion_stp_vs_mpls.pdf)

Son las versiones entregadas en D2L. Cada cifra del informe sale de los archivos de [`resultados/`](resultados/).

## Estado

| Parte | Qué incluye | Estado |
|---|---|---|
| [Etapa 1](etapa1/) | Validar Mininet y MPLS: un camino IP, inserción, intercambio y eliminación de etiquetas, y los dos LSP | Completa: 17 de 17 pruebas en las máquinas de los dos |
| [Escenarios](experimentos/) | Contrato común (`experimentos/topologia.py` y `experimentos/domain/modelos.py`), escenario STP con Open vSwitch y escenario MPLS, cada uno con su verificación | STP: 6 de 6 y demo de la tormenta hecha (sin STP, 1 050 153 paquetes en 5 s; con STP, 23); MPLS: 8 de 8; los dos en revisión |
| Medición | Los dos flujos iperf3 a la vez y ping bajo carga, 5 repeticiones por escenario, con los resultados en JSON | Corrida final hecha (STP 9,48 Mbps, MPLS 18,96 Mbps); en revisión |
| [Dashboard](dashboard/) | Streamlit y Plotly sobre los JSON de `resultados/` | Listo; falta la revisión |

Las tareas pendientes, sus responsables y fechas están en [PLAN.md](PLAN.md).

## Topología base

```
            ┌──── R2 ────┐
H1 ──── R1 ─┤            ├─ R4 ──── H2 (10.0.2.11 y 10.0.2.12)
            └──── R3 ────┘
```

- Núcleo a 10 Mbps (en MPLS, con MTU 1600 para que quepa la etiqueta); accesos H1–R1 y R4–H2 a 100 Mbps.
- **LSP-A:** tráfico hacia 10.0.2.11 por R2, etiquetas 100 → 101.
- **LSP-B:** tráfico hacia 10.0.2.12 por R3, etiquetas 200 → 201.
- Las respuestas de H2 vuelven por IP normal, siempre por R2.

Las direcciones, interfaces y decisiones de diseño están en la sección 3 de [etapa1/README.md](etapa1/README.md).

## Requisitos

- Ubuntu 24.04 LTS, de preferencia en una máquina virtual. El kernel de WSL2 puede no traer MPLS.
- Kernel con los módulos `mpls_router` y `mpls_iptunnel`.
- Paquetes:

```bash
sudo apt update
sudo apt install -y mininet openvswitch-switch iperf3 tcpdump ethtool iproute2 wireshark tshark git
sudo systemctl enable --now openvswitch-switch
```

## Cómo reproducir la etapa 1

```bash
git clone https://github.com/Milo18113/stp-vs-mpls.git
cd stp-vs-mpls/etapa1
sudo bash verificar_entorno.sh      # debe terminar con «todo listo»
sudo python3 validar_mpls.py        # debe terminar con «17 de 17 pruebas pasan»
sudo chown -R $USER:$USER .         # el script crea resultados/ y capturas/ como root
bash evidencias.sh                  # en cada captura, «visto» debe coincidir con «esperado»
```

La guía paso a paso, con la instalación de la VM y los problemas frecuentes, está en [etapa1/README.md](etapa1/README.md).

Los escenarios STP y MPLS, sus verificaciones y la medición se corren desde la raíz del repositorio; el orden está en [experimentos/README.md](experimentos/README.md).

## Cómo abrir el dashboard

El dashboard solo lee los JSON de `resultados/`, así que no necesita Mininet y corre en Windows, Linux o macOS. Desde la raíz del repositorio:

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

Se abre en `http://localhost:8501`, en la pestaña «Topología», que muestra de forma animada cómo funciona STP, la tormenta sin STP y MPLS. Las capturas de cada pestaña, con los resultados de la corrida final, están en [`dashboard/capturas/`](dashboard/capturas/).

## Estructura

```
stp-vs-mpls/
├── README.md                  este archivo
├── TOPOLOGIA.md               la topología común y los dos flujos
├── etapa1/
│   ├── README.md              guía de la etapa 1
│   ├── verificar_entorno.sh   revisa herramientas, Open vSwitch y MPLS del kernel
│   ├── validar_mpls.py        monta la topología y ejecuta las 17 pruebas
│   ├── evidencias.sh          resume las capturas con tshark
│   ├── resultados/            corrida de Emilio: etapa1_resumen.json y etapa1_bitacora.txt
│   ├── capturas/              corrida de Emilio: los 11 archivos .pcap
│   ├── capturas_pantalla/     corrida de Emilio: capturas de Wireshark
│   └── corrida_andres/        corrida de Andrés: salidas, .pcap y las figuras del informe
├── experimentos/              escenarios STP y MPLS, verificaciones y medición
├── resultados/                JSON de la medición, verificaciones y tormenta (ver experimentos/README.md)
├── dashboard/                 app de Streamlit y capturas de pantalla
├── docs/
│   ├── entrega/               PDF del informe y de la presentación entregados
│   └── informe/               borradores del informe en Markdown
└── tests/                     pruebas del dominio, sin Mininet
```

## Resultados de la etapa 1

### Corridas

| Integrante | Fecha | Ubuntu | Kernel | Virtualización | Resultado | Salidas |
|---|---|---|---|---|---|---|
| Andrés | 18 oct 2026 | 24.04.5 LTS | 7.0.0-38-generic | VMware | 17 de 17 | [`etapa1/corrida_andres/`](etapa1/corrida_andres/) |
| Andrés | 21 nov 2026 | 24.04.5 LTS | 7.0.0-38-generic | VMware | 17 de 17 | [`etapa1/corrida_andres/`](etapa1/corrida_andres/) |
| Emilio | 21 nov 2026 | 24.04.5 LTS | 7.0.0-43-generic | VirtualBox | 17 de 17 | `etapa1/resultados/`, `etapa1/capturas/` y [`etapa1/capturas_pantalla/`](etapa1/capturas_pantalla/EVIDENCIAS.md) |

Cada corrida guarda sus propias salidas, porque el script usa siempre los mismos nombres de archivo. Las figuras del informe salen de las capturas de Andrés del 21 de noviembre.

### Figuras

| Figura | Captura | Qué muestra |
|---|---|---|
| [1a](etapa1/corrida_andres/figuras/fig1a_un_camino_r2-eth0.png) | `A_r2-eth0` | Paso A: pings a .11 y .12 sin etiqueta, pasando por R2 |
| [1b](etapa1/corrida_andres/figuras/fig1b_un_camino_r3-eth0.png) | `A_r3-eth0` | Paso A: ningún ping pasa por R3 |
| [2](etapa1/corrida_andres/figuras/fig2_input0_r2-eth0.png) | `B2_r2-eth0_input0` | Con `input=0`, R2 recibe la etiqueta 100 y descarta el paquete: no hay respuesta |
| [3](etapa1/corrida_andres/figuras/fig3_push_r2-eth0.png) | `B3_r2-eth0` | Push en R1: etiqueta 100, TTL 63, 102 bytes |
| [4](etapa1/corrida_andres/figuras/fig4_swap_r2-eth1.png) | `B3_r2-eth1` | Swap en R2: etiqueta 101, TTL 62 |
| [5](etapa1/corrida_andres/figuras/fig5_pop_r4-eth2.png) | `B3_r4-eth2` | Pop en R4: IP sin etiqueta, 98 bytes, TTL 61 |
| [6a](etapa1/corrida_andres/figuras/fig6a_lspA_r2-eth0.png) · [6b](etapa1/corrida_andres/figuras/fig6b_lspA_r2-eth1.png) | `C_r2-eth0` · `C_r2-eth1` | LSP-A: 100 al entrar a R2 y 101 al salir, hacia .11 |
| [7a](etapa1/corrida_andres/figuras/fig7a_lspB_r3-eth0.png) · [7b](etapa1/corrida_andres/figuras/fig7b_lspB_r3-eth1.png) | `C_r3-eth0` · `C_r3-eth1` | LSP-B: 200 al entrar a R3 y 201 al salir, hacia .12 |

Entre las figuras 3 y 5 el paquete pierde 4 bytes (la etiqueta) y el TTL baja uno en cada salto.

En las figuras 7a y 7b Wireshark marca «no response found!», pero el ping sí funcionó (prueba C2, 0 % de pérdida). La respuesta vuelve por R2 y por eso no aparece en las capturas de R3. En la figura 2, en cambio, no hay respuesta porque R2 descartó el paquete.

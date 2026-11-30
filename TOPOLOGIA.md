# Topología del proyecto STP vs MPLS

Topología base que monta `etapa1/validar_mpls.py`. Los datos salen de la sección 3 de `etapa1/README.md`.

## Enlaces físicos

Núcleo a 10 Mbps y accesos a 100 Mbps, para que los accesos nunca limiten la comparación.

```mermaid
flowchart LR
    H1["H1<br/>10.0.1.10"]
    R1(["R1"])
    R2(["R2"])
    R3(["R3"])
    R4(["R4"])
    H2["H2<br/>10.0.2.11<br/>10.0.2.12"]

    H1 ---|"10.0.1.0/24 · 100 Mbps<br/>h1-eth0 ↔ r1-eth0 .1"| R1
    R1 ---|"10.0.12.0/24 · 10 Mbps<br/>r1-eth1 .1 ↔ r2-eth0 .2"| R2
    R1 ---|"10.0.13.0/24 · 10 Mbps<br/>r1-eth2 .1 ↔ r3-eth0 .3"| R3
    R2 ---|"10.0.24.0/24 · 10 Mbps<br/>r2-eth1 .2 ↔ r4-eth0 .4"| R4
    R3 ---|"10.0.34.0/24 · 10 Mbps<br/>r3-eth1 .3 ↔ r4-eth1 .4"| R4
    R4 ---|"10.0.2.0/24 · 100 Mbps<br/>r4-eth2 .1 ↔ h2-eth0"| H2
```

## LSP y etiquetas

R1 separa los flujos por la dirección de destino: lo que va a `.11` entra al LSP-A y lo que va a `.12` entra al LSP-B. Las respuestas de H2 vuelven por IP normal y siempre por R2 (por eso `rp_filter=0`).

```mermaid
flowchart LR
    H1["H1"]
    R1(["R1<br/>push"])
    R2(["R2<br/>swap 100 → 101"])
    R3(["R3<br/>swap 200 → 201"])
    R4(["R4<br/>pop"])
    H2["H2"]

    H1 -->|"IP"| R1
    R1 -->|"LSP-A · etiqueta 100"| R2
    R2 -->|"LSP-A · etiqueta 101"| R4
    R1 -->|"LSP-B · etiqueta 200"| R3
    R3 -->|"LSP-B · etiqueta 201"| R4
    R4 -->|"IP sin etiqueta"| H2

    H2 -.->|"respuestas por IP"| R4
    R4 -.-> R2
    R2 -.-> R1
    R1 -.-> H1

    linkStyle 1,2 stroke:#1f77b4,stroke-width:3px
    linkStyle 3,4 stroke:#ff7f0e,stroke-width:3px
```

| LSP | Destino | R1 inserta | Intercambio | R4 quita | Camino |
|---|---|---|---|---|---|
| LSP-A (azul) | 10.0.2.11 | 100 | R2: 100 → 101 | 101 | R1 → R2 → R4 |
| LSP-B (naranja) | 10.0.2.12 | 200 | R3: 200 → 201 | 201 | R1 → R3 → R4 |

## Parámetros MPLS por router

Se configuran dentro de cada router, porque en Mininet cada uno tiene su propio namespace de red.

| Router | `platform_labels` | `input=1` en |
|---|---|---|
| R1 | 1000 | — (solo inserta, no recibe etiquetas) |
| R2 | 1000 | r2-eth0 |
| R3 | 1000 | r3-eth0 |
| R4 | 1000 | r4-eth0, r4-eth1 |

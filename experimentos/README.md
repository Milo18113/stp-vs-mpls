# Experimentos STP vs MPLS

Código de las fases 1 a 3. Todo se corre desde la raíz del repositorio, dentro de la VM y con `sudo`, porque Mininet necesita root.

## Orden de ejecución

| Paso | Comando | Qué comprueba o produce | Tiempo aprox. |
|---|---|---|---|
| 1 | `sudo python3 -m experimentos.verificar_stp` | S1–S6: STP converge, raíz s1, puerto bloqueado s4-eth2 y un solo camino | 1 min |
| 1b | `sudo python3 -m experimentos.tormenta_broadcast` | Demo de la tormenta de broadcast: un solo ARP sin STP genera más de 10 000 paquetes en 5 s; con STP, los contadores quedan estables | 1 min |
| 2 | `sudo python3 -m experimentos.verificar_mpls` | M1–M8: los dos LSP con sus etiquetas y los dos flujos TCP a la vez (> 15 Mbps) | 30 s |
| 3 | `sudo python3 -m experimentos.correr --repeticiones 1 --duracion 10` | Prueba rápida de la medición (una repetición de cada escenario) | 2 min |
| 4 | `sudo python3 -m experimentos.correr` | La medición final: 5 repeticiones de 30 s por escenario, intercaladas | 10 min |

Al terminar, `sudo` no deja archivos de root: los scripts le devuelven la carpeta `resultados/` al usuario.

## Qué mide cada repetición

`correr.py` arma la red desde cero en cada repetición. Así ninguna hereda colas, cachés ARP ni estado de TCP de la anterior. Los escenarios se intercalan (stp 1, mpls 1, stp 2…), para que un cambio de carga en la VM afecte a los dos por igual.

En cada repetición, `infrastructure/medicion.py` hace lo mismo en STP y en MPLS:

- Lanza los dos flujos TCP de iperf3 al mismo tiempo, cada uno durante `--duracion` segundos: el flujo A hacia la `.11` (puerto 5201) y el B hacia la `.12` (puerto 5202).
- Mientras corren, hace ping cada 0,2 s a la `.11`, desde el segundo 2 hasta 1 s antes del final.
- Guarda la tasa que recibió H2 en cada flujo, las retransmisiones, el RTT y los metadatos del escenario. En STP: raíz, puerto bloqueado y tiempo de convergencia. En MPLS: los LSP y los MB que pasaron por R2 y por R3.

La duración y las repeticiones por defecto están en `config.py` y se pueden cambiar con variables de entorno (`STP_MPLS_DURACION_S`, `STP_MPLS_REPETICIONES`, `STP_MPLS_RESULTADOS`).

## Resultados

```
resultados/
├── stp/rep_01.json … rep_05.json    una repetición por archivo (domain/modelos.py → Repeticion)
├── mpls/rep_01.json … rep_05.json
├── resumen.json                     media, desviación muestral y CV por escenario
├── bitacora_correr.txt
├── stp/verificacion/                salida de verificar_stp.py
├── tormenta/                        salida de tormenta_broadcast.py (tabla.txt con los contadores)
└── mpls/verificacion/               salida de verificar_mpls.py (con las capturas .pcap)
```

Para leerlos desde Python (también en Windows, sin Mininet), usen `infrastructure/resultados.py`: `leer_repeticiones('mpls')` y `leer_resumen()`. Si se vuelve a correr un escenario, sus repeticiones anteriores se mueven a `<escenario>/anteriores/<fecha>/` y no se mezclan con las nuevas.

## Pruebas sin la VM

El dominio (estadística y lectura de las salidas de iperf3 y ping) no importa Mininet y se prueba en cualquier equipo:

```
python -m unittest discover -s tests -v
```

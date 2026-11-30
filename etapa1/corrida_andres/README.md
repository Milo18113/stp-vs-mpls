# Etapa 1: corrida de Andrés

Salidas de `verificar_entorno.sh`, `validar_mpls.py` y `evidencias.sh` (los scripts de `../`) en la máquina virtual de Andrés. Las dos corridas pasaron las 17 pruebas.

| Fecha | Ubuntu | Kernel | Virtualización | Resultado | Salidas |
|---|---|---|---|---|---|
| 18 oct 2026 | 24.04.5 LTS | 7.0.0-38-generic | VMware | 17 de 17 | `verificacion_andres_18oct.txt`, `validacion_andres_18oct.txt` |
| 21 nov 2026, 19:23 | 24.04.5 LTS | 7.0.0-38-generic | VMware | 17 de 17 | `verificacion_andres.txt`, `validacion_andres.txt`, `resultados/`, `capturas/` |

- `resultados/`: `etapa1_resumen.json`, `etapa1_bitacora.txt` y `etapa1_evidencias.txt` de la corrida del 21 de noviembre.
- `capturas/`: los 11 `.pcap` de esa misma corrida.
- `figuras/`: capturas de pantalla de Wireshark tomadas de esos `.pcap`. Son las figuras del informe; la lista está en el [README principal](../../README.md#figuras).

La corrida de Emilio (21 nov, 22:46, VirtualBox, kernel 7.0.0-43-generic, 17 de 17) está en `../resultados/` y `../capturas/`, y sus capturas de pantalla en `../capturas_pantalla/`.

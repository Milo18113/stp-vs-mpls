# Instrucciones para agentes

Proyecto final de Redes: comparación de STP y MPLS en Mininet. Integrantes: Emilio Puga y Andrés Lanchimba.

## Plan del proyecto

[PLAN.md](PLAN.md) es la lista única de tareas del proyecto. Respeta las reglas que tiene al inicio.

- **Al empezar:** lee PLAN.md para saber en qué fase está el proyecto, quién es responsable de cada tarea y qué falta.
- **Al terminar o bloquearse una tarea:** actualiza su casilla con la fecha, quién la hizo y la evidencia; agrega una línea en la bitácora; actualiza la tabla «Estado por fase» y la fecha de «Última actualización».
- **No marques una tarea como completa sin evidencia** (archivo, salida de un comando o commit). Si no pudiste verificarla, dilo en la bitácora.
- **No cambies responsables, fechas ni alcance.** Anota la propuesta en «Pendientes de decisión».
- Si aparece trabajo nuevo que no está en el plan, agrégalo como tarea en la fase que corresponda y anótalo en la bitácora.

## Contexto

- Propuesta aprobada, con el feedback del profesor: [Propuesta de Proyecto de Redes STP vs MPLS.md](indicaciones/Propuesta%20de%20Proyecto%20de%20Redes%20STP%20vs%20MPLS.md).
- Topología, direcciones y etiquetas: [TOPOLOGIA.md](TOPOLOGIA.md).
- Cómo correr los experimentos: [experimentos/README.md](experimentos/README.md). Mininet solo corre en la VM de Ubuntu y con `sudo`; desde Windows solo se pueden correr las pruebas del dominio y el dashboard.
- Arquitectura: `experimentos/domain/` es puro (sin Mininet); `experimentos/infrastructure/` tiene los escenarios, la medición y el acceso a archivos.
- Los dos deben poder explicar cualquier parte del proyecto. Todo código nuevo debe ser fácil de leer y explicar.

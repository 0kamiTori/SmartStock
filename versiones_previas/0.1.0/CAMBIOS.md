# Registro de desarrollo · 30/11/2026

- Alcance vigente: inventario predictivo. Se actualizan presentación, pitch e informes vigentes para reflejar esta decisión.
- Se conservaron pesos y métricas de los tres modelos. No se realizó una nueva evaluación del test ni se modificaron resultados para adaptarlos a la interfaz.
- Se implementaron UI, API local, SQLite, escenarios y registro de versiones. Esto permite usar los pronósticos, pero no demuestra beneficios operativos.
- La importación exige continuidad y no modifica registros anteriores. Evita interpretar silenciosamente faltantes como cero, a costa de exigir corrección de la fuente.
- Se propone una fórmula de pedido con stock de seguridad y recepciones pendientes. Su validación económica está pendiente.
- Se mantienen las fechas de dato y ajuste visibles. Los datos de demostración no se presentan como inventario actual.
- Se añadieron pruebas de inferencia, persistencia, importación atómica, validación y HTTP. El resultado de esas pruebas se guarda al empaquetar.

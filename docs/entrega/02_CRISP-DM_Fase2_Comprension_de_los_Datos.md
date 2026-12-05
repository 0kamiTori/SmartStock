# CRISP-DM · Fase 2: Comprensión de los datos

*Grupo D192P · Integrantes: Julian Hernando Perez Villamizar, John Eduardo Ortiz Castellanos y Juan David Paredes Cubides · Versión del proyecto 0.3.0 · 05/12/2026*

## 1. Propósito de la fase

Antes de modelar hay que saber **qué datos hay, qué significan, cómo se comportan y qué tan confiables son**. Esta fase recolecta, describe, explora y verifica la calidad de los datos. Las cifras de este informe se recalcularon el 05/12/2026 sobre `training/datos_preparados/serie_diaria_sku.csv`, el catálogo y los plazos.

## 2. Recolección inicial: fuentes

| Fuente | Archivo | Contenido | Uso |
|---|---|---|---|
| Movimientos de inventario | Origen de `serie_diaria_sku.csv` | 1.997 movimientos: 1.749 ventas, 211 compras, 25 transferencias de salida y 12 mermas | Base de la serie diaria |
| Catálogo de productos | `data/catalogo_parametros.csv` | 12 SKU: nombre, categoría, costo unitario, stock de seguridad, mínimo, punto de reorden, máximo, costos | Política de pedido y valoración; **no** como predictor |
| Proveedores | `training/datos_preparados/proveedores_parametros.csv` y `data/lead_times.json` | Plazo nominal de cada SKU (3 a 15 días), promedio histórico y desviación | Horizonte del consumo en plazo; **no** como predictor |

**Origen:** todos los datos son **sintéticos**, como lo declaran sus propias columnas (`data_origin = SYNTHETIC_AS_DECLARED_IN_DU`). Las fuentes declaraban 365 días, pero la cobertura real es de 150 días; se corrigió y se documenta con la cifra real.

## 3. Descripción de los datos

**Cobertura:** 12 productos × 150 días (13/05/2026 a 09/10/2026) = **1.800 pares producto-día**.

| Columna | Significado |
|---|---|
| `sku`, `date` | Producto y día (clave única) |
| `sales_qty` | Unidades vendidas registradas ese día (**la variable que se quiere pronosticar**) |
| `purchase_qty`, `scrap_qty`, `transfer_out_qty`, `transfer_in_qty` | Compras recibidas, mermas y transferencias |
| `net_movement_qty`, `transaction_count` | Movimiento neto y número de transacciones del día |
| `ending_stock_balance` | Stock al cierre del día |
| `no_recorded_movement`, `zero_fill_assumption` | Marcas de días sin movimiento y de días rellenados con cero |
| `history_started` | Si el producto ya tenía historia ese día |
| `location_id`, `location_is_assumed` | Bodega (`BODEGA_CENTRAL_01`, supuesta) |
| `source_timezone` | Zona horaria de la fuente (no especificada) |
| `partition` | Entrenamiento, validación o prueba |

**Productos:**

| SKU | Producto | Categoría | Costo unitario | Plazo (días) |
|---|---|---|---:|---:|
| SKU-1001 | Arroz Blanco Premium 1kg | Granos | 1.850 | 7 |
| SKU-1002 | Aceite Vegetal 1L | Aceites | 4.200 | 10 |
| SKU-1003 | Leche Entera UHT 1L | Lácteos | 3.100 | 4 |
| SKU-1004 | Galletas Chocolate 300g | Snacks | 2.600 | 5 |
| SKU-1005 | Café Molido Premium 500g | Bebidas | 9.800 | 12 |
| SKU-1006 | Detergente Líquido 1L | Aseo | 5.400 | 9 |
| SKU-1007 | Atún Enlatado 170g | Conservas | 3.900 | 15 |
| SKU-1008 | Papel Higiénico x4 Rollos | Aseo | 4.500 | 6 |
| SKU-1009 | Azúcar Refinada 1kg | Granos | 2.100 | 8 |
| SKU-1010 | Jugo Natural 500ml | Bebidas | 1.800 | 5 |
| SKU-1011 | Agua Mineral 600ml | Bebidas | 1.200 | 3 |
| SKU-1012 | Chocolate Barra 100g | Snacks | 3.400 | 11 |

## 4. Exploración de los datos

**Ventas por producto** (días con historia):

| SKU | Venta media diaria | Desviación | Máximo | Días sin venta |
|---|---:|---:|---:|---:|
| SKU-1011 Agua | 39,95 | 12,18 | 86 | 1 % |
| SKU-1010 Jugo | 25,97 | 9,20 | 58 | 1 % |
| SKU-1003 Leche | 25,07 | 8,85 | 63 | 1 % |
| SKU-1001 Arroz | 15,91 | 4,97 | 29 | 0 % |
| SKU-1004 Galletas | 13,63 | 4,83 | 28 | 1 % |
| SKU-1009 Azúcar | 12,85 | 5,24 | 39 | 1 % |
| SKU-1008 Papel | 11,21 | 5,33 | 32 | 2 % |
| SKU-1002 Aceite | 10,52 | 3,66 | 24 | 0 % |
| SKU-1005 Café | 9,83 | 7,17 | 74 | 1 % |
| SKU-1006 Detergente | 7,45 | 9,53 | 33 | **58 %** |
| SKU-1007 Atún | 3,01 | 5,61 | 24 | **74 %** |
| SKU-1012 Chocolate | 2,07 | 4,32 | 18 | **79 %** |

**Hallazgos:**
1. **Dos tipos de demanda.** Nueve productos venden casi todos los días (demanda regular). Tres productos (detergente, atún y chocolate) no venden la mayoría de los días y, cuando venden, lo hacen en cantidades grandes: es **demanda intermitente**, la más difícil de pronosticar. Por eso se compararon también métodos específicos para ella (Croston y SBA).
2. **Patrón semanal marcado.** La venta media sube el fin de semana:

   | Día | Lun | Mar | Mié | Jue | Vie | Sáb | Dom |
   |---|---:|---:|---:|---:|---:|---:|---:|
   | Venta media por SKU | 12,96 | 11,63 | 12,27 | 13,56 | 15,67 | **20,16** | 17,82 |

   El día de la semana debe ser una variable del modelo.
3. **Picos ocasionales.** Algunos máximos (café 74, agua 86) son varias veces la media. Se conservan, porque son ventas registradas, no errores.
4. **Sin agotamientos en la historia base.** El stock mínimo observado es 29 unidades: ningún día cerró en cero. Por eso la venta registrada de la historia base no está censurada; en datos reales sí podría estarlo.
5. **Compras frecuentes.** Se registran 210 días con compras: el stock se repone de forma regular.
6. **Plazos muy distintos.** Van de 3 días (agua) a 15 (atún). El horizonte que importa para reponer cambia por producto.

## 5. Verificación de la calidad

| Comprobación | Resultado | Decisión |
|---|---|---|
| Duplicados de producto y día | 0 | — |
| Cantidades o stock negativos | 0 | — |
| Valores nulos | 63 celdas, todas en los **9 días anteriores a la primera observación** de SKU-1007 (7 días) y SKU-1012 (2 días) | Esos días se marcan como "sin historia" y se excluyen; no se inventan |
| Días sin movimiento registrado | 307, de los cuales 298 se rellenaron con cero tras la primera observación | Supuesto de **registro completo**: un día sin registro se toma como venta cero. Debe confirmarse con datos reales |
| Transferencias de entrada | 0 en todo el período | Columna sin información; no se usa |
| Zona horaria | No especificada | Se conserva el calendario de la fuente; no se convierte a UTC |
| Bodega | Una sola, supuesta (`location_is_assumed = 1`) | La unidad de decisión es el SKU |
| Fechas de vigencia del catálogo y de los plazos | No se conocen (`parameter_as_of_date_known = 0`) | No se usan como predictores, para no meter información que quizá no existía en esa fecha |
| Cobertura declarada frente a la real | 365 días declarados, 150 reales | Se documenta la cifra real |

## 6. Conclusiones de la fase

- Los datos alcanzan para pronosticar la venta diaria por SKU con variables de historia reciente y de calendario.
- La demanda intermitente de tres productos exige cuidado: los errores relativos serán mayores.
- La historia base no tiene agotamientos, pero la aplicación debe tratar los días sin stock de datos futuros: el seguimiento los excluye.
- El catálogo y los plazos sirven para la **política de pedido**, no para predecir ventas.
- Todo resultado tendrá la advertencia de **datos sintéticos**.

## 7. Pendientes con datos reales

- Inventario de las fuentes reales: sistema de ventas, responsables y frecuencia de actualización.
- Confirmar el significado de un día sin registros (¿cero ventas o falta de dato?).
- Conciliar los movimientos con los saldos de stock.
- Registrar los días sin stock y las entregas reales de los proveedores.

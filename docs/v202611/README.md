# Manuscrito rehecho con GlobColour 202611: resultados

Esta carpeta reúne los resultados de rehacer los análisis de `docs/manuscrito_en_2026-12-09.txt` con GlobColour versión 202611 (GC2026.1, QUID 8.0). Todos los archivos se copiaron de la VM el 2026-12-10.

El código que los genera está en el repositorio `ocean_primary_production`, rama `v202611` (commit 70759c0), carpeta `manuscript/v202611/`. Los productos de la versión anterior no se modificaron.

## Qué leer primero

1. [reporte_manuscrito_v202611.md](reporte_manuscrito_v202611.md) es el informe completo:
   - §1: qué es 202611 y cómo citarlo.
   - §2: el registro de cifras.
   - §3: las afirmaciones que caen, cambian o se sostienen.
   - §4: los análisis nuevos (a)–(e).
   - §5: la lista de figuras.
2. [datos/registro/registro_cifras.md](datos/registro/registro_cifras.md) recoge las 203 cifras del manuscrito con su sección, la frase donde aparecen, el valor del texto, el valor recalculado con la versión anterior y el valor con 202611. La versión en CSV está en [datos/registro/registro_cifras.csv](datos/registro/registro_cifras.csv).
3. [figuras_manuscrito/](figuras_manuscrito/) contiene las figuras finales con 202611:

   | Figuras | Contenido |
   |---|---|
   | Fig1 a Fig6 | Figuras principales |
   | Fig4 y Fig5, variantes balanceada y de significancia | Variantes de la revisión |
   | FigS1 a FigS4 | Suplementarias |
   | FigeDNA1 a FigeDNA3, FigSeDNA | eDNA |
   | P3a y P3b | Análisis nuevos del paso 3: forma del descenso y artefacto de 2018 |

## Tablas de respaldo (`datos/`)

Las rutas reproducen las de `~/datos_v202611/` en la VM.

| Carpeta | Contenido |
|---|---|
| `verificacion/verificacion_versiones_mensual.csv` | Comparación mes a mes entre la versión anterior y 202611 para la CHL y cada PFT (paso 1) |
| `salidas/` | Pipeline principal (Fig. 1–6): series de la cuenca, medias quinquenales, STL, HMM, ENSO, Granger y composición regional |
| `revision/tablas/T1–T8` | Análisis de la revisión. T1: escalones GC−MODIS. T2: cobertura y sensibilidad. T3: covariables y surgencia. T4: máscaras de Caso 2. T5: cambios citados en el texto. T6: PDO y Toda-Yamamoto. T7: significancia por píxel. T8: escalones de 2016 y 2018, y recuperación |
| `revision/figuras/` | Figuras de la revisión, en inglés (EN) y español (ES) |
| `edna_run/` | Comparación entre eDNA y satélite |
| `paso3/tablas/` | P3a: escalón frente a rampa. P3b: homogeneidad 2016/2018. P3ce: magnitud y recuperación. P3_series_DIATO: series usadas |
| `paso3/l3_menos_modelo/` | Diferencias L3 202611 − modelos de un solo sensor (MODIS-A y VIIRS-N) |
| `comandos.log` | Registro de cada paso ejecutado |

## Advertencias para la redacción

- En todas las tablas, `product_version` indica la versión del producto.
- Magnitud del descenso de diatomeas: la cifra recomendada es −52 % (polígono, L3 202611, con el escalón de 2018 corregido). En aguas profundas es −44 %. La cota inferior, con series de un solo sensor, va de −20 a −33 %.
- El escalón de 2018 (+0.17 a +0.22 log10) persiste en 202611. Cualquier cifra posterior a 2018 sin corregir sobrestima las diatomeas.
- El 24.6 % es la media de los porcentajes mensuales en el polígono, no en el rectángulo; en el rectángulo es 28.0 %. El texto mezcla dos definiciones.

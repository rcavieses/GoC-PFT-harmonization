# El manuscrito rehecho con GlobColour 202611

Rama `v202611` de ocean_primary_production, creada desde `disponibilidad-codigo` (a5b479a). Fecha: 2026-12-11.
El manuscrito de referencia es `docs/manuscrito_en_2026-12-09.txt`, que está en el repositorio GoC-PFT-harmonization.
Todos los datos y salidas de 202611 están en `~/datos_v202611` (VM `dataserver02`). La versión anterior no se modificó.

Cada salida registra la versión del producto. Los CSV tienen la columna `product_version` y los NetCDF el atributo global `product_version`. El marcado lo hace `manuscript/v202611/99_marcar_version.py`.

---

## 1. Qué es la versión 202611

**Producto.** `cmems_obs-oc_glo_bgc-plankton_my_l3-multi-4km_P1D`, versión **202611**, publicada el 2026-11-24. Pertenece a los productos OCEANCOLOUR_GLO_BGC_L3_MY_009_103 y, para el L4, OCEANCOLOUR_GLO_BGC_L4_MY_009_104. Corresponde a la versión del sistema **GC2026.1**.

**Cita.** Garnesson, P., Mangin, A., Bretagnon, M. y Jutard, Q. *Quality Information Document for OC TAC Products, OCEANCOLOUR OBSERVATIONS GlobColour* (CMEMS-OC-QUID-009-101to104-111-113-116-118), issue 8.0, mayo de 2026, aprobado por el equipo de calidad de CMEMS el 07/10/2026. Copernicus Marine Service. Las secciones pertinentes son V.2.2 y la Tabla 31, que cubre los eventos de 2026-11.

**Cambios relevantes para el manuscrito** (Tabla 31, 2026-11, GC2026.1):

1. **GLOPHYTS en los nueve PFT/PSC.** El QUID dice (V.2.2): «*These time-series previously showed noticeable breaks between pre- and post-OLCI eras, the exact date being 2016-04-25 […] The GLOPHYTS correction is a machine learning model that is applied on the OLCI data to align it to the pre-OLCI dataset.*» La referencia es [RD81]: Xi, H., Bretagnon, M., Mehdipour, E., Demaria, J., Mangin, A. y Bracher, A. *Consistent long-term observations of surface phytoplankton functional types from space*. En: Copernicus Ocean State Report 9 (OSR9), *State Planet* 6-osr9, 7 (doi:10.5194/sp-6-osr9-7). **Esta versión implementa Xi et al. (2025), GLOPHYTS.** La corrección se aplica solo a los datos de OLCI; los PFT anteriores a la entrada de OLCI no se reprocesaron.
2. **Actualización de la LUT de OC5 para MODIS**, en línea con el reprocesamiento R2022 de la NASA. Este cambio afecta a la CHL multisensor desde la entrada de MODIS-Aqua (2002-07).
3. **Otros cambios sin efecto en este análisis:** nuevas variables CHL-gradient, conjuntos de carbono (POC y DOC) y PFT en OLCI-300 m.
4. **Cambios ya presentes desde GC2026.0 (2026-03):** entrada de VIIRS-JPSS2 desde el 2023-03-31 y retiro de MODIS desde el 2026-04-01.

**Versión anterior.** Es la del manuscrito: el archivo diario `pft_golfo_california_2000_2024.nc`, descargado antes del 2026-02-01. El archivo no registra su versión y el catálogo solo muestra 202611. Por la fecha de descarga, corresponde probablemente a 202411 (GC2024.0).

### Qué cambió en los datos del Golfo

La comparación se hizo píxel-día dentro del polígono de 13,928 píxeles, entre 2000-01 y 2025-12. Script `02_verificar_versiones.py`; tabla en `~/datos_v202611/verificacion/verificacion_versiones_mensual.csv`.

| Variable | 2000-01..2002-06 | 2002-07..2016-03 | 2016-04 | 2016-05..2025-12, nueva/vieja (mediana mensual) |
|---|---|---|---|---|
| CHL | idéntica | 0.87–0.89 de la vieja (≈96 % de los píxel-día cambian más de 1 %) | — | 0.92–0.94 |
| PFT (los nueve) | (sin PFT) | **idénticos (100 %)** | cambian 12.5 % de los píxel-día (OLCI desde el 25 de abril) | DIATO ×1.9–2.2, MICRO ×1.2, HAPTO = NANO ×0.72–0.86, DINO ×0.57, PROKAR ×0.93, PICO ×0.42, GREEN ×0.35, PROCHLO ×0.08–0.10 |

- **CHL:** el cociente nueva/vieja salta en las transiciones de sensores: +2 % en 2012-05 (fin de MERIS) y +4 % en 2016-05 (OLCI).
- **PFT antes de 2016:** son idénticos a la versión anterior aunque la CHL cambió. Por eso, entre 2002 y 2016 los PFT de 202611 ya no son coherentes con la CHL de 202611.
- **Días faltantes:** la versión 202611 no tiene el 2017-01-07, que da 404 en el servidor. Tampoco tiene el 2000-11-17 ni el 2001-11-18, que la versión vieja tenía pero vacíos. Se rellenaron con NaN para conservar el calendario completo del archivo viejo; el atributo `dias_ausentes_en_la_version` los registra.

---

## 2. Registro de cifras

El registro incluye todas las cifras del resumen, la sección 4 y las que se repiten en la discusión. Columnas:
- **manuscrito:** el valor tal como aparece en el texto;
- **anterior:** el valor recalculado a partir de las salidas de la versión vieja (control de extracción);
- **202611:** el valor con el mismo cálculo sobre las salidas nuevas;
- **cambio:** 202611 − anterior.

El script es `manuscript/v202611/04_registro_cifras.py` y la tabla completa con `product_version` está en `~/datos_v202611/registro/registro_cifras.csv`.

**Control de la extracción.** La columna «anterior» reproduce el texto en todas las cifras salvo cinco.
- **Sin cálculo original localizado.** En estos dos casos no encontré el cálculo entre las salidas. Se recalculan con una definición propia, documentada en el script, y se aplica la misma a ambas versiones:
  - **#60**, anomalía de Prochlorococcus: 7.2 frente a 6.6;
  - **#99**, «p ≥ 0.77» de las tendencias antes y después del escalón: 0.32 / 0.22.
- **#81:** el texto dice que ninguna diferencia de CHL fue significativa en más del 1 % de los píxeles. La salida vieja da 1.02 % para 2020-24 menos 2005-09.
- **#159 y #176:** los rangos de fechas del texto (agosto–noviembre y julio–noviembre de 2012) combinan fechas de escalón y de Pettitt. El registro solo usa fechas de Pettitt.

Otras observaciones sobre el registro:
- **Diferencias de redondeo:** la #96 da 0.45 frente a 0.46 en el texto y la #85 da 0.079 frente a 0.080.
- **#158:** el texto dice «gap-free L4 (−57.6 %)», pero ese valor es el **L4 mensual** (fila c1 de T2). El gap-free con Hirata da −25.3 %.
- **Datación del escalón de las verdes y su periodo previo:** los scripts la toman del Pettitt de la serie. En 202611 cae en 2012-02 y no en 2016-05. Las cifras #62–#71 y #116–#117 reflejan esa elección automática, que es el método del manuscrito. El escalón de 2016-05 forzado está en la #203 y en P3b.

|   id | seccion   | cifra                                                                               | manuscrito              | anterior                | 202611                  | cambio    |
|-----:|:----------|:------------------------------------------------------------------------------------|:------------------------|:------------------------|:------------------------|:----------|
|    1 | Resumen   | fecha del punto de cambio de las diatomeas                                          | Nov 2012                | 2012-11                 | 2012-04                 | distinto  |
|    2 | Resumen   | descenso de la media de diatomeas 2005-09 -> 2015-19 (%)                            | −59                     | -59                     | -44                     | +14.8     |
|    3 | Resumen   | reducción de la amplitud estacional de las diatomeas (%)                            | −48                     | -48                     | -37                     | +11.6     |
|    4 | Resumen   | contribución de diatomeas jul2002-2011 (%; media de % mensuales)                    | 24.6                    | 24.6                    | 24.6                    | +0        |
|    5 | Resumen   | contribución de diatomeas 2017-2024 (%; media de % mensuales)                       | 8.7                     | 8.7                     | 23.8                    | +15.1     |
|    6 | Resumen   | discontinuidad instrumental de verdes/Prochlorococcus (fecha del escalón)           | Apr–May 2016            | 2016-04 / 2016-05       | 2012-01 / 2012-02       | distinto  |
|    7 | 4.1       | composición 2002-2024 ponderada por biomasa: GREEN (%)                              | 44.1                    | 44.1                    | 34.0                    | -10.1     |
|    8 | 4.1       | composición 2002-2024 ponderada por biomasa: HAPTO (%)                              | 20.4                    | 20.4                    | 21.9                    | +1.47     |
|    9 | 4.1       | composición 2002-2024 ponderada por biomasa: DIATO (%)                              | 18.8                    | 18.8                    | 26.2                    | +7.43     |
|   10 | 4.1       | composición 2002-2024 ponderada por biomasa: PROKAR (%)                             | 9.4                     | 9.4                     | 11.4                    | +1.96     |
|   11 | 4.1       | composición 2002-2024 ponderada por biomasa: DINO (%)                               | 7.3                     | 7.3                     | 6.6                     | -0.72     |
|   12 | 4.1       | composición 2002-2024 media de % mensuales: GREEN (%)                               | 42.8                    | 42.8                    | 34.2                    | -8.61     |
|   13 | 4.1       | composición 2002-2024 media de % mensuales: HAPTO (%)                               | 21.0                    | 21.0                    | 22.6                    | +1.63     |
|   14 | 4.1       | composición 2002-2024 media de % mensuales: DIATO (%)                               | 17.5                    | 17.5                    | 23.2                    | +5.66     |
|   15 | 4.1       | composición 2002-2024 media de % mensuales: PROKAR (%)                              | 11.8                    | 11.8                    | 13.4                    | +1.61     |
|   16 | 4.1       | composición 2002-2024 media de % mensuales: DINO (%)                                | 6.9                     | 6.9                     | 6.6                     | -0.28     |
|   17 | 4.1       | DIATO jul2002-2011 (% media mensual)                                                | 24.6                    | 24.6                    | 24.6                    | +0        |
|   18 | 4.1       | DIATO 2017-2024 (% media mensual)                                                   | 8.7                     | 8.7                     | 23.8                    | +15.1     |
|   19 | 4.1       | GREEN jul2002-2011 (% media mensual)                                                | 33.9                    | 33.9                    | 33.9                    | +0        |
|   20 | 4.1       | GREEN 2017-2024 (% media mensual)                                                   | 57.1                    | 57.1                    | 34.8                    | -22.3     |
|   21 | 4.1       | DINO jul2002-2011 (% media mensual)                                                 | 5.9                     | 5.9                     | 5.9                     | +0        |
|   22 | 4.1       | DINO 2017-2024 (% media mensual)                                                    | 8.2                     | 8.2                     | 7.3                     | -0.87     |
|   23 | 4.1       | HAPTO jul2002-2011 (% media mensual)                                                | 21.5                    | 21.5                    | 21.5                    | +0        |
|   24 | 4.1       | HAPTO 2017-2024 (% media mensual)                                                   | 18.8                    | 18.8                    | 22.8                    | +4        |
|   25 | 4.1       | PROKAR jul2002-2011 (% media mensual)                                               | 14.2                    | 14.2                    | 14.2                    | +0        |
|   26 | 4.1       | PROKAR 2017-2024 (% media mensual)                                                  | 7.1                     | 7.1                     | 11.2                    | +4.05     |
|   27 | 4.1       | PICO jul2002-2011 (% media mensual)                                                 | 48.1                    | 48.1                    | 48.1                    | +0        |
|   28 | 4.1       | PICO 2017-2024 (% media mensual)                                                    | 64.2                    | 64.2                    | 46.0                    | -18.2     |
|   29 | 4.1       | MICRO jul2002-2011 (% media mensual)                                                | 30.5                    | 30.5                    | 30.5                    | +0        |
|   30 | 4.1       | MICRO 2017-2024 (% media mensual)                                                   | 16.9                    | 16.9                    | 31.2                    | +14.2     |
|   31 | 4.1       | Alto Golfo: DIATO 2005-09 (% ponderado)                                             | 29.5                    | 29.5                    | 29.5                    | +0        |
|   32 | 4.1       | Alto Golfo: DIATO 2020-24 (% ponderado)                                             | 7.4                     | 7.4                     | 31.5                    | +24.1     |
|   33 | 4.1       | Alto Golfo: GREEN 2005-09 (% ponderado)                                             | 34.6                    | 34.6                    | 34.6                    | +0        |
|   34 | 4.1       | Alto Golfo: GREEN 2020-24 (% ponderado)                                             | 69.9                    | 69.9                    | 32.8                    | -37.1     |
|   35 | 4.1       | Grandes Islas: DIATO 2005-09 (% ponderado)                                          | 39.4                    | 39.4                    | 39.4                    | +0        |
|   36 | 4.1       | Grandes Islas: DIATO 2020-24 (% ponderado)                                          | 14.9                    | 14.9                    | 34.8                    | +19.9     |
|   37 | 4.1       | Grandes Islas: GREEN 2005-09 (% ponderado)                                          | 30.9                    | 30.9                    | 30.9                    | +0        |
|   38 | 4.1       | Grandes Islas: GREEN 2020-24 (% ponderado)                                          | 48.3                    | 48.3                    | 31.5                    | -16.8     |
|   39 | 4.1       | Golfo central: DIATO 2005-09 (% ponderado)                                          | 29.5                    | 29.5                    | 29.5                    | +0        |
|   40 | 4.1       | Golfo central: DIATO 2020-24 (% ponderado)                                          | 12.2                    | 12.2                    | 29.7                    | +17.5     |
|   41 | 4.1       | Golfo central: GREEN 2005-09 (% ponderado)                                          | 33.6                    | 33.6                    | 33.6                    | +0        |
|   42 | 4.1       | Golfo central: GREEN 2020-24 (% ponderado)                                          | 51.4                    | 51.4                    | 33.8                    | -17.6     |
|   43 | 4.1       | Golfo sur: DIATO 2005-09 (% ponderado)                                              | 25.3                    | 25.3                    | 25.3                    | +0        |
|   44 | 4.1       | Golfo sur: DIATO 2020-24 (% ponderado)                                              | 9.8                     | 9.8                     | 25.2                    | +15.4     |
|   45 | 4.1       | Golfo sur: GREEN 2005-09 (% ponderado)                                              | 33.3                    | 33.3                    | 33.3                    | +0        |
|   46 | 4.1       | Golfo sur: GREEN 2020-24 (% ponderado)                                              | 55.7                    | 55.7                    | 34.6                    | -21.1     |
|   47 | 4.1       | Entrada: DIATO 2005-09 (% ponderado)                                                | 19.2                    | 19.2                    | 19.2                    | +0        |
|   48 | 4.1       | Entrada: DIATO 2020-24 (% ponderado)                                                | 9.1                     | 9.1                     | 17.2                    | +8.1      |
|   49 | 4.1       | Entrada: GREEN 2005-09 (% ponderado)                                                | 32.9                    | 32.9                    | 32.9                    | +0        |
|   50 | 4.1       | Entrada: GREEN 2020-24 (% ponderado)                                                | 48.0                    | 48.0                    | 35.4                    | -12.6     |
|   51 | 4.1       | pérdida relativa de la proporción de diatomeas, Alto Golfo (%)                      | −75                     | -75                     | 7                       | +81.7     |
|   52 | 4.1       | pérdida relativa de la proporción de diatomeas, Entrada (%)                         | −53                     | -53                     | -10                     | +42.2     |
|   53 | 4.1       | PROCHLO/PROKAR media jul2002-mar2016                                                | 0.51                    | 0.51                    | 0.51                    | +0        |
|   54 | 4.1       | PROCHLO/PROKAR media desde abr2016                                                  | 7.43                    | 7.43                    | 0.52                    | -6.91     |
|   55 | 4.1       | escalón de ln(PROCHLO/PROKAR): factor                                               | 11.8                    | 11.8                    | 0.8                     | -11       |
|   56 | 4.1       | escalón de ln(PROCHLO/PROKAR): fecha (Pettitt)                                      | Apr 2016                | 2016-04                 | 2007-02                 | distinto  |
|   57 | 4.1       | escalón de ln(PROCHLO/PROKAR): p permutación                                        | 0.002                   | 0.002                   | 0.026                   | +0.024    |
|   58 | 4.1       | años desde 2017 con PROCHLO > PROKAR los 12 meses                                   | 8 de 8 (2017-2024)      | 8 de 8                  | 0 de 8                  | distinto  |
|   59 | 4.1       | meses con PROCHLO > PROKAR en 2002-2015                                             | 1                       | 1                       | 1                       | +0        |
|   60 | 4.1       | anomalía de PROCHLO: 12 meses después / antes de abr2016 (veces; def. propia)       | 6.6                     | 7.2                     | 1.0                     | -6.21     |
|   61 | 4.1       | anomalía de PROKAR: 12 meses después / antes de abr2016 (veces; def. propia)        | 0.91                    | 0.91                    | 0.85                    | -0.051    |
|   62 | 4.1       | escalón de GREEN: fecha                                                             | May 2016                | 2016-05                 | 2012-02                 | distinto  |
|   63 | 4.1       | escalón de GREEN: factor                                                            | 2.44                    | 2.44                    | 0.76                    | -1.67     |
|   64 | 4.1       | escalón de GREEN: p permutación                                                     | 0.002                   | 0.002                   | 0.002                   | +0        |
|   65 | 4.1       | tendencia de GREEN, registro completo (mg m-3 año-1)                                | +0.013                  | +0.013                  | -0.003                  | -0.016    |
|   66 | 4.1       | tendencia de GREEN, registro completo: p                                            | <0.001                  | 0.000                   | 0.000                   | +2.43e-08 |
|   67 | 4.1       | tendencia de GREEN con el escalón en el modelo (mg m-3 año-1)                       | −0.002                  | -0.002                  | +0.001                  | +0.00319  |
|   68 | 4.1       | tendencia de GREEN con el escalón: p                                                | 0.42                    | 0.42                    | 0.08                    | -0.342    |
|   69 | 4.1       | tendencia de GREEN antes del escalón (mg m-3 año-1)                                 | −0.005                  | -0.005                  | -0.000                  | +0.0052   |
|   70 | 4.1       | tendencia de GREEN antes del escalón (% de la media por década)                     | −33                     | -33                     | -1                      | +31.7     |
|   71 | 4.1       | periodo 'antes del escalón' de GREEN (el script lo toma del Pettitt)                | jul2002-abr2016         | 2002-07..2016-04        | 2002-07..2012-01        | distinto  |
|   72 | 4.1       | punto de cambio de la proporción de diatomeas (Pettitt / escalón)                   | Dec 2015 – May 2016     | 2015-12 / 2016-05       | 2009-05 / 2009-05       | distinto  |
|   73 | 4.1       | punto de cambio de la concentración de diatomeas (escalón / Pettitt)                | Oct–Nov 2012            | 2012-10 / 2012-11       | 2012-03 / 2012-04       | distinto  |
|   74 | 4.1       | punto de cambio de la CHL total (Pettitt)                                           | Nov 2012                | 2012-11                 | 2012-11                 | igual     |
|   75 | 4.2       | CHL media 2000-2004 (mg m-3)                                                        | 1.087                   | 1.087                   | 1.038                   | -0.049    |
|   76 | 4.2       | CHL media 2005-2009 (mg m-3)                                                        | 1.157                   | 1.157                   | 0.996                   | -0.161    |
|   77 | 4.2       | CHL media 2010-2014 (mg m-3)                                                        | 1.140                   | 1.140                   | 0.988                   | -0.153    |
|   78 | 4.2       | CHL media 2015-2019 (mg m-3)                                                        | 0.928                   | 0.928                   | 0.847                   | -0.0808   |
|   79 | 4.2       | CHL media 2020-2024 (mg m-3)                                                        | 1.066                   | 1.066                   | 0.985                   | -0.0809   |
|   80 | 4.2       | CHL 2015-19 frente a 2005-09 (%)                                                    | −20                     | -20                     | -15                     | +4.87     |
|   81 | 4.2       | CHL: máximo % de píxeles significativos (FDR 10 %) en las diferencias de la Fig. 5a | ≤1                      | 1.02                    | 0.82                    | -0.204    |
|   82 | 4.3       | STL: tendencia de diatomeas, media de 2002 (mg m-3)                                 | 0.174                   | 0.174                   | 0.174                   | -0.000371 |
|   83 | 4.3       | STL: mínimo de la tendencia (mg m-3)                                                | 0.046                   | 0.046                   | 0.058                   | +0.0116   |
|   84 | 4.3       | STL: fecha del mínimo de la tendencia                                               | Sep 2017                | 2017-09                 | 2016-10                 | distinto  |
|   85 | 4.3       | STL: tendencia en 2024 (último valor, mg m-3)                                       | 0.080                   | 0.079                   | 0.109                   | +0.0296   |
|   86 | 4.3       | amplitud estacional antes de 2012 (mg m-3)                                          | 0.257                   | 0.257                   | 0.255                   | -0.00133  |
|   87 | 4.3       | amplitud estacional desde 2012 (mg m-3)                                             | 0.133                   | 0.133                   | 0.162                   | +0.029    |
|   88 | 4.3       | HMM: media del estado alto (mg m-3)                                                 | 0.201                   | 0.200                   | 0.192                   | -0.00834  |
|   89 | 4.3       | HMM: media del estado bajo (mg m-3)                                                 | 0.048                   | 0.048                   | 0.055                   | +0.00656  |
|   90 | 4.3       | HMM: inicializaciones con la misma solución                                         | 18 de 20                | 18 de 20                | 19 de 20                | distinto  |
|   91 | 4.3       | HMM: % de meses en estado alto jul2002-2011                                         | 54                      | 54                      | 54                      | +0        |
|   92 | 4.3       | HMM: % de meses en estado alto 2012-2015                                            | 33                      | 33                      | 33                      | +0        |
|   93 | 4.3       | HMM: % de meses en estado alto 2016-2024                                            | 19                      | 19                      | 42                      | +23.1     |
|   94 | 4.3       | HMM: meses en estado alto 2014-2017                                                 | 10                      | 10                      | 11                      | +1        |
|   95 | 4.3       | HMM: último mes alto en 2014-2017                                                   | Feb 2016                | 2016-02                 | 2017-12                 | distinto  |
|   96 | 4.3       | escalón de diatomeas: factor                                                        | 0.46                    | 0.45                    | 0.68                    | +0.229    |
|   97 | 4.3       | escalón de diatomeas: fecha                                                         | Oct 2012                | 2012-10                 | 2012-03                 | distinto  |
|   98 | 4.3       | escalón de diatomeas: p permutación                                                 | 0.002                   | 0.002                   | 0.002                   | +0        |
|   99 | 4.3       | tendencia de diatomeas antes / después del escalón: p (def. propia, HAC)            | ≥0.77                   | 0.32 / 0.22             | 0.58 / 0.00             | distinto  |
|  100 | 4.3       | DIATO media 2005-2009 (mg m-3)                                                      | 0.149                   | 0.149                   | 0.149                   | +0        |
|  101 | 4.3       | DIATO media 2015-2019 (mg m-3)                                                      | 0.061                   | 0.061                   | 0.083                   | +0.0221   |
|  102 | 4.3       | DIATO media 2020-2024 (mg m-3)                                                      | 0.078                   | 0.078                   | 0.118                   | +0.0399   |
|  103 | 4.3       | DIATO 2015-19 frente a 2005-09 (%)                                                  | −59                     | -59                     | -44                     | +14.8     |
|  104 | 4.3       | DIATO: % de píxeles con descenso significativo, 2020-24 menos 2005-09               | 25                      | 25                      | 40                      | +15.8     |
|  105 | 4.3       | GREEN media 2010-2014 (mg m-3)                                                      | 0.154                   | 0.154                   | 0.154                   | +0        |
|  106 | 4.3       | GREEN media 2020-2024 (mg m-3)                                                      | 0.412                   | 0.412                   | 0.146                   | -0.266    |
|  107 | 4.3       | PICO media 2010-2014 (mg m-3)                                                       | 0.210                   | 0.210                   | 0.210                   | +0        |
|  108 | 4.3       | PICO media 2020-2024 (mg m-3)                                                       | 0.455                   | 0.455                   | 0.186                   | -0.269    |
|  109 | 4.3       | PROCHLO media 2010-2014 (mg m-3)                                                    | 0.027                   | 0.027                   | 0.027                   | +0        |
|  110 | 4.3       | PROCHLO media 2020-2024 (mg m-3)                                                    | 0.300                   | 0.300                   | 0.020                   | -0.279    |
|  111 | 4.4       | Granger familia A (15 pares): q mínimo                                              | 0.46                    | 0.46                    | 0.35                    | -0.112    |
|  112 | 4.4       | Granger familia A: p mínimo                                                         | ≥0.07                   | 0.070                   | 0.023                   | -0.0473   |
|  113 | 4.4       | Granger: pruebas de sensibilidad (desfases 1-6) con q<0.05                          | 0 de 90                 | 0 de 90                 | 0 de 90                 | igual     |
|  114 | 4.4       | PROCHLO -> Niño 3.4 antes de abr2016: p                                             | 0.060                   | 0.060                   | 0.060                   | +0        |
|  115 | 4.4       | PROCHLO -> Niño 3.4 antes de abr2016: q                                             | 0.18                    | 0.18                    | 0.18                    | +0        |
|  116 | 4.4       | GREEN con indicadora del escalón: q mínimo                                          | ≥0.67                   | 0.67                    | 0.53                    | -0.145    |
|  117 | 4.4       | GREEN antes del escalón: q mínimo                                                   | ≥0.85                   | 0.85                    | 0.36                    | -0.499    |
|  118 | 4.4       | meses El Niño / Neutral / La Niña                                                   | 70 / 134 / 66           | 70 / 134 / 66           | 70 / 134 / 66           | igual     |
|  119 | 4.4       | CHL: anomalía en El Niño (%)                                                        | −9.5                    | -9.5                    | -8.8                    | +0.64     |
|  120 | 4.4       | CHL en El Niño frente a Neutral: q                                                  | 0.36                    | 0.36                    | 0.31                    | -0.0532   |
|  121 | 4.4       | grupos con anomalía significativa por fase (q<0.05, análisis principal)             | 0                       | 0                       | 0                       | +0        |
|  122 | 4.4       | fase adelantada 3 meses: CHL en La Niña (%)                                         | +19.1                   | +19.1                   | +18.0                   | -1.1      |
|  123 | 4.4       | fase adelantada 3 meses: CHL en La Niña, q                                          | 0.048                   | 0.048                   | 0.016                   | -0.0323   |
|  124 | 4.5       | muestras emparejadas (serie plurianual / crucero 2016)                              | 36 y 20                 | 36 y 20                 | 36 y 20                 | igual     |
|  125 | 4.5       | eDNA-satélite: q mínimo (serie plurianual)                                          | ≥0.20                   | 0.80                    | 0.52                    | -0.277    |
|  126 | 4.5       | eDNA-satélite: q mínimo (crucero 2016)                                              | ≥0.20                   | 0.20                    | 0.07                    | -0.123    |
|  127 | 4.5       | fracción media satelital de haptofitas y verdes (rango)                             | 0.32–0.35               | 0.32–0.35               | 0.26–0.38               | distinto  |
|  128 | 4.5       | τ de Kendall mediano por muestra, serie plurianual                                  | −0.33                   | -0.33                   | -0.44                   | -0.107    |
|  129 | 4.5       | τ de Kendall: p (Wilcoxon), serie plurianual                                        | <0.001                  | 5.8e-07                 | 5.2e-07                 | -6.56e-08 |
|  130 | 4.5       | τ de Kendall mediano por muestra, crucero 2016                                      | 0.00                    | 0.00                    | -0.33                   | -0.333    |
|  131 | 4.5       | % de muestras con el mismo grupo dominante eDNA/satélite (plurianual)               | 0                       | 0                       | 0                       | +0        |
|  132 | 4.6       | CHL MODIS-Aqua: Pettitt                                                             | Nov 2012                | 2012-11                 | 2012-11                 | igual     |
|  133 | 4.6       | CHL GlobColour: Pettitt                                                             | Nov 2012                | 2012-11                 | 2012-11                 | igual     |
|  134 | 4.6       | CHL MODIS-Aqua: factor del escalón                                                  | 0.88                    | 0.88                    | 0.88                    | +0        |
|  135 | 4.6       | CHL GlobColour: factor del escalón                                                  | 0.87                    | 0.87                    | 0.91                    | +0.0373   |
|  136 | 4.6       | CHL: p permutación máx. de los dos escalones                                        | ≤0.012                  | 0.012                   | 0.032                   | +0.02     |
|  137 | 4.6       | CHL MODIS-Aqua 2005-09 -> 2015-19 (%)                                               | −18                     | -18                     | -18                     | +0        |
|  138 | 4.6       | CHL GlobColour 2005-09 -> 2015-19 (%)                                               | −20                     | -20                     | -15                     | +4.87     |
|  139 | 4.6       | r(log) CHL GlobColour vs MODIS                                                      | 0.986                   | 0.986                   | 0.982                   | -0.00353  |
|  140 | 4.6       | diferencia GC−MODIS: escalón en 2012-05 (log10)                                     | −0.005                  | -0.005                  | +0.013                  | +0.0174   |
|  141 | 4.6       | diferencia GC−MODIS: IC95 2012-05                                                   | −0.014 a 0.004          | -0.014 a 0.004          | 0.005 a 0.020           | distinto  |
|  142 | 4.6       | diferencia GC−MODIS: p 2012-05                                                      | 0.29                    | 0.291                   | 0.001                   | -0.29     |
|  143 | 4.6       | diferencia GC−MODIS: escalón en 2016-05 (log10)                                     | −0.011                  | -0.011                  | +0.012                  | +0.0222   |
|  144 | 4.6       | diferencia GC−MODIS: p permutación 2016-05                                          | 0.004                   | 0.004                   | 0.002                   | -0.002    |
|  145 | 4.6       | diatomeas de Hirata con MODIS 2005-09 -> 2015-19 (%)                                | −23                     | -23                     | -23                     | +0        |
|  146 | 4.6       | diatomeas de Hirata con GlobColour 2005-09 -> 2015-19 (%)                           | −26                     | -26                     | -20                     | +5.93     |
|  147 | 4.6       | diatomeas PFT GlobColour 2005-09 -> 2015-19 (%)                                     | −59                     | -59                     | -44                     | +14.8     |
|  148 | 4.6       | cobertura de CHL: media (%)                                                         | 74.8                    | 74.8                    | 75.0                    | +0.146    |
|  149 | 4.6       | cobertura de CHL: tendencia (pp por década)                                         | +8.5                    | +8.5                    | +8.8                    | +0.344    |
|  150 | 4.6       | cobertura de CHL: escalón 2012-05 (pp)                                              | +8.4                    | +8.4                    | +8.7                    | +0.256    |
|  151 | 4.6       | cobertura de CHL: escalón 2016-05 (pp)                                              | +12.5                   | +12.5                   | +12.8                   | +0.237    |
|  152 | 4.6       | cobertura de diatomeas: media (%)                                                   | 45.9                    | 45.9                    | 45.9                    | -0.00584  |
|  153 | 4.6       | cobertura de diatomeas: p de la tendencia                                           | 0.15                    | 0.15                    | 0.15                    | +0.00065  |
|  154 | 4.6       | cobertura de diatomeas en la Entrada, verano (%)                                    | 28.5                    | 28.5                    | 28.5                    | +0        |
|  155 | 4.6       | cobertura de diatomeas en la Entrada, invierno (%)                                  | 44.7                    | 44.7                    | 44.6                    | -0.0158   |
|  156 | 4.6       | descenso con >=5 días válidos (%)                                                   | −58.6                   | -58.6                   | -43.4                   | +15.2     |
|  157 | 4.6       | descenso ponderando por días válidos (%)                                            | −57.8                   | -57.8                   | -42.0                   | +15.8     |
|  158 | 4.6       | descenso con el L4 (mensual; el texto dice gap-free) (%)                            | −57.6                   | -57.6                   | -31.1                   | +26.5     |
|  159 | 4.6       | fechas de Pettitt de las variantes (mín–máx)                                        | Aug–Nov 2012            | 2012-10 – 2012-11       | 2012-02 – 2012-04       | distinto  |
|  160 | 4.6       | TSM 2013-24 menos 2003-11 (°C)                                                      | +0.38                   | +0.38                   | +0.38                   | +0        |
|  161 | 4.6       | TSM: p / q                                                                          | 0.028 / 0.09            | 0.028 / 0.09            | 0.028 / 0.10            | distinto  |
|  162 | 4.6       | días de ola de calor marina (por mes)                                               | +3.7                    | +3.7                    | +3.7                    | +0        |
|  163 | 4.6       | regresión: efecto de la TSM en el polígono (log10 por DE)                           | −0.083                  | -0.083                  | -0.074                  | +0.00932  |
|  164 | 4.6       | regresión: q de la TSM en el polígono                                               | <0.001                  | 3.3e-06                 | 2.3e-08                 | -3.31e-06 |
|  165 | 4.6       | regresión: R² en el polígono                                                        | 0.12                    | 0.12                    | 0.19                    | +0.0744   |
|  166 | 4.6       | regresión: R² por región (rango)                                                    | 0.03–0.29               | 0.03–0.29               | 0.06–0.34               | distinto  |
|  167 | 4.6       | regresión: regiones donde la TSM no es significativa (q>=0.05)                      | Grandes Islas           | Grandes Islas           | ninguna                 | distinto  |
|  168 | 4.6       | regresión: surgencia, q mínimo                                                      | ≥0.29                   | 0.29                    | 0.08                    | -0.212    |
|  169 | 4.6       | correlación desfasada TSM: Golfo sur / Entrada (r)                                  | −0.53 / −0.52           | -0.53 / -0.52           | -0.56 / -0.54           | distinto  |
|  170 | 4.6       | correlación desfasada días de ola de calor: Golfo sur / Entrada (r)                 | −0.34 / −0.23           | -0.34 / -0.23           | -0.38 / -0.27           | distinto  |
|  171 | 4.6       | correlación desfasada días de ola de calor: q máximo de las dos                     | ≤0.027                  | 0.027                   | 0.008                   | -0.0183   |
|  172 | 4.6       | descenso de diatomeas con la máscara a_sin_AltoGolfo (%)                            | −60                     | -60                     | -47                     | +13.1     |
|  173 | 4.6       | descenso de diatomeas con la máscara b_prof_ge50m (%)                               | −53                     | -53                     | -38                     | +15.4     |
|  174 | 4.6       | descenso de diatomeas con la máscara c_dist_ge10km (%)                              | −52                     | -52                     | -36                     | +16.2     |
|  175 | 4.6       | descenso de diatomeas con la máscara d_prof_ge50m_y_dist_ge10km (%)                 | −49                     | -49                     | -32                     | +16.6     |
|  176 | 4.6       | fechas de Pettitt con las máscaras (mín–máx)                                        | Jul–Nov 2012            | 2012-08 – 2012-11       | 2009-05 – 2018-04       | distinto  |
|  177 | 4.6       | GREEN 2002-11 con las máscaras b-d (% ponderado, rango)                             | 35                      | 35–36                   | 35–36                   | igual     |
|  178 | 4.6       | GREEN 2017-24 con las máscaras b-d (% ponderado, rango)                             | 32–38                   | 32–38                   | 34–34                   | distinto  |
|  179 | 4.6       | GREEN en el polígono completo: 2002-11 -> 2017-24 (% ponderado)                     | 34 -> 56                | 34 -> 56                | 34 -> 34                | distinto  |
|  180 | 4.6       | Toda-Yamamoto: p mínimo                                                             | ≥0.13                   | 0.13                    | 0.10                    | -0.0223   |
|  181 | 4.6       | Toda-Yamamoto: q mínimo                                                             | ≥0.80                   | 0.80                    | 0.99                    | +0.187    |
|  182 | 4.6       | PDO de baja frecuencia: |r| máximo de diatomeas                                     | ≤0.19                   | 0.19                    | 0.45                    | +0.261    |
|  183 | 4.6       | PDO: r de HAPTO, DINO y GREEN (rango)                                               | −0.64 a −0.78           | -0.64 a -0.78           | -0.29 a -0.60           | distinto  |
|  184 | 4.6       | PDO: q mínimo                                                                       | ≥0.26                   | 0.26                    | 0.57                    | +0.307    |
|  185 | 4.6       | media balanceada de diatomeas del primer quinquenio PFT (mg m-3)                    | 0.163 (en vez de 0.154) | 0.163 (en vez de 0.154) | 0.163 (en vez de 0.154) | igual     |
|  186 | 4.6       | diatomeas 2003-07 -> 2013-17 (%)                                                    | −61                     | -61                     | -55                     | +6.09     |
|  187 | 4.6       | diatomeas 2008-12 -> 2018-22 (%)                                                    | −49                     | -49                     | -22                     | +27.1     |
|  188 | 4.6       | tres escalones: 2012-11 (log10)                                                     | −0.26                   | -0.26                   | -0.26                   | +0.00483  |
|  189 | 4.6       | tres escalones: 2016-05 (log10)                                                     | −0.35                   | -0.35                   | -0.03                   | +0.316    |
|  190 | 4.6       | tres escalones: 2018-05 (log10)                                                     | +0.31                   | +0.31                   | +0.23                   | -0.0797   |
|  191 | 4.6       | cobertura de diatomeas: escalón 2016-05 (pp)                                        | −12.2                   | -12.2                   | -12.3                   | -0.0666   |
|  192 | 4.6       | cobertura de diatomeas: escalón 2018-05 (pp)                                        | +25.3                   | +25.3                   | +25.4                   | +0.0651   |
|  193 | 4.6       | diferencia GC−MODIS en los tres escalones: |delta| máx. (log10)                     | ≤0.01                   | 0.010                   | 0.010                   | +2.55e-05 |
|  194 | 4.6       | nivel desde 2018-05 frente a antes de 2012-11, polígono (% menor)                   | 50                      | 50                      | 13                      | -36.9     |
|  195 | 4.6       | IC95 (% menor)                                                                      | 43 a 57                 | 43 a 57                 | 2 a 23                  | distinto  |
|  196 | 4.6       | nivel desde 2018-05 frente a antes de 2012-11, máscara d (% menor)                  | 31                      | 31                      | -15                     | -46.7     |
|  197 | 4.6       | diatomeas 2015-19 -> 2020-24, polígono (%)                                          | +28                     | +28                     | +42                     | +13.9     |
|  198 | 4.6       | sin jun-2016..may-2018 (%)                                                          | +1                      | +1                      | +30                     | +28.7     |
|  199 | 4.6       | diatomeas 2015-19 -> 2020-24, aguas profundas (%)                                   | +36                     | +36                     | +53                     | +17.3     |
|  200 | 4.6       | sin jun-2016..may-2018 (%)                                                          | +8                      | +8                      | +41                     | +33.1     |
|  201 | 4.6       | composición de diatomeas 2018-06..2024 (% ponderado)                                | 10.7                    | 10.7                    | 27.0                    | +16.3     |
|  202 | 4.6       | composición de diatomeas 2017-2024 (% ponderado)                                    | 10.1                    | 10.1                    | 26.1                    | +16       |
|  203 | 4.6       | escalón de GREEN en 2016-05 en el modelo de tres escalones (factor)                 | 2.7                     | 2.7                     | 1.1                     | -1.58     |

---

## 3. Afirmaciones del manuscrito

Los números # remiten al registro de la sección 2.

### 3.1 Ya no se sostienen

| Afirmación del manuscrito | Evidencia con 202611 |
|---|---|
| La contribución de las diatomeas cayó de 24.6 % (2002-2011) a 8.7 % (2017-2024), con un patrón presente en las cinco regiones (resumen, 4.1, 5.1). | Pasa de 24.6 a **23.8 %** (#5, #18). Ponderada por biomasa, de 28.1 a 26.1 % (#202). En las regiones, la proporción de 2020-24 es 17–35 % frente a 19–39 % en 2005-09. En el Alto Golfo sube (+7 %) y en la Entrada baja 10 % (#31–#52). **No hay cambio de composición.** |
| Las verdes pasaron de 33.9 a 57.1 % y el picofitoplancton de 48.1 a 64.2 %; las verdes aumentaron de 0.154 a 0.412 mg m⁻³ (4.1, 4.3, 5.1). | Verdes 33.9 → 34.8 % y PICO 48.1 → 46.0 % (#19–#20, #27–#28). Verdes en 2020-24: **0.146** mg m⁻³ (#106). El escalón de mayo de 2016 desaparece: el factor en el modelo de tres escalones es **1.1** (#203). |
| Prochlorococcus tiene una discontinuidad instrumental en abril de 2016 (cociente 0.51 → 7.43; factor 11.8; supera a los procariotas todos los meses desde 2017) (resumen, 4.1). | El cociente queda en **0.51 → 0.52**, Prochlorococcus nunca supera a los procariotas y el Pettitt cae en 2007-02 con un factor de 0.85 (#53–#58). GLOPHYTS corrigió el artefacto. La exclusión de Prochlorococcus deja de estar justificada por ese motivo; Prochlorococcus sigue siendo un subconjunto de los procariotas. |
| Las verdes tienen una tendencia negativa antes del escalón (−33 % por década) (4.1, 5.1). | Antes del escalón detectado (2012-02) la pendiente es nula: −1 % por década (#69–#70). La afirmación dependía del escalón de 2016. |
| El punto de cambio de la proporción de diatomeas está entre diciembre de 2015 y mayo de 2016 (4.1). | Cae en 2009-05, con un factor de 0.86 (#72). |
| El nivel de diatomeas después de mayo de 2018 es 50 % menor que antes de noviembre de 2012 (IC 43–57 %), y 31 % menor en aguas profundas (4.6). | **13 %** menor (IC 2–23 %) en el polígono y **15 % mayor** con la máscara de ≥50 m y ≥10 km (#194–#196). |
| La diferencia log10(GlobColour) − log10(MODIS) no tiene escalón en mayo de 2012 (fin de MERIS); este es el argumento de que el quiebre no es un artefacto del producto multisensor (4.6, 5.1). | Escalón de **+0.013** (IC 0.005–0.020; p = 0.001) en 2012-05 y de +0.012 en 2016-05 (#140–#144). La nueva LUT de OC5 para MODIS reabre esa prueba. En 202611, la CHL multisensor sube 3 % respecto de MODIS al terminar MERIS. El signo es contrario al descenso, así que no lo produce. |
| La recuperación entre 2015-19 y 2020-24 desaparece al excluir junio de 2016 a mayo de 2018 (+28 % → +1 %) (4.6). | Pasa de +42 % a **+30 %** (#197–#200). La recuperación no se debe al mínimo de 2016-2018 (ver 4.e). |
| El mínimo de la tendencia STL es de 0.046 mg m⁻³ en septiembre de 2017 (4.3). | **0.058** mg m⁻³ en **octubre de 2016** (#83–#84). |
| El HMM pasó de un régimen alto en el 54 % de los meses (2002-2011) al 19 % (2016-2024), con el último mes alto en febrero de 2016 (4.3). | 54 → 33 → **42 %**, con meses altos en todos los inviernos desde 2018 (#91–#95; Fig. 6a). El régimen alto vuelve tras 2018. Esa vuelta coincide con el artefacto de 2018 (ver 4.b). |

### 3.2 Cambian de magnitud, pero se mantienen

| Afirmación del manuscrito | Evidencia con 202611 |
|---|---|
| La biomasa de diatomeas descendió de forma abrupta a finales de 2012 (punto de cambio en noviembre de 2012). | Sigue siendo abrupta, pero ocurre **antes**: Pettitt en 2012-04 y escalón en 2012-03 con factor de 0.68 (#1, #73, #96–#97). Con el escalón de 2018 controlado, el escalón queda en 2012-07 (IC de perfil 2012-04..2012-08) con factor de 0.54. Con las series de un sensor, en 2012-08..2012-11 (sección 4.a). |
| La media de diatomeas cayó 59 % entre 2005-09 y 2015-19. | **−44 %** en el polígono y −32 % con la máscara de ≥50 m y ≥10 km (#2, #103, #175). Con el escalón de 2018 corregido, −52 % y −44 % (sección 4.c). |
| La amplitud del ciclo estacional disminuyó 48 %. | **−37 %**: de 0.255 a 0.162 mg m⁻³ (#3, #86–#87). |
| El descenso persiste con ≥5 días válidos (−58.6 %), ponderando por días (−57.8 %) y con el L4 (−57.6 %). | **−43.4 %**, **−42.0 %** y **−31.1 %**, con Pettitt en 2012-02..2012-04 (#156–#159). |
| El descenso persiste al excluir aguas someras y costeras: −60, −53, −52 y −49 %. | **−47, −38, −36 y −32 %** (#172–#175). Con la máscara de ≥50 m y ≥10 km sin control del escalón de 2018, el Pettitt cae en **2018-04** porque domina el artefacto (#176). |
| La CHL total tuvo su mínimo en 2015-19 (−20 % respecto de 2005-09) y el quiebre en noviembre de 2012. | Cinco medias de quinquenio entre 0.85 y 1.04 mg m⁻³, todas menores que antes. El mínimo sigue en 2015-19 con **−15 %**. El quiebre sigue en noviembre de 2012 con factor de 0.91 y p = 0.032 (#74–#80, #135–#138). |
| Las diatomeas de Hirata confirman la fecha del quiebre con un descenso menor (−23 % con MODIS y −26 % con GlobColour). | −23 % y **−20 %** (#145–#146). La brecha con el producto PFT se reduce de −59 frente a −23/−26 a **−44 frente a −20/−23**. |
| El descenso fue significativo en el 25 % de los píxeles (Fig. 5b). | **40 %** de los píxeles (#104). |
| La TSM tiene un efecto negativo sobre las diatomeas (−0.083 log10 por DE; R² = 0.12; no significativo en Grandes Islas). | −0.074 log10 por DE con R² = 0.19, significativo en **todas** las regiones (R² 0.06–0.34). La surgencia sigue sin ser significativa: q mínimo de 0.08 (#163–#168). |

### 3.3 Se sostienen

| Afirmación del manuscrito | Evidencia con 202611 |
|---|---|
| No hay causalidad de Granger robusta con ENSO ni con la PDO. | En la familia A, el q mínimo es 0.35; ninguna de las 90 pruebas de sensibilidad tiene q < 0.05 (#111–#117). Toda-Yamamoto: q ≥ 0.99 (#181). |
| No hay efecto robusto de las fases ENSO. | Hay 70 meses El Niño, 134 neutros y 66 La Niña. Ningún grupo tiene anomalías significativas. La CHL en El Niño está 8.8 % por debajo (q = 0.31). Con la fase adelantada 3 meses, la CHL en La Niña sube 18.0 % (q = **0.016**, antes 0.048), el mismo resultado marginal de antes (#118–#123). |
| La correlación de las diatomeas con la PDO de baja frecuencia es débil y no significativa. | El \|r\| máximo sube de 0.19 a **0.45**, pero sigue sin ser significativo: q mínimo de 0.57 entre todos los grupos (#182–#184). Las correlaciones de las haptofitas, los dinoflagelados y las verdes bajan de −0.64/−0.78 a −0.29/−0.60. |
| El eDNA no permite validar las estimaciones satelitales: ninguna relación es significativa, y el grupo dominante nunca coincide entre eDNA y satélite. | Las relaciones siguen sin ser significativas: q mínimo de 0.52 en la serie plurianual y **0.07** en el crucero de 2016, este por las haptofitas, con Spearman (#125–#126). El grupo dominante nunca coincide (#131). τ mediano: −0.44 y −0.33 (antes −0.33 y 0.00) (#128–#130). **Cambia el orden de dominancia satelital:** ahora dominan las verdes (24 de 36 muestras) y no las haptofitas (antes 27 de 36). La frase «haptophytes and green algae dominated satellite chlorophyll (0.32–0.35 each)» pasa a 0.26–0.38. Las cifras que solo usan eDNA no cambian: detecciones, 72 % de dinoflagelados, estratos y Kruskal-Wallis. |
| La cobertura de datos válidos aumenta con escalones en 2012 y 2016, y la de diatomeas cae alrededor de 2016-2018 con un salto en 2018. | Las cifras son prácticamente idénticas: CHL 75.0 %, +8.8 pp por década, escalones de +8.7 y +12.8 pp; diatomeas 45.9 %, con escalones de −12.3 y +25.4 pp (#148–#155, #191–#192). |
| La TSM aumentó 0.38 °C y los días de ola de calor marina 3.7 días por mes. | Son las mismas covariables: +0.38 °C (q = 0.10) y +3.7 días (#160–#162). |
| El quiebre de 2012 aparece en la CHL de MODIS-Aqua. | Pettitt en 2012-11 en MODIS y en GlobColour, con r = 0.982 (#132–#139). |

---

## 4. Resultados del paso 3 (análisis nuevos)

**Script.** `manuscript/v202611/03_analisis_nuevos.py`; tablas en `~/datos_v202611/paso3/tablas/P3*.csv`.

**Series de un solo sensor.** Modelos dnn y glm+TSM entrenados con el L3 como maestro; MODIS hasta 2021 y VIIRS desde 2022. Proceden de `scripts/ms_02_single_sensor_series.py` del repositorio GoC-PFT-harmonization.

**Dominios.** El polígono de 13,928 píxeles y la máscara d (profundidad ≥ 50 m y distancia ≥ 10 km de la costa; 10,033 píxeles).

### a. Fecha y forma del descenso

El modelo es log10(DIATO) = efectos de mes + forma(t), ajustado entre 2002-07 y 2024-12. Se comparan dos formas:
- **escalón:** cambio abrupto en una fecha libre;
- **rampa:** descenso lineal con inicio y fin libres.

Cada forma se ajusta con y sin un escalón de estorbo en 2018-05. Intervalos de la fecha:
- **perfil:** fechas con 2ΔlogL ≤ 3.84;
- **bootstrap:** 500 réplicas por bloques móviles de 12 meses.

Tabla: `P3a_escalon_vs_rampa.csv`; figura: `P3a_escalon_vs_rampa.png`.

| Serie | Dominio | Escalón: fecha (IC de perfil) | Factor | Rampa: inicio → fin | ΔAIC (rampa − escalón) | ΔBIC |
|---|---|---|---|---|---|---|
| L3 202611, con control de 2018 | polígono | **2012-07** (2012-04..2012-08) | 0.54 | 2011-12 → 2012-11 | −2.8 | +0.8 |
| L3 202611, con control de 2018 | máscara d | **2012-07** (2012-06..2012-11) | 0.61 | 2012-03 → 2012-11 | +1.3 | +4.9 |
| L3 202611, sin control | polígono | 2012-03 (2009-05..2012-08) | 0.68 | 2011-12 → 2012-07 | +1.1 | +4.7 |
| L3 202611, sin control | máscara d | **2018-04** (sube ×1.37) | — | — | +1.8 | +5.4 |
| L4 202611, con control de 2018 | polígono / máscara d | 2012-07 / 2012-08 | 0.59 / 0.66 | ≈ 2012 | −0.3 / +1.4 | +3.3 / +5.0 |
| dnn, un sensor | polígono / máscara d | 2012-08 (2012-06..2012-11) / 2012-10 | 0.76 / 0.70 | 2012-06 → 2012-11 | +1.1 / +1.6 | +4.7 / +5.2 |
| glm+TSM, un sensor | polígono / máscara d | 2012-11 (2012-07..2012-12) / 2012-11 | 0.82 / 0.79 | 2012-09 → 2012-11 | +2.1 / +2.4 | +5.7 / +6.0 |
| Hirata (MODIS / GC) | polígono | 2012-11 / 2012-11 | 0.86 / 0.89 | 2012-09 → 2012-11 | +2.3 | +5.9 |
| L3 versión anterior, con control de 2018 | polígono | 2015-12 | 0.30 | 2011-05 → 2017-02 | **−52.0** | −48.4 |

**Conclusiones:**
- **Forma.** El descenso es **abrupto**. BIC favorece el escalón en todas las series de 202611 y de un sensor. La rampa, cuando gana por AIC, dura de 5 a 11 meses dentro de 2011-12..2012-11.
- **Fecha más probable.** Entre **julio y noviembre de 2012**:
  - L3 202611 con el escalón de 2018 controlado: 2012-07 (IC de perfil 2012-04..2012-08 en el polígono; 2012-06..2012-11 con la máscara);
  - series de un sensor: 2012-08..2012-11 (IC 2012-06..2012-12).

  Los intervalos bootstrap son más anchos (2011-08..2012-10 para L3 202611 en el polígono) y siempre incluyen 2012.
- **Versión anterior.** El descenso «gradual 2011-2017» era producto del escalón de OLCI de 2016, que ya no existe.
- **Sin control del escalón de 2018.** En la máscara de aguas profundas, el artefacto de 2018 es el mayor cambio de nivel de la serie.

### b. El artefacto de 2018 en 202611

**L3 202611 − modelo.** Diferencia log10 desestacionalizada, escalón forzado con ventana de ±24 meses. El p está ajustado por autocorrelación (n efectiva) y por BH. Ejecutado con `scripts/l3_02_compare.py` (GoC-PFT); tablas en `~/datos_v202611/paso3/l3_menos_modelo/`.

| Dominio | Modelo / sensor | 2012-05 | 2016-05 | **2018-05** | Pettitt |
|---|---|---|---|---|---|
| Polígono del manuscrito | dnn / MODIS | −0.058 (p_adj 0.04) | +0.055 (0.34) | **+0.215 (0.010)**, n_ef ≈ 4 | 2017-06 (p_adj < 0.001) |
| Polígono del manuscrito | glm+TSM / MODIS | −0.081 (0.02) | +0.034 (0.43) | **+0.190 (0.010)**, n_ef ≈ 5 | 2017-07 (< 0.001) |
| Polígono del manuscrito | dnn / VIIRS | — | +0.015 (0.70) | **+0.170 (0.011)**, n_ef ≈ 4 | 2018-04 (< 0.001) |
| Polígono del manuscrito | glm+TSM / VIIRS | — | +0.022 (0.52) | **+0.165 (0.008)**, n_ef ≈ 5 | 2018-04 (< 0.001) |
| Golfo, aguas oceánicas | los cuatro | −0.04..−0.06 | +0.05..+0.09 (ns) | **+0.18..+0.22 (0.006–0.010)** | 2017-04..2018-04 |
| Franja costera de 10 km | los cuatro | −0.10..−0.15 | −0.08..−0.12 | **+0.10..+0.19 (0.003–0.03)** | 2011-06 / 2018-07 |

**Pruebas de homogeneidad del manuscrito** (escalón forzado con efectos de mes, NW con 12 rezagos y 500 permutaciones por bloques; Pettitt). Tabla `P3b_homogeneidad_2016_2018.csv`.

| Diatomeas | 2016-05, ventana de ±24 m | 2018-05, ventana de ±24 m | 2018-05, registro completo | Pettitt |
|---|---|---|---|---|
| 202611, polígono | −0.046 (p_NW 0.28) | **+0.196** (×1.57; p_NW < 0.001; q < 0.001; p_perm 0.26) | +0.030 (p 0.45) | 2012-04 |
| 202611, máscara d | +0.016 (p_NW 0.77) | **+0.223** (×1.67; p_NW < 0.001; p_perm **0.036**) | +0.137 (p_perm 0.002) | **2018-04** |
| Anterior, polígono | **−0.366** (×0.43; p < 0.001) | **+0.283** (×1.92; p < 0.001) | −0.170 | 2012-11 |
| CHL 202611, polígono | +0.026 (p_NW 0.17) | +0.017 (p_NW 0.30) | — | 2012-11 |

**Conclusiones:**
- **Escalón de 2018.** El salto de mayo de 2018, cuando entra Sentinel-3B, **persiste en 202611**: +0.17 a +0.22 log10 (×1.5–1.7) en el L3 respecto de los cuatro modelos de un sensor independientes del producto. Aparece con la misma magnitud en las pruebas propias de la serie (+0.20 en el polígono y +0.22 en aguas profundas). No aparece en la CHL (+0.017, ns).
- **Escalón de 2016.** GLOPHYTS **eliminó** el de 2016 (−0.37 → −0.05, ns) pero no el de 2018. El QUID solo documenta la corrección del quiebre del 2016-04-25.
- **Potencia de la permutación.** Con la ventana de ±24 meses, la permutación por bloques tiene poca potencia: p_perm de 0.26 en el polígono frente a 0.036 en la máscara, porque solo hay unos 4–5 meses efectivos por lado. La evidencia más fuerte de que es un artefacto es la diferencia con los modelos.

### c. Magnitud del cambio de las diatomeas con el artefacto de 2018 controlado

Tabla `P3ce_magnitud_y_recuperacion.csv`. «Corregido 2018» significa que los valores desde 2018-05 se dividen entre 10^δ, con δ estimado con 24 meses a cada lado y efectos de mes. Las medias balanceadas son iguales a las simples porque no hay meses faltantes.

| Serie | Dominio | 2005-09 → 2015-19 | 2008-11 → 2015-19 | 2005-09 → 2015-17 | 2005-09 → 2015-19, corregido 2018 |
|---|---|---|---|---|---|
| **L3 202611** | **polígono** | −44.4 % | −44.6 % | −54.5 % | **−52.4 %** (δ = 0.20) |
| L3 202611 | máscara d | −32.2 % | −36.2 % | −48.1 % | −43.5 % (δ = 0.22) |
| L4 202611 | polígono | −31.1 % | −33.1 % | −46.1 % | −42.4 % |
| L4 202611 | máscara d | −18.8 % | −25.0 % | −40.6 % | −33.7 % |
| dnn, un sensor | polígono / máscara d | −27.8 / −32.8 % | −28.4 / −32.5 % | −27.1 / −31.8 % | −26.4 / −32.0 % (δ ≈ 0) |
| glm+TSM, un sensor | polígono / máscara d | −24.6 / −26.8 % | −24.4 / −28.1 % | −25.2 / −27.7 % | −24.0 / −27.2 % |
| Hirata MODIS / GC (202611) | polígono | −23.3 / −20.0 % | −29.8 / −27.1 % | −27.0 / −24.4 % | −24.3 / −21.1 % |
| L3 anterior (manuscrito) | polígono / máscara d | −59.2 / −48.8 % | −59.4 / −51.8 % | −65.3 / −60.1 % | −67.0 / −59.9 % |

**Recomendación: −52 % en el polígono** (L3 202611, 2005-09 → 2015-19, con el escalón de mayo de 2018 corregido), con **−44 %** en aguas de ≥50 m y ≥10 km de la costa. Motivos:
1. El escalón de 2018 es instrumental. La sección 4.b lo muestra en la diferencia con los cuatro modelos de un sensor y no en la CHL. Sin corregirlo, los 20 meses de 2018-05..2019-12 inflan la media de 2015-19 y la estimación de −44 % se queda corta.
2. La corrección coincide con la ventana que evita el problema sin modelarlo: 2005-09 → 2015-17 da −54.5 %. En 202611 el periodo 2015-17 ya no tiene escalón en 2016 (sección 4.b).
3. Mantiene la comparación de quinquenios del manuscrito y su dominio.

**Cómo informarla.** Con el intervalo de algoritmo que ya usa la discusión: el descenso de la biomasa total de diatomeas, independiente de la composición y de las fusiones de sensores, es de **−20 a −33 %** (Hirata y las series de un sensor). El −52 % incluye además el cambio de composición inferido espectralmente por el producto. El −59 % del manuscrito estaba sobreestimado por el escalón de OLCI de 2016.

### d. ¿El 24.6 % del manuscrito se calculó sobre el rectángulo?

**No.** El 24.6 % y el 8.7 % salen del **polígono**. Son la *media de los porcentajes mensuales* de `poligono/serie_cuenca/composicion.json` («5 grupos media de % mensuales jul2002-2011» y «2017-2024»). En el rectángulo, la misma métrica da 28.0 % y 11.4 % (`poligono/comparacion/tablas.md`). No hace falta corregir el script.

Lo que sí debe corregirse es el **texto**, porque mezcla dos definiciones:
- el 44.1/20.4/18.8 % de 2002-2024 está *ponderado por biomasa*;
- el 24.6 → 8.7 % es la *media de porcentajes mensuales*.

Ponderado por biomasa, el cambio era de 28.1 a 10.1 %, y con 202611 es de 28.1 a 26.1 %. Conviene usar una sola definición en el resumen, los resultados y la discusión. Se recomienda la ponderada por biomasa, porque es la que define la sección 4.1.

### e. ¿Sigue existiendo la recuperación de 2020-2024?

| Serie | 2015-19 → 2020-24 | Sin jun-2016..may-2018 | Con el escalón de 2018 corregido |
|---|---|---|---|
| L3 202611, polígono / máscara d | +42.4 / +53.4 % | +29.7 / +40.7 % | **+5.8 / +10.2 %** |
| L4 202611, polígono / máscara d | +46.4 / +56.5 % | +33.9 / +45.2 % | +7.3 / +11.6 % |
| dnn, un sensor, polígono / máscara d | **+20.3 / +22.5 %** | +25.3 / +25.7 % | +26.3 / +26.2 % |
| glm+TSM, un sensor, polígono / máscara d | **+22.0 / +21.4 %** | +27.4 / +24.9 % | +24.4 / +19.7 % |
| Hirata MODIS / GC | +24.2 / +23.2 % | +31.0 / +30.6 % | +20.6 / +19.2 % |
| L3 anterior, polígono | +28.4 % | +1.0 % | −17.2 % |

- **Sí existe**, y **no desaparece con las series de un sensor**: +20 a +23 % en el polígono y en aguas profundas.
- **No depende de la unión de sensores en 2022:**
  - solo MODIS hasta 2024: +18 a +27 %;
  - solo VIIRS: +18 a +29 %;
  - MODIS 2015-19 frente a 2020-21, antes de VIIRS: +17 a +28 %.
- **En el L3 202611 su magnitud no es fiable.** El +42 % está inflado por el escalón de 2018. Con el escalón corregido baja a +6 % en el polígono y +10 % en aguas profundas. La corrección probablemente se excede, porque los modelos sin artefacto dan un +20 % que en parte también ocurre alrededor de 2018.
- **Lectura recomendada:** una recuperación parcial, de aproximadamente **+20 %**, entre 2015-19 y 2020-24. Esa recuperación compensa cerca de un tercio del descenso.

La recuperación ya no se explica por el mínimo de 2016-2018: excluyendo ese periodo sigue en +30 % (L3) y +25 % (un sensor). La conclusión de la sección 4.6 del manuscrito se invierte.

---

## 5. Figuras nuevas

Están en `manuscript/v202611/figuras/`, en esta rama. Se regeneraron con los mismos scripts y estilo; las versiones ES y TIFF están en las carpetas de salida.

| Figura | Archivo | Origen |
|---|---|---|
| Fig. 1, área de estudio | `figuras/Fig1_study_area.png` | `salidas/figuras_ingles/` |
| Fig. 2, composición relativa y cociente PROCHLO/PROKAR | `figuras/Fig2_relative_composition.png` | ídem |
| Fig. 3, composición regional | `figuras/Fig3_regional_composition.png` | ídem |
| Fig. 4, medias de quinquenio | `figuras/Fig4_five_year_means.png` y `Fig4_five_year_means_balanced_EN.png` | ídem y `revision/figuras/` |
| Fig. 5, mapas de diferencias (FDR por píxel) | `figuras/Fig5_difference_maps.png` y `Fig5_difference_maps_significance_EN.png` | ídem |
| Fig. 6, diatomeas: STL y HMM | `figuras/Fig6_diatoms_STL_HMM.png` | `salidas/figuras_ingles/` |
| Fig. S1, MODIS, GlobColour y Hirata | `figuras/FigS1_MODIS_GlobColour_Hirata_EN.png` | `revision/figuras/` |
| Fig. S2, cobertura y sensibilidad | `figuras/FigS2_cobertura_sensibilidad_EN.png` | ídem |
| Fig. S3, covariables ambientales | `figuras/FigS3_covariables_ambientales_EN.png` | ídem |
| Fig. S4, escalones de 2016 y 2018 | `figuras/FigS4_escalones_2016_2018_EN.png` | ídem |
| eDNA: mapa, estratos, composición eDNA frente a satélite, sensibilidad | `figuras/FigeDNA{1,2,3}_*_EN.png` y `FigSeDNA_sensitivity_EN.png` | `edna_run/entrega_edna/figuras/` |
| Paso 3a, escalón frente a rampa | `figuras/P3a_escalon_vs_rampa.png` | `paso3/figuras/` |
| Paso 3b, L3 202611 − modelo de un sensor | `figuras/P3b_L3_202611_menos_modelo.png` | `paso3/l3_menos_modelo/` |

---

## Anexo: cómo se rehízo y qué difiere del procedimiento original

- **Driver.** `manuscript/v202611/correr_v202611.sh` ejecuta la misma secuencia de comandos que la corrida del polígono de la versión vieja (`entrega_reanalisis/comandos.log`), la revisión mayor (tareas 1–8: scripts 01–10 en `manuscript/v202611/revision/`) y el emparejamiento eDNA-satélite (`manuscript/v202611/edna/`). Usa los mismos parámetros y semillas. Las rutas se toman de variables de entorno (`OPP_*`). El registro de la corrida está en `~/datos_v202611/logs/correr/comandos.log`.
- **Descargas:**
  - el L3 diario 202611 viene de los archivos originales (`00_descarga_l3_diario.py`), porque 202611 no tiene ARCO para el L3;
  - el L4 mensual y el gap-free, de `copernicusmarine.subset(dataset_version="202611")` (`01_descarga_l4.py`).
- **Cambios respecto de los scripts originales:**
  1. `10_escalon_2018.py`: la tolerancia de un control interno pasó de 1e-9 a 1e-6. Compara la misma cifra leída de dos CSV y la diferencia observada fue de 2.8e-9, por redondeo.
  2. `plot_pft_quinquennial_diff.py`: opción `--raw`; el valor por defecto no cambia.
  3. El archivo diario 202611 usa las mismas unidades de tiempo (días desde 1900-01-01) y el mismo calendario completo que el archivo viejo.
- **No se rehicieron:**
  - la comparación rectángulo frente a polígono (`comparar_rect_poligono.py`, `control_poligono.py`), porque no es un resultado del manuscrito;
  - los dos scripts que solo usan eDNA (`edna_estratos.py`, `edna_v2_fechas.py`), porque no dependen del satélite.

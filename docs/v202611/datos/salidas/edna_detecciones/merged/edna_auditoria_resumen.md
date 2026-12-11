# Auditoría eDNA — ADN_merged_data_20251001_161630.csv

Columnas usadas: `{'fecha': 'Date', 'filo': None, 'clase': 'Class', 'reino': None, 'zona': None, 'Shallow': None, 'Mid-water': None, 'Deep': None, 'Depth': None}`

Modo: SOLO DETECCIONES (sin totales, abundancia > 0)

## Cascada de filtros

```
                                                                       filtro  registros
                                                      0a. Filas en el archivo    1586113
       0b. Sin bloque de totales (no hay columna de ID de muestra: no aplica)    1586113
0c. Solo detecciones: NO APLICABLE, el archivo no tiene columna de abundancia    1586113
                                                  0. Registros en el análisis    1586113
                                                          1. Con fecha válida     162096
                                                   2. Fecha entre 2000 y 2024     162096
                             3. Asignados a un grupo de productores primarios      52596
                                     4. ... y en estrato superficial (1-26 m)          0
                                             5. ... y fuera de 'Pacífico Sur'          0
                    6. ... y en meses con PFT satelital (jul-2002 a dic-2024)          0
```

## Registros por zona y grupo

```
grupo             Clorofitas  Diatomeas  Dinoflagelados  Haptofitas  No productor primario     All
_zone                                                                                             
sin_columna_zona         116       2131           46312        4037                 109500  162096
All                      116       2131           46312        4037                 109500  162096
```

## Registros por capa y grupo

```
grupo     Clorofitas  Diatomeas  Dinoflagelados  Haptofitas  No productor primario     All
capa                                                                                      
sin capa         116       2131           46312        4037                 109500  162096
All              116       2131           46312        4037                 109500  162096
```

## Match-ups (n = número de año-mes con >=1 registro del grupo que coinciden con un mes satelital)

```
configuracion           grupo variable_satelital  registros  meses_con_registros  registros_PacificoSur  n_meses_match  meses_match_con_PacificoSur  pearson_r  pearson_p  spearman_rho  spearman_p
     original       Diatomeas         DIATO_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
     original  Dinoflagelados          DINO_mean      46312                   11                      0             11                            0    -0.2615     0.4374        0.0636      0.8525
     original      Clorofitas         GREEN_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
     original      Haptofitas         HAPTO_mean       4037                   11                      0             11                            0    -0.1740     0.6089        0.0545      0.8734
     original  Cianobacterias        PROKAR_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
     original Clorofila total           CHL_mean      52596                   11                      0             11                            0    -0.1756     0.6054        0.0091      0.9788
    corregida       Diatomeas         DIATO_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
    corregida  Dinoflagelados          DINO_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
    corregida      Clorofitas         GREEN_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
    corregida      Haptofitas         HAPTO_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
    corregida  Cianobacterias        PROKAR_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
    corregida Clorofila total           CHL_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
```

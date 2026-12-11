# Auditoría eDNA — taxonomy_corrected_edna.csv

Columnas usadas: `{'fecha': 'Collected date year', 'filo': 'phylum', 'clase': 'class', 'reino': 'kingdom', 'zona': 'ZONE', 'Shallow': 'Shallow (m)', 'Mid-water': 'Mid-water (m)', 'Deep': 'Deep (m)', 'Depth': None}`

Modo: SOLO DETECCIONES (sin totales, abundancia > 0)

## Cascada de filtros

```
                                                   filtro  registros
                                  0a. Filas en el archivo     190650
          0b. Sin bloque de totales ('Original_ID' vacío)     188325
                  0c. Solo detecciones ('Abundancia' > 0)      10626
                              0. Registros en el análisis      10626
                                      1. Con fecha válida      10626
                               2. Fecha entre 2000 y 2024      10626
         3. Asignados a un grupo de productores primarios       2228
                 4. ... y en estrato superficial (1-26 m)       1241
                         5. ... y fuera de 'Pacífico Sur'       1112
6. ... y en meses con PFT satelital (jul-2002 a dic-2024)       1112
```

## Registros por zona y grupo

```
grupo          Clorofitas  Dinoflagelados  Haptofitas  No productor primario    All
_zone                                                                              
CENTRAL                 2            1479          30                   5096   6607
NORTH                   2             285           7                   1874   2168
SOUTH                   0             142           5                    745    892
SOUTH PACIFIC           0             213           1                    281    495
TRANSICIÓN              1              57           4                    402    464
All                     5            2176          47                   8398  10626
```

## Registros por capa y grupo

```
grupo        Clorofitas  Dinoflagelados  Haptofitas  No productor primario    All
capa                                                                             
Intermedia            0             688           5                   2191   2884
Profunda              0             291           3                   1824   2118
Superficial           5            1197          39                   4383   5624
All                   5            2176          47                   8398  10626
```

## Match-ups (n = número de año-mes con >=1 registro del grupo que coinciden con un mes satelital)

```
configuracion           grupo variable_satelital  registros  meses_con_registros  registros_PacificoSur  n_meses_match  meses_match_con_PacificoSur  pearson_r  pearson_p  spearman_rho  spearman_p
     original       Diatomeas         DIATO_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
     original  Dinoflagelados          DINO_mean       2176                   15                    213             15                            1     0.0393     0.8895        0.0179      0.9496
     original      Clorofitas         GREEN_mean          5                    5                      0              5                            0        NaN        NaN           NaN         NaN
     original      Haptofitas         HAPTO_mean         47                   11                      1             11                            1     0.1203     0.7245        0.2705      0.4211
     original  Cianobacterias        PROKAR_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
     original Clorofila total           CHL_mean       2228                   15                    214             15                            1     0.1047     0.7105        0.1143      0.6851
    corregida       Diatomeas         DIATO_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
    corregida  Dinoflagelados          DINO_mean       1068                   14                      0             14                            0    -0.0873     0.7666       -0.2879      0.3182
    corregida      Clorofitas         GREEN_mean          5                    5                      0              5                            0        NaN        NaN           NaN         NaN
    corregida      Haptofitas         HAPTO_mean         39                    9                      0              9                            0     0.7404     0.0225        0.7065      0.0333
    corregida  Cianobacterias        PROKAR_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
    corregida Clorofila total           CHL_mean       1112                   14                      0             14                            0     0.0324     0.9124       -0.0857      0.7708
```

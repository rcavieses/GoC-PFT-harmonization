# Auditoría eDNA — taxonomy_corrected_edna.csv

Columnas usadas: `{'fecha': 'Collected date year', 'filo': 'phylum', 'clase': 'class', 'reino': 'kingdom', 'zona': 'ZONE', 'Shallow': 'Shallow (m)', 'Mid-water': 'Mid-water (m)', 'Deep': 'Deep (m)', 'Depth': None}`

Modo: todas las filas (original)

## Cascada de filtros

```
                                                   filtro  registros
                               0. Registros en el archivo     190650
                                      1. Con fecha válida     188325
                               2. Fecha entre 2000 y 2024     188325
         3. Asignados a un grupo de productores primarios      45198
                 4. ... y en estrato superficial (1-26 m)      21762
                         5. ... y fuera de 'Pacífico Sur'      20088
6. ... y en meses con PFT satelital (jul-2002 a dic-2024)      20088
```

## Registros por zona y grupo

```
grupo          Clorofitas  Dinoflagelados  Haptofitas  No productor primario     All
_zone                                                                               
CENTRAL                52           28444         520                  91884  120900
NORTH                  15            8205         150                  26505   34875
SOUTH                   6            3282          60                  10602   13950
SOUTH PACIFIC           6            3282          60                  10602   13950
TRANSICIÓN              2            1094          20                   3534    4650
All                    81           44307         810                 143127  188325
```

## Registros por capa y grupo

```
grupo        Clorofitas  Dinoflagelados  Haptofitas  No productor primario     All
capa                                                                              
Intermedia           24           13128         240                  42408   55800
Profunda             18            9846         180                  31806   41850
Superficial          39           21333         390                  68913   90675
All                  81           44307         810                 143127  188325
```

## Match-ups (n = número de año-mes con >=1 registro del grupo que coinciden con un mes satelital)

```
configuracion           grupo variable_satelital  registros  meses_con_registros  registros_PacificoSur  n_meses_match  meses_match_con_PacificoSur  pearson_r  pearson_p  spearman_rho  spearman_p
     original       Diatomeas         DIATO_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
     original  Dinoflagelados          DINO_mean      44307                   15                   3282             15                            1    -0.1191     0.6724       -0.0397      0.8881
     original      Clorofitas         GREEN_mean         81                   15                      6             15                            1    -0.1190     0.6727        0.0054      0.9847
     original      Haptofitas         HAPTO_mean        810                   15                     60             15                            1    -0.0339     0.9045       -0.0434      0.8780
     original  Cianobacterias        PROKAR_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
     original Clorofila total           CHL_mean      45198                   15                   3348             15                            1    -0.0736     0.7942        0.0253      0.9287
    corregida       Diatomeas         DIATO_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
    corregida  Dinoflagelados          DINO_mean      19692                   14                      0             14                            0    -0.2209     0.4478       -0.1859      0.5246
    corregida      Clorofitas         GREEN_mean         36                   14                      0             14                            0    -0.2338     0.4211       -0.2094      0.4724
    corregida      Haptofitas         HAPTO_mean        360                   14                      0             14                            0    -0.1238     0.6732       -0.2565      0.3761
    corregida  Cianobacterias        PROKAR_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
    corregida Clorofila total           CHL_mean      20088                   14                      0             14                            0    -0.1039     0.7237       -0.1106      0.7067
```

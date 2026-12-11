# Auditoría eDNA — taxonomy_corrected_edna_2.csv

Columnas usadas: `{'fecha': 'date', 'filo': 'phylum', 'clase': 'class', 'reino': 'kingdom', 'zona': None, 'Shallow': None, 'Mid-water': None, 'Deep': None, 'Depth': 'Depth'}`

Modo: todas las filas (original)

## Cascada de filtros

```
                                                   filtro  registros
                               0. Registros en el archivo      22594
                                      1. Con fecha válida      21210
                               2. Fecha entre 2000 y 2024      21159
         3. Asignados a un grupo de productores primarios       7243
                 4. ... y en estrato superficial (1-26 m)       7243
                         5. ... y fuera de 'Pacífico Sur'       7243
6. ... y en meses con PFT satelital (jul-2002 a dic-2024)       7243
```

## Registros por zona y grupo

```
grupo             Clorofitas  Diatomeas  Dinoflagelados  Haptofitas  No productor primario    All
_zone                                                                                            
sin_columna_zona        3485       1646            1662         450                  13916  21159
All                     3485       1646            1662         450                  13916  21159
```

## Registros por capa y grupo

```
grupo        Clorofitas  Diatomeas  Dinoflagelados  Haptofitas  No productor primario    All
capa                                                                                        
Superficial        3485       1646            1662         450                  13916  21159
All                3485       1646            1662         450                  13916  21159
```

## Match-ups (n = número de año-mes con >=1 registro del grupo que coinciden con un mes satelital)

```
configuracion           grupo variable_satelital  registros  meses_con_registros  registros_PacificoSur  n_meses_match  meses_match_con_PacificoSur  pearson_r  pearson_p  spearman_rho  spearman_p
     original       Diatomeas         DIATO_mean       1646                   11                      0             11                            0    -0.4257     0.1918       -0.2779      0.4080
     original  Dinoflagelados          DINO_mean       1662                   11                      0             11                            0    -0.2122     0.5310        0.1182      0.7293
     original      Clorofitas         GREEN_mean       3485                   11                      0             11                            0    -0.2512     0.4563        0.0000      1.0000
     original      Haptofitas         HAPTO_mean        443                   11                      0             11                            0    -0.2519     0.4548       -0.0091      0.9788
     original  Cianobacterias        PROKAR_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
     original Clorofila total           CHL_mean       7243                   11                      0             11                            0    -0.0538     0.8751        0.3364      0.3118
    corregida       Diatomeas         DIATO_mean       1646                   11                      0             11                            0    -0.4257     0.1918       -0.2779      0.4080
    corregida  Dinoflagelados          DINO_mean       1662                   11                      0             11                            0    -0.2122     0.5310        0.1182      0.7293
    corregida      Clorofitas         GREEN_mean       3485                   11                      0             11                            0    -0.2512     0.4563        0.0000      1.0000
    corregida      Haptofitas         HAPTO_mean        443                   11                      0             11                            0    -0.2519     0.4548       -0.0091      0.9788
    corregida  Cianobacterias        PROKAR_mean          0                    0                      0              0                            0        NaN        NaN           NaN         NaN
    corregida Clorofila total           CHL_mean       7243                   11                      0             11                            0    -0.0538     0.8751        0.3364      0.3118
```

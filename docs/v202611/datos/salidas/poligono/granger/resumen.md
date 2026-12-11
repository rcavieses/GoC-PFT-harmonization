# Granger revisado

Escalón de GREEN (log10): `{"pettitt_fecha": "2012-02-01", "pettitt_K": 14835, "pettitt_p": 1.876068107732898e-29, "escalon_fecha": "2012-02-01", "escalon_delta": -0.11688163738592883, "escalon_factor_10^delta": 0.764043987745757, "F": 241.53619127084377, "p_permutacion_bloques": 0.001996007984031936, "ventana_previa": "2002-07..2012-01"}`

## A. Principal: 5 grupos x 3 índices (BH sobre 15)

| familia             | grupo   | indice   |   n |   desfase_AIC |      F |      p |   q_BH |
|:--------------------|:--------|:---------|----:|--------------:|-------:|-------:|-------:|
| A_principal_5grupos | DINO    | NINO34   | 270 |             5 | 2.6561 | 0.0232 | 0.3478 |
| A_principal_5grupos | DINO    | MEI      | 270 |             5 | 2.2145 | 0.0534 | 0.3568 |
| A_principal_5grupos | PROKAR  | PDO      | 269 |             6 | 1.964  | 0.0714 | 0.3568 |
| A_principal_5grupos | DIATO   | NINO34   | 269 |             4 | 1.5561 | 0.1865 | 0.5596 |
| A_principal_5grupos | PROKAR  | NINO34   | 269 |             4 | 1.6752 | 0.1562 | 0.5596 |
| A_principal_5grupos | HAPTO   | PDO      | 269 |             6 | 1.3153 | 0.2507 | 0.5623 |
| A_principal_5grupos | PROKAR  | MEI      | 269 |             4 | 1.3213 | 0.2624 | 0.5623 |
| A_principal_5grupos | GREEN   | PDO      | 269 |             5 | 0.8859 | 0.4911 | 0.9207 |
| A_principal_5grupos | GREEN   | NINO34   | 269 |             4 | 0.5063 | 0.7311 | 0.9222 |
| A_principal_5grupos | DINO    | PDO      | 269 |             5 | 0.4442 | 0.8173 | 0.9222 |
| A_principal_5grupos | DIATO   | PDO      | 269 |             5 | 0.7075 | 0.6183 | 0.9222 |
| A_principal_5grupos | DIATO   | MEI      | 269 |             4 | 0.4079 | 0.8029 | 0.9222 |
| A_principal_5grupos | HAPTO   | MEI      | 269 |             5 | 0.3491 | 0.8826 | 0.9222 |
| A_principal_5grupos | HAPTO   | NINO34   | 269 |             5 | 0.283  | 0.9222 | 0.9222 |
| A_principal_5grupos | GREEN   | MEI      | 269 |             4 | 0.5141 | 0.7254 | 0.9222 |

Sensibilidad A, todos los desfases (90 pruebas, BH): 0 con q<0.05



## B. PROCHLO jul-2002..2016-03 (BH sobre 3)

| familia                 | grupo   | indice   |   n |   desfase_AIC |      F |      p |   q_BH |
|:------------------------|:--------|:---------|----:|--------------:|-------:|-------:|-------:|
| B_PROCHLO_hasta_2016-03 | PROCHLO | NINO34   | 164 |             6 | 2.0698 | 0.0602 | 0.1807 |
| B_PROCHLO_hasta_2016-03 | PROCHLO | PDO      | 164 |             6 | 1.2654 | 0.277  | 0.4154 |
| B_PROCHLO_hasta_2016-03 | PROCHLO | MEI      | 164 |             6 | 0.5119 | 0.7986 | 0.7986 |

B2 (variante de granger_robusto.py: índices desestacionalizados y probados en 2002-2024):

| familia                                    | grupo   | indice   |   n |   desfase_AIC |      F |      p |   q_BH |
|:-------------------------------------------|:--------|:---------|----:|--------------:|-------:|-------:|-------:|
| B2_PROCHLO_hasta_2016-03_indices_2002-2024 | PROCHLO | NINO34   | 164 |             6 | 2.0312 | 0.0651 | 0.1954 |
| B2_PROCHLO_hasta_2016-03_indices_2002-2024 | PROCHLO | PDO      | 164 |             6 | 1.2415 | 0.2886 | 0.4328 |
| B2_PROCHLO_hasta_2016-03_indices_2002-2024 | PROCHLO | MEI      | 164 |             6 | 0.5183 | 0.7937 | 0.7937 |

## C. Sensibilidad de GREEN al escalón

| familia                    | indice   | periodo          |   n |   desfase_AIC |      p |   q_BH |   q_BH_en_familia_15 | grupo_diferenciado   |
|:---------------------------|:---------|:-----------------|----:|--------------:|-------:|-------:|---------------------:|:---------------------|
| A_principal_5grupos        | NINO34   | 2002-07..2024-12 | 269 |             4 | 0.7311 | 0.9222 |               0.9222 | True                 |
| A_principal_5grupos        | PDO      | 2002-07..2024-12 | 269 |             5 | 0.4911 | 0.9207 |               0.9207 | True                 |
| A_principal_5grupos        | MEI      | 2002-07..2024-12 | 269 |             4 | 0.7254 | 0.9222 |               0.9222 | True                 |
| C1_GREEN_con_indicadora    | NINO34   | 2002-07..2024-12 | 270 |             4 | 0.5821 | 0.5821 |               0.8431 | False                |
| C1_GREEN_con_indicadora    | PDO      | 2002-07..2024-12 | 269 |             6 | 0.385  | 0.5774 |               0.6416 | False                |
| C1_GREEN_con_indicadora    | MEI      | 2002-07..2024-12 | 270 |             4 | 0.1757 | 0.5271 |               0.4664 | False                |
| C2_GREEN_antes_del_escalon | NINO34   | 2002-07..2012-01 | 114 |             4 | 0.6656 | 0.6656 |               0.9076 | True                 |
| C2_GREEN_antes_del_escalon | PDO      | 2002-07..2012-01 | 114 |             5 | 0.1186 | 0.3558 |               0.4447 | True                 |
| C2_GREEN_antes_del_escalon | MEI      | 2002-07..2012-01 | 114 |             4 | 0.2766 | 0.4148 |               0.4609 | True                 |

En la fila de la familia A, `q_BH` y `q_BH_en_familia_15` son la misma (BH sobre 15).


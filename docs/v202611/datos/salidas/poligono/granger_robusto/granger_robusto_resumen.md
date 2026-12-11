# Granger robusto (log10, desestacionalizado, ADF/KPSS, BH)

## Estacionariedad

| serie   |   ADF_p |   KPSS_p | estacionaria   | diferenciada   |   ADF_p_dif |   KPSS_p_dif |   estacionaria_dif |
|:--------|--------:|---------:|:---------------|:---------------|------------:|-------------:|-------------------:|
| NINO34  |  0      |   0.1    | True           | False          |    nan      |        nan   |                nan |
| PDO     |  0.1105 |   0.0243 | False          | True           |      0      |          0.1 |                  1 |
| MEI     |  0.0001 |   0.1    | True           | False          |    nan      |        nan   |                nan |
| DIATO   |  0.0223 |   0.01   | False          | True           |      0      |          0.1 |                  1 |
| DINO    |  0.0124 |   0.1    | True           | False          |    nan      |        nan   |                nan |
| GREEN   |  0.1085 |   0.01   | False          | True           |      0.0051 |          0.1 |                  1 |
| HAPTO   |  0.2139 |   0.01   | False          | True           |      0.0021 |          0.1 |                  1 |
| PROKAR  |  0.6802 |   0.01   | False          | True           |      0      |          0.1 |                  1 |
| PROCHLO |  0.1285 |   0.01   | False          | True           |      0      |          0.1 |                  1 |

## Principal: desfase por AIC, BH sobre pares

| grupo   | indice   |   n |   desfase_AIC |      p |   q_BH |
|:--------|:---------|----:|--------------:|-------:|-------:|
| DINO    | NINO34   | 270 |             5 | 0.0232 | 0.3202 |
| DINO    | MEI      | 270 |             5 | 0.0534 | 0.3202 |
| PROCHLO | NINO34   | 269 |             6 | 0.0529 | 0.3202 |
| PROKAR  | PDO      | 269 |             6 | 0.0714 | 0.3211 |
| DIATO   | NINO34   | 269 |             4 | 0.1865 | 0.5596 |
| PROKAR  | NINO34   | 269 |             4 | 0.1562 | 0.5596 |
| HAPTO   | PDO      | 269 |             6 | 0.2507 | 0.5904 |
| PROKAR  | MEI      | 269 |             4 | 0.2624 | 0.5904 |
| GREEN   | PDO      | 269 |             5 | 0.4911 | 0.8839 |
| PROCHLO | PDO      | 269 |             6 | 0.4853 | 0.8839 |
| DIATO   | PDO      | 269 |             5 | 0.6183 | 0.9222 |
| DINO    | PDO      | 269 |             5 | 0.8173 | 0.9222 |
| GREEN   | NINO34   | 269 |             4 | 0.7311 | 0.9222 |
| HAPTO   | MEI      | 269 |             5 | 0.8826 | 0.9222 |
| GREEN   | MEI      | 269 |             4 | 0.7254 | 0.9222 |
| DIATO   | MEI      | 269 |             4 | 0.8029 | 0.9222 |
| HAPTO   | NINO34   | 269 |             5 | 0.9222 | 0.9222 |
| PROCHLO | MEI      | 269 |             6 | 0.8355 | 0.9222 |

## Sensibilidad: todos los desfases 1-6, BH sobre la familia completa (108 pruebas); significativos q<0.05

Ninguno.

## PROCHLO solo hasta mar-2016

| grupo                | indice   |   n |   desfase_AIC |      p |   q_BH |
|:---------------------|:---------|----:|--------------:|-------:|-------:|
| PROCHLO_hasta2016-03 | NINO34   | 164 |             6 | 0.0651 | 0.1954 |
| PROCHLO_hasta2016-03 | PDO      | 164 |             6 | 0.2886 | 0.4328 |
| PROCHLO_hasta2016-03 | MEI      | 164 |             6 | 0.7937 | 0.7937 |

# Reporte de resultados — Track A: PFT de un solo sensor para el Golfo de California

Para: el agente que redacta el artículo. Reúne métodos, cifras, figuras y advertencias del
Track A con MODIS-Aqua. Todas las cifras salen de los archivos listados en §9.
Versión del 9 de diciembre de 2026 (reemplaza la anterior). Cambios respecto a la versión previa:
- la prueba de saltos se hace sobre la **diferencia GlobColour − modelo**;
- el glm y el rf se comparan **también con SST**;
- el análisis se restringe al **Golfo** y se separa en **costa y océano**;
- la simulación se extiende hasta **diciembre de 2025**.

La réplica con VIIRS-SNPP está terminada (**Anexo A**). VIIRS confirma la divergencia de 2018 con un segundo sensor.

---

## 1. Figura principal

**`C:\datos\goc-pft\results\eof_modisa_2012-05_2015-04\fig_main_results_golfo_total.png`**
(300 dpi), con versión vectorial **`fig_main_results_golfo_total.pdf`** en la misma carpeta.
La genera `scripts/fig_main_results.py --domain golfo_total`. La misma figura para otros
dominios: `fig_main_results_<dominio>.png`.

Propuesta de pie de figura:

> **Figura X.** Serie de PFT de un solo sensor (red neuronal profunda con reflectancia y SST de
> MODIS-Aqua) comparada con GlobColour en el Golfo de California (cerrado en la línea Cabo San
> Lucas – Cabo Corrientes), mayo de 2014 – diciembre de 2025.
> (a) Diatomeas y (b) procariotas: media regional de log10 de la clorofila-a del grupo (mg m⁻³).
> Negro: GlobColour (producto *merged* hasta abril de 2016; PFT de OLCI después). Azul: modelo de
> un solo sensor, con ±1 desviación estándar calibrada del píxel mediano. Líneas discontinuas:
> mayo de 2016 (GlobColour pasa a PFT de OLCI) y mayo de 2018. Línea naranja: punto de cambio de
> Pettitt de la diferencia GlobColour − modelo (desestacionalizada).
> (c, d) Salto de la diferencia GlobColour − modelo en mayo de 2016 y mayo de 2018: media de los
> 24 meses posteriores menos la de los 24 anteriores, sobre la serie desestacionalizada, en log10.
> Barras: intervalo del 95 % con el error estándar corregido por autocorrelación. Símbolo
> relleno: p ajustada < 0,05. *: grupo provisional (§7).

Mensaje de la figura:
- La variabilidad natural común a GlobColour y al modelo se cancela en la diferencia.
- En **mayo de 2016** la diferencia no muestra saltos significativos en la media del Golfo para
  diatomeas, microplancton, dinoflagelados, verdes, haptofitas y picoplancton.
- Desde **inicios de 2018** GlobColour se separa del modelo de forma persistente en tres grupos,
  con los dos sensores (MODIS / VIIRS-SNPP; Pettitt entre diciembre de 2017 y abril de 2018):
  - diatomeas: +0,22 / +0,18 log10 (≈ +66 % / +51 %);
  - microplancton: +0,19 / +0,15;
  - dinoflagelados: +0,12 / +0,10.
- **Verdes y haptofitas dependen del sensor:** con MODIS saltan +0,06 y +0,04 en 2018, pero con
  VIIRS solo +0,014 y +0,017 y Pettitt no cae en 2018 (2023-01 y 2018-09, n.s.). No se cuentan
  entre las divergencias firmes de 2018.

Figuras complementarias:
- `<dominio>\fig_compare_<PFT>.png`: series de GlobColour y de los cinco modelos, y la
  diferencia con la fecha de Pettitt, para cada dominio.
- `C:\datos\goc-pft\results\diag\mask_check.png`: dominios sobre la clorofila media; sirve como
  figura de área de estudio o de material suplementario.
- `fig_transfer_scatter.png` y `fig_learning_curve.png`: validación.

---

## 2. Planteamiento

- **Problema:** los PFT de Copernicus-GlobColour cambian de fuente en mayo de 2016. Hasta abril
  de 2016 vienen del producto *merged* multisensor; desde mayo de 2016, de OLCI (Sentinel-3A, y
  desde 2018 también Sentinel-3B). Xi et al. (2025) muestran que los PFT de OLCI y los del
  *merged* no son consistentes entre sí y proponen una corrección. La inconsistencia está
  documentada; la pregunta aquí es cómo se manifiesta en el Golfo de California.
- **Sin HPLC in situ en el Golfo:** el "maestro" es el propio producto *merged* en el periodo en
  que solo lo forman MODIS-Aqua y VIIRS (mayo de 2012 – abril de 2016).
- **Idea:** aprender la relación entre la reflectancia (y la SST) de un solo sensor, que
  continúa sin cambios después de 2016, y los PFT del *merged*, y aplicarla a todo el periodo.
  El resultado es una serie consistente con el *merged* que no cambia de sensor ni de algoritmo
  en 2016.
- Adaptación regional de Xi et al. (2020): EOF de la reflectancia más un GLM paso a paso.
  Se compara con dos modelos de aprendizaje automático.

### Circularidad: qué mide el R²

El maestro (GlobColour *merged*) también se calcula a partir de la reflectancia y, en su versión
operativa, de la SST. Por eso el R² de §5 mide la **fidelidad con que un sensor único reproduce
el algoritmo de GlobColour**, no la exactitud ecológica de los PFT. Una buena transferencia
significa que la serie del modelo es intercambiable con el *merged*; no la valida frente a
mediciones in situ. Los saltos de §6 se interpretan con esa misma lógica: indican cuándo
GlobColour deja de comportarse como el *merged*, no cuál de los dos es correcto.

---

## 3. Datos y dominios

| Elemento | Detalle |
|---|---|
| Caja | 20,0–32,0° N, 115,5–104,5° W; malla de 288 × 264 píxeles de 4 km |
| Maestro | CMEMS `cmems_obs-oc_glo_bgc-plankton_my_l4-multi-4km_P1M` (GlobColour, mensual, 4 km): DIATO, DINO, HAPTO, GREEN, PROKAR, PROCHLO, MICRO, NANO, PICO; disponible hasta 2025-12 |
| Reflectancia | NASA OB.DAAC MODIS-Aqua L3m mensual 4 km (`MODISA_L3m_RRS`), 9 bandas (412–678 nm), 2012-05 → 2025-12 |
| SST | MODIS-Aqua L3m mensual 4 km, SST diurna de 11 µm (`MODISA_L3m_SST`), misma pasada; huecos rellenados con la media de los vecinos |
| Entrenamiento | 2012-05 → 2015-04 (36 meses), 1.380.132 píxeles-mes |
| Prueba independiente | 2015-05 → 2016-04 (12 meses, maestro todavía *merged*), 439.104 píxeles-mes |
| Simulación | 2014-05 → 2025-12 (140 meses), 5.370.377 píxeles-mes |

**Dominios de comparación** (todos sobre la tierra del propio producto: píxeles sin dato en
todos los meses del *merged*):

| Dominio | Definición | Píxeles |
|---|---|---|
| caja_completa | toda el agua de la caja (incluye Pacífico) | 37.221 |
| golfo_total | dentro del polígono `data/masks/golfo_california.geojson` | 13.484 |
| golfo_costa | golfo_total a ≤ 25 km de tierra | 4.546 |
| golfo_oceano | golfo_total a > 25 km de tierra | 8.938 |
| sensibilidad | umbral de 10 km (1.868 / 11.616 píxeles) y de 50 km (8.482 / 5.002 píxeles) | |

- **Polígono:** cierra el Golfo en la línea Cabo San Lucas (22,88° N, 109,91° W) – Cabo
  Corrientes (20,40° N, 105,69° W). Su borde oeste va por el interior de la península, así que
  excluye todo el Pacífico; al norte llega a 32° N.
- **Verificación:** el polígono coincide con una definición independiente (componente conexa del
  agua cerrada en la boca) en 13.484 de 13.489 píxeles.
- **Distancia a la costa:** transformada de distancia euclidiana sobre la malla, con tamaño de
  píxel en km (Δlat · 111,32; Δlon · 111,32 · cos(latitud media)).
- Mapa de verificación: `results\diag\mask_check.png`.

Nota: en el *merged*, **NANO es idéntico a HAPTO** en el 100 % de los píxeles; se reportan juntos.

---

## 4. Modelos

Todos se entrenan y validan con exactamente las mismas particiones.

1. **glm (Xi et al., 2020):** se estandariza cada espectro, se descompone en EOF y log10(PFT) se
   regresa sobre las puntuaciones EOF con selección paso a paso por AIC. EOF1 explica 85,9 % de
   la varianza espectral, EOF2 13,5 % y EOF3 0,45 %.
2. **glm + SST:** igual que el anterior, con la SST estandarizada como regresor candidato en el
   AIC paso a paso. Es la comparación justa con la dnn, porque el algoritmo operativo de
   GlobColour usa SST. El AIC selecciona la SST en los 9 PFT.
3. **rf y rf + SST:** bosque aleatorio sobre las puntuaciones EOF, con y sin SST (50 árboles,
   hoja mínima 5, bootstrap del 20 %).
4. **dnn:** red residual multisalida que predice los 9 PFT a la vez.
   - Entradas: espectro estandarizado (forma), log10 de la media espectral (brillo), mes (seno y
     coseno) y SST.
   - Salida: media y varianza por PFT, con log-verosimilitud gaussiana con máscara (5 épocas
     iniciales de MSE).
   - Arquitectura: ancho 128, 3 bloques residuales, *dropout* 0,1, AdamW (lr 10⁻³, *weight decay*
     10⁻⁴), lote 2048, parada temprana con paciencia 10 sobre un 10 % de validación.
   - **Ensamble profundo de 5 redes** (Lakshminarayanan et al., 2017). La incertidumbre combina la
     aleatoria (varianza predicha) y la epistémica (dispersión entre redes).
   - **Calibración posterior:** se entrena sin los últimos 12 meses (2014-05 → 2015-04). En esos
     meses se calcula, por PFT, el factor que hace que el intervalo del 95 % cubra el 95 % de los
     errores. Luego se reentrena con los 36 meses y se aplica ese factor a la desviación estándar.

**Elección de entradas de la dnn** (ablación en el piloto: entrenamiento 2013, prueba 2014). R²
de transferencia de PROKAR según lo que se agrega:

| Entradas añadidas | ninguna | coordenadas | **SST** | bandera Golfo/Pacífico | todas |
|---|---|---|---|---|---|
| R² PROKAR 2014 | 0,765 | 0,833 | **0,953** | 0,840 | 0,933 |

- Las coordenadas memorizan los niveles del año de entrenamiento.
- La bandera Golfo/Pacífico deja una costura en la boca del Golfo.
- Decisión: **solo SST**.

---

## 5. Validación

### 5.1 Validación cruzada por bloques espaciales (1° × 1°, 5 particiones; 2012-05 → 2015-04; sin SST en glm/rf)

| PFT | glm | rf | dnn |
|---|---|---|---|
| DIATO | 0,934 | 0,964 | 0,981 |
| DINO | 0,979 | 0,984 | 0,987 |
| GREEN | 0,974 | 0,982 | 0,986 |
| HAPTO/NANO | 0,947 | 0,965 | 0,971 |
| MICRO | 0,953 | 0,972 | 0,984 |
| PICO | 0,914 | 0,959 | 0,982 |
| PROCHLO | 0,857 | 0,952 | 0,984 |
| PROKAR | 0,487 | 0,776 | 0,965 |

### 5.2 Prueba independiente en el tiempo: 2015-05 → 2016-04 — efecto de la SST en glm y rf

R² en los 12 meses no vistos (439.104 píxeles-mes):

| PFT | glm sin SST | glm + SST | Δ | rf sin SST | rf + SST | Δ | dnn (con SST) |
|---|---|---|---|---|---|---|---|
| DIATO | 0,934 | 0,970 | +0,037 | 0,953 | 0,972 | +0,019 | 0,977 |
| DINO | 0,979 | 0,981 | +0,002 | 0,980 | 0,982 | +0,001 | 0,983 |
| GREEN | 0,974 | 0,977 | +0,003 | 0,978 | 0,980 | +0,002 | 0,981 |
| HAPTO/NANO | 0,958 | 0,958 | +0,000 | 0,958 | 0,959 | +0,001 | 0,960 |
| MICRO | 0,953 | 0,975 | +0,022 | 0,965 | 0,976 | +0,011 | 0,980 |
| PICO | 0,910 | 0,966 | +0,056 | 0,937 | 0,974 | +0,037 | 0,976 |
| PROCHLO | 0,843 | 0,936 | +0,093 | 0,893 | 0,953 | +0,060 | 0,964 |
| PROKAR | 0,455 | 0,951 | +0,496 | 0,615 | 0,953 | +0,338 | 0,956 |

- La SST explica casi toda la ventaja de la dnn en los grupos pequeños: PROKAR sube
  +0,50 en el glm y +0,34 en el rf, PROCHLO +0,09 y +0,06, PICO +0,06 y +0,04.
- Con SST, el glm de Xi queda a ≤ 0,03 de la dnn en todos los PFT. En DINO, GREEN y HAPTO
  la SST no cambia nada.
- Que la dnn siga siendo la mejor se debe sobre todo a la incertidumbre calibrada por píxel,
  no a una diferencia grande de R².

### 5.3 dnn en el año independiente: error e incertidumbre

| PFT | R² | RMSD (log10) | sesgo (log10) | MdAPD | cobertura 68 % | cobertura 95 % |
|---|---|---|---|---|---|---|
| DIATO | 0,977 | 0,066 | −0,010 | 4,7 % | 0,78 | 0,96 |
| DINO | 0,983 | 0,043 | −0,004 | 2,8 % | 0,73 | 0,95 |
| GREEN | 0,981 | 0,040 | −0,007 | 3,2 % | 0,79 | 0,97 |
| HAPTO/NANO | 0,960 | 0,057 | −0,005 | 3,9 % | 0,72 | 0,95 |
| MICRO | 0,980 | 0,056 | −0,008 | 3,9 % | 0,77 | 0,96 |
| PICO | 0,976 | 0,036 | −0,005 | 3,0 % | 0,81 | 0,97 |
| PROCHLO | 0,964 | 0,068 | −0,027 | 5,7 % | 0,79 | 0,98 |
| PROKAR | 0,956 | 0,039 | −0,001 | 3,6 % | 0,78 | 0,96 |

- **Calibración:** antes de calibrar, el intervalo del 95 % solo cubría entre 0,79 y 0,91 de los
  meses retenidos. Los factores de ampliación de la desviación estándar fueron 1,23–1,55 según el
  PFT.
- **Peor sesgo mensual:** ≤ 0,032 log10 en todos los PFT salvo PROCHLO (0,059).
- **Estabilidad de los modos EOF:** con bootstrap, |coseno| > 0,9999 en los 4 primeros modos.
- **Curvas de aprendizaje:** las del glm son planas; las de la dnn todavía mejoran, aunque solo
  marginalmente.

---

## 6. Saltos de la diferencia GlobColour − modelo

### Método

- Para cada PFT, modelo y dominio: serie diferencia = media regional de log10 de GlobColour
  menos la del modelo, sobre los mismos píxeles-mes válidos para todas las series.
- Sobre la diferencia cruda y la desestacionalizada (anomalías respecto a la climatología
  mensual):
  - prueba de salto forzado en cada transición conocida: t de Welch con 24 meses a cada lado;
  - prueba de Pettitt (fecha del cambio y p).
- **p ajustada por autocorrelación:** n efectivo = n·(1 − r₁)/(1 + r₁), con r₁ la autocorrelación
  de lag 1 de los residuos respecto a la media de cada segmento (r₁ ≥ 0).
  - En la t: se recalcula el error estándar y los grados de libertad de Welch con n efectivo.
  - En Pettitt: K² se divide por n/n_eff.
  - En el Golfo, r₁ ≈ 0,1–0,7 (mediana 0,58), así que la p ajustada es bastante más conservadora que la cruda.
- Tablas de abajo: diferencia desestacionalizada, salto en log10, * = p ajustada < 0,05.
- Entre paréntesis después de la fecha de Pettitt: salto entre segmentos completos.
- Archivo completo, con las versiones cruda y desestacionalizada, las p crudas y ajustadas y r₁:
  `compare_breaks_diff_domains.csv`.
- **Prueba de regresión:** sobre la caja completa y la diferencia cruda del periodo 2014–2021, se
  reproducen los valores de referencia:
  - DIATO: 2016-05 +0,019 (n.s.), 2018-05 +0,160 (p < 0,05), Pettitt 2018-02;
  - MICRO: 2018-05 +0,136;
  - GREEN: 2016-05 +0,009 (n.s.), 2018-05 +0,041.

  Al extender a 2025 y desestacionalizar, la fecha de Pettitt de DIATO en la caja pasa a 2018-04.

**caja_completa** (37.221 píxeles)

| PFT | dnn 2016-05 | glm 2016-05 | glm+SST 2016-05 | dnn 2018-05 | glm 2018-05 | glm+SST 2018-05 | Pettitt dnn | Pettitt glm+SST |
|---|---|---|---|---|---|---|---|---|
| DIATO | +0,019 | +0,066 | +0,014 | +0,160* | +0,152* | +0,148* | 2018-04 (+0,149) | 2018-04 (+0,144) |
| MICRO | +0,010 | +0,043 | +0,006 | +0,136* | +0,127* | +0,124* | 2018-04 (+0,125) | 2018-04 (+0,115) |
| DINO | -0,014 | -0,005 | -0,016 | +0,087* | +0,079* | +0,078* | 2018-04 (+0,071) | 2018-03 (+0,061) |
| GREEN | +0,009 | -0,004 | +0,005 | +0,041* | +0,033* | +0,034* | 2018-01 (+0,038) | 2018-01 (+0,026) |
| HAPTO/NANO | -0,020 | -0,019 | -0,023* | +0,037* | +0,033* | +0,033* | 2018-04 (+0,032) | 2018-06 (+0,030) |
| PICO | -0,001 | -0,038 | -0,005 | +0,021 | +0,008 | +0,011 | 2022-01 (-0,017) | 2022-01 (-0,033) |
| PROKAR | -0,029 | -0,110 | -0,029 | -0,031 | -0,040 | -0,033* | 2018-03 (-0,051) | 2018-03 (-0,054) |
| PROCHLO | +0,116* | +0,029 | +0,098* | +0,021 | +0,014 | +0,020 | 2017-12 (+0,103) | 2017-09 (+0,089) |

**golfo_total** (13.484 píxeles)

| PFT | dnn 2016-05 | glm 2016-05 | glm+SST 2016-05 | dnn 2018-05 | glm 2018-05 | glm+SST 2018-05 | Pettitt dnn | Pettitt glm+SST |
|---|---|---|---|---|---|---|---|---|
| DIATO | +0,034 | +0,096 | +0,034 | +0,220* | +0,202* | +0,196* | 2018-04 (+0,198*) | 2018-02 (+0,188*) |
| MICRO | +0,029 | +0,073 | +0,029 | +0,187* | +0,167* | +0,163* | 2018-04 (+0,169) | 2018-02 (+0,150) |
| DINO | +0,006 | +0,021 | +0,008 | +0,119* | +0,103* | +0,101* | 2018-02 (+0,104*) | 2017-12 (+0,085) |
| GREEN | +0,035 | +0,025 | +0,035 | +0,061* | +0,042* | +0,043* | 2017-12 (+0,074) | 2017-11 (+0,049) |
| HAPTO/NANO | -0,015 | -0,010 | -0,014 | +0,038* | +0,027* | +0,027* | 2018-06 (+0,038*) | 2018-09 (+0,029*) |
| PICO | +0,005 | -0,036 | +0,004 | +0,035 | +0,011 | +0,014 | 2017-12 (+0,033) | 2022-01 (-0,046) |
| PROKAR | -0,057* | -0,150 | -0,053* | -0,049 | -0,066 | -0,057* | 2018-03 (-0,072) | 2018-03 (-0,087*) |
| PROCHLO | +0,155* | +0,069 | +0,151* | -0,014 | -0,032 | -0,024 | 2016-11 (+0,144*) | 2016-11 (+0,119*) |

**golfo_costa** (4.546 píxeles)

| PFT | dnn 2016-05 | glm 2016-05 | glm+SST 2016-05 | dnn 2018-05 | glm 2018-05 | glm+SST 2018-05 | Pettitt dnn | Pettitt glm+SST |
|---|---|---|---|---|---|---|---|---|
| DIATO | -0,075 | +0,003 | -0,065 | +0,220* | +0,202* | +0,197* | 2018-04 (+0,140) | 2018-04 (+0,134) |
| MICRO | -0,045 | +0,012 | -0,036 | +0,187* | +0,165* | +0,162* | 2018-04 (+0,127) | 2018-04 (+0,111) |
| DINO | -0,018 | +0,005 | -0,008 | +0,119* | +0,101* | +0,100* | 2017-12 (+0,090*) | 2017-12 (+0,074) |
| GREEN | +0,048* | +0,044 | +0,056* | +0,047* | +0,029 | +0,029 | 2017-12 (+0,068*) | 2017-09 (+0,052) |
| HAPTO/NANO | +0,011 | +0,024 | +0,019 | +0,021 | +0,014 | +0,014 | 2018-06 (+0,041) | 2020-04 (+0,056*) |
| PICO | +0,019 | -0,020 | +0,024 | +0,026 | +0,002 | +0,005 | 2017-12 (+0,033) | 2022-01 (-0,049*) |
| PROKAR | -0,042 | -0,141 | -0,034 | -0,056* | -0,071 | -0,063* | 2018-05 (-0,060) | 2018-05 (-0,072*) |
| PROCHLO | +0,266* | +0,177* | +0,267* | -0,009 | -0,015 | -0,008 | 2016-11 (+0,242*) | 2016-11 (+0,245*) |

**golfo_oceano** (8.938 píxeles)

| PFT | dnn 2016-05 | glm 2016-05 | glm+SST 2016-05 | dnn 2018-05 | glm 2018-05 | glm+SST 2018-05 | Pettitt dnn | Pettitt glm+SST |
|---|---|---|---|---|---|---|---|---|
| DIATO | +0,084 | +0,140* | +0,080* | +0,221* | +0,203* | +0,197* | 2018-02 (+0,233*) | 2018-02 (+0,214*) |
| MICRO | +0,063 | +0,102* | +0,059 | +0,188* | +0,169* | +0,164* | 2018-04 (+0,190) | 2018-02 (+0,169*) |
| DINO | +0,018 | +0,028 | +0,016 | +0,119* | +0,103* | +0,102* | 2018-02 (+0,113*) | 2017-12 (+0,090*) |
| GREEN | +0,028 | +0,016 | +0,026 | +0,067* | +0,048* | +0,049* | 2018-01 (+0,076) | 2017-11 (+0,048) |
| HAPTO/NANO | -0,027 | -0,024 | -0,029 | +0,045* | +0,033* | +0,033* | 2018-04 (+0,037*) | 2018-08 (+0,017) |
| PICO | -0,002 | -0,043 | -0,005 | +0,038 | +0,014 | +0,018 | 2017-12 (+0,034) | 2022-01 (-0,045) |
| PROKAR | -0,064* | -0,155 | -0,062* | -0,046 | -0,064 | -0,055* | 2018-03 (-0,078) | 2018-03 (-0,094*) |
| PROCHLO | +0,104* | +0,020 | +0,099* | -0,016 | -0,040 | -0,032 | 2016-11 (+0,098) | 2016-08 (+0,070) |

**golfo_costa_10km** (1.868 píxeles)

| PFT | dnn 2016-05 | glm 2016-05 | glm+SST 2016-05 | dnn 2018-05 | glm 2018-05 | glm+SST 2018-05 | Pettitt dnn | Pettitt glm+SST |
|---|---|---|---|---|---|---|---|---|
| DIATO | -0,182* | -0,101 | -0,164* | +0,188* | +0,180* | +0,177* | 2018-07 (+0,068) | 2018-07 (+0,091) |
| MICRO | -0,108* | -0,047 | -0,092 | +0,159* | +0,147* | +0,145* | 2018-07 (+0,075) | 2018-07 (+0,086) |
| DINO | -0,030 | -0,001 | -0,014 | +0,107* | +0,098* | +0,097* | 2017-12 (+0,074) | 2017-12 (+0,081*) |
| GREEN | +0,100* | +0,102* | +0,113* | +0,032 | +0,024 | +0,025 | 2017-12 (+0,082*) | 2017-09 (+0,092*) |
| HAPTO/NANO | +0,092* | +0,109* | +0,105* | +0,007 | +0,017 | +0,017 | 2016-11 (+0,101) | 2020-09 (+0,113*) |
| PICO | +0,062 | +0,032 | +0,072* | +0,015 | +0,002 | +0,004 | 2016-11 (+0,064) | 2016-11 (+0,053) |
| PROKAR | -0,008 | -0,094 | +0,004 | -0,047 | -0,056 | -0,051* | 2018-07 (-0,037) | 2018-07 (-0,040) |
| PROCHLO | +0,353* | +0,281* | +0,364* | -0,002 | +0,014 | +0,018 | 2016-12 (+0,291) | 2017-12 (+0,256) |

**golfo_oceano_10km** (11.616 píxeles)

| PFT | dnn 2016-05 | glm 2016-05 | glm+SST 2016-05 | dnn 2018-05 | glm 2018-05 | glm+SST 2018-05 | Pettitt dnn | Pettitt glm+SST |
|---|---|---|---|---|---|---|---|---|
| DIATO | +0,063 | +0,124* | +0,061 | +0,225* | +0,205* | +0,199* | 2018-04 (+0,217*) | 2018-02 (+0,203*) |
| MICRO | +0,048 | +0,090 | +0,046 | +0,191* | +0,170* | +0,166* | 2018-04 (+0,183) | 2018-02 (+0,160) |
| DINO | +0,012 | +0,024 | +0,012 | +0,120* | +0,103* | +0,102* | 2018-02 (+0,109*) | 2017-12 (+0,086) |
| GREEN | +0,026 | +0,014 | +0,025 | +0,064* | +0,044* | +0,045* | 2017-12 (+0,073) | 2017-11 (+0,043) |
| HAPTO/NANO | -0,030 | -0,025 | -0,030* | +0,042* | +0,028* | +0,028* | 2018-06 (+0,034*) | 2018-08 (+0,017) |
| PICO | -0,003 | -0,045 | -0,005 | +0,037 | +0,011 | +0,015 | 2017-12 (+0,031) | 2022-01 (-0,050*) |
| PROKAR | -0,064* | -0,158 | -0,061* | -0,049 | -0,068 | -0,058* | 2018-03 (-0,077) | 2018-03 (-0,094*) |
| PROCHLO | +0,128* | +0,041 | +0,124* | -0,016 | -0,039 | -0,031 | 2016-11 (+0,122*) | 2016-11 (+0,090) |

**golfo_costa_50km** (8.482 píxeles)

| PFT | dnn 2016-05 | glm 2016-05 | glm+SST 2016-05 | dnn 2018-05 | glm 2018-05 | glm+SST 2018-05 | Pettitt dnn | Pettitt glm+SST |
|---|---|---|---|---|---|---|---|---|
| DIATO | +0,003 | +0,075 | +0,007 | +0,228* | +0,209* | +0,203* | 2018-04 (+0,185) | 2018-04 (+0,170) |
| MICRO | +0,008 | +0,060 | +0,011 | +0,195* | +0,173* | +0,169* | 2018-04 (+0,161) | 2018-04 (+0,137) |
| DINO | -0,001 | +0,017 | +0,004 | +0,124* | +0,106* | +0,105* | 2017-12 (+0,105*) | 2017-12 (+0,081) |
| GREEN | +0,036 | +0,028 | +0,039 | +0,057* | +0,037 | +0,038* | 2017-12 (+0,071) | 2017-11 (+0,045) |
| HAPTO/NANO | -0,012 | -0,003 | -0,008 | +0,032* | +0,022* | +0,021* | 2018-06 (+0,036*) | 2020-04 (+0,031*) |
| PICO | +0,006 | -0,036 | +0,008 | +0,034 | +0,007 | +0,011 | 2017-12 (+0,033) | 2022-01 (-0,054*) |
| PROKAR | -0,058* | -0,158 | -0,052* | -0,053 | -0,072 | -0,062* | 2018-03 (-0,072) | 2018-03 (-0,087*) |
| PROCHLO | +0,198* | +0,106 | +0,196* | -0,019 | -0,034 | -0,026 | 2016-11 (+0,178*) | 2016-11 (+0,163*) |

**golfo_oceano_50km** (5.002 píxeles)

| PFT | dnn 2016-05 | glm 2016-05 | glm+SST 2016-05 | dnn 2018-05 | glm 2018-05 | glm+SST 2018-05 | Pettitt dnn | Pettitt glm+SST |
|---|---|---|---|---|---|---|---|---|
| DIATO | +0,083 | +0,131 | +0,077 | +0,209* | +0,192* | +0,187* | 2018-02 (+0,228*) | 2018-02 (+0,213*) |
| MICRO | +0,063 | +0,095 | +0,057 | +0,176* | +0,158* | +0,155* | 2018-02 (+0,189) | 2018-02 (+0,169*) |
| DINO | +0,019 | +0,027 | +0,016 | +0,110* | +0,097* | +0,096* | 2018-02 (+0,109*) | 2018-02 (+0,090*) |
| GREEN | +0,033 | +0,019 | +0,028 | +0,066* | +0,051* | +0,051* | 2018-02 (+0,078*) | 2018-01 (+0,054) |
| HAPTO/NANO | -0,020 | -0,020 | -0,024* | +0,046* | +0,036* | +0,036* | 2018-04 (+0,042*) | 2018-08 (+0,025) |
| PICO | +0,003 | -0,036 | -0,002 | +0,036* | +0,016 | +0,019* | 2018-01 (+0,034) | 2022-01 (-0,035) |
| PROKAR | -0,056 | -0,138 | -0,055 | -0,041 | -0,057 | -0,049* | 2018-03 (-0,073) | 2018-03 (-0,088*) |
| PROCHLO | +0,087* | +0,011 | +0,081* | -0,005 | -0,028 | -0,022 | 2016-12 (+0,086) | 2016-08 (+0,057) |

### Interpretación

**Mayo de 2016.**
- En el Golfo completo, la diferencia GlobColour − dnn no salta en diatomeas, microplancton,
  dinoflagelados, verdes, haptofitas ni picoplancton (|salto| ≤ 0,035, n.s.).
- La redacción correcta es: **en ese dominio, el efecto del cambio de algoritmo no se detecta
  en la media regional**. No significa que no haya artefacto: Xi et al. (2025) documentan la
  inconsistencia entre los PFT de OLCI y los del *merged*.
  - El efecto puede quedar por debajo de la resolución de esta prueba. Con 24 meses y
    autocorrelación, la mitad del intervalo del 95 % es de 0,02–0,10 log10 (mediana 0,04).
  - También puede compensarse espacialmente o concentrarse en la costa (ver abajo).
- Lo que sí se puede afirmar: el cambio de las series de GlobColour en 2016 (por ejemplo,
  diatomeas +0,06 en la caja) aparece también en el modelo de un solo sensor, así que es en
  buena parte compartido. Coincide con el fin de El Niño 2015-16.

**Costa frente a océano en 2016.** El manuscrito sugería saltos de verdes y picoplancton
concentrados en la costa.
- **Verdes: se confirma.**
  - golfo_costa (≤ 25 km): +0,048* con la dnn y +0,056* con glm + SST.
  - golfo_oceano: +0,028 n.s.
  - El efecto crece al acercarse a la costa: a ≤ 10 km es +0,100* (dnn) y +0,102* (glm), y a
    ≤ 50 km se diluye (+0,036 n.s.).
- **Picoplancton: no se detecta.**
  - golfo_costa: +0,019 n.s. (10 km: +0,062 n.s.).
  - golfo_oceano: ≈ 0.
  - Hay una tendencia costera, pero no es significativa en la media regional.
- **Haptofitas** muestran el mismo patrón que verdes en la franja de 10 km: +0,092* (dnn) y
  +0,109* (glm).
- **Diatomeas y microplancton** van en sentido contrario en esa franja (−0,18* y −0,11* con la
  dnn).
- En conjunto, el cambio a OLCI de 2016 sí altera la composición en la franja costera de
  10–25 km, aunque no se detecte en la media del Golfo.

**2018: divergencia del producto basado en OLCI desde inicios de 2018.**
- En el Golfo completo, la diferencia GlobColour − modelo salta con significancia en mayo de 2018
  en diatomeas (+0,22*), microplancton (+0,19*) y dinoflagelados (+0,12*); con VIIRS, +0,18*,
  +0,15* y +0,10* (Anexo A).
- Verdes (+0,06*) y haptofitas (+0,04*) también saltan con MODIS, pero con VIIRS el salto es de
  +0,014 y +0,017 y Pettitt no cae en 2018: quedan como **dependientes del sensor**.
- Los tres modelos dan lo mismo (dnn, glm y glm + SST), igual en costa y océano, con cualquier
  umbral.
- Las fechas de Pettitt caen entre **noviembre de 2017 y abril de 2018** para diatomeas,
  microplancton, dinoflagelados y verdes, es decir, **antes** de mayo de 2018. Las haptofitas
  caen entre junio y septiembre de 2018.
- **No atribuirlo a OLCI-B:** VIIRS confirma la fecha, pero no la causa. La redacción correcta
  es "divergencia del producto basado en OLCI a partir de inicios de 2018".
- La divergencia persiste hasta 2025 (figura principal, panel a).

**Procariotas y Prochlorococcus: provisionales.**
- El glm sin SST y la dnn no coinciden en 2016 (caja completa):
  - PROKAR: glm −0,110 vs. dnn −0,029;
  - PROCHLO: glm +0,029 vs. dnn +0,116*.
- Al darle SST al glm, coincide con la dnn:
  - PROKAR −0,029 en ambos;
  - PROCHLO +0,098* frente a +0,116*;
  - en el Golfo, PROCHLO +0,151* frente a +0,155*, con Pettitt en 2016-11 en ambos.
- Es decir, el resultado depende de la SST. Además, la SST es justamente la variable que comparten
  el modelo y el algoritmo de GlobColour (circularidad, §2).
- PROCHLO muestra el salto más grande de 2016 en la costa (≤ 10 km: +0,35*). Habrá que
  confirmarlo con VIIRS antes de interpretarlo.

### Tendencias 2014-05 → 2021-12 en el Golfo (`golfo_total`)

Tabla nueva; el reporte no traía una tabla de tendencias anterior.
- Método (el del manuscrito, §3.3e): serie regional de log10 desestacionalizada, MCO contra el tiempo con errores de Newey-West (12 rezagos).
- Pendiente en % por década, 10^(10·b) − 1, con IC 95 %. * = p < 0,05.
- Script `scripts/trackA_trends.py`; archivo `golfo_total	rends_2014-05_2021-12.csv` de cada carpeta de resultados.
- Periodo elegido para evitar la deriva de MODIS (desde 2022).

| PFT | GlobColour L4 | dnn VIIRS | glm+SST VIIRS | GC − dnn VIIRS | dnn MODIS | glm+SST MODIS | GC − dnn MODIS |
|---|---|---|---|---|---|---|---|
| DIATO | +305 [+203, +442]* | +80 [+48, +119]* | +75 [+45, +112]* | +125* | +27 [+4, +54]* | +45 [+16, +81]* | +219* |
| MICRO | +239 [+158, +345]* | +70 [+41, +104]* | +65 [+38, +97]* | +100* | +26 [+6, +51]* | +46 [+17, +81]* | +168* |
| DINO | +123 [+77, +182]* | +50 [+29, +75]* | +49 [+28, +73]* | +49* | +23 [+6, +43]* | +38 [+14, +66]* | +81* |
| GREEN | +67 [+52, +83]* | +49 [+34, +64]* | +47 [+34, +61]* | +12* | +1 [−8, +12] | +15 [+1, +31]* | +64* |
| HAPTO/NANO | +41 [+28, +55]* | +42 [+30, +55]* | +41 [+29, +53]* | −1 | +17 [+7, +29]* | +26 [+15, +39]* | +20* |
| PICO | +22 [+10, +35]* | +35 [+24, +47]* | +35 [+25, +45]* | −10* | −5 [−13, +3] | +10 [−5, +26] | +29* |
| PROKAR* | −43 [−53, −32]* | +7 [−1, +15] | +9 [+1, +17]* | −47* | −20 [−24, −16]* | −16 [−22, −10]* | −29* |
| PROCHLO* | −13 [−35, +16] | −6 [−23, +13] | −12 [−29, +8] | −7 | −51 [−57, −44]* | −46 [−53, −38]* | +78* |

Lectura:
- La tendencia de GlobColour en diatomeas y microplancton (+305 % y +239 % por década) es entre 2 y 4 veces la de cualquier modelo de un solo sensor. La diferencia GlobColour − modelo tiene tendencia significativa en ambos sensores. Gran parte de la tendencia de GlobColour en 2014–2021 es el escalón de 2018 y no debe interpretarse como cambio biológico.
- **Los dos sensores no coinciden en la magnitud de las tendencias.** VIIRS da tendencias positivas mayores que MODIS en todos los grupos (diatomeas +80 frente a +27 % por década; verdes +49 frente a +1). Los saltos de 2016 y 2018 sí coinciden (Anexo A), pero las tendencias lentas, no.
- Posibles causas: deriva de calibración radiométrica de alguno de los dos sensores dentro de 2014–2021, o mayor sensibilidad de la extrapolación del modelo de VIIRS. Hasta resolverlo, una tendencia de un solo sensor en 2014–2021 debe darse con los dos sensores como intervalo, no con uno solo.
- Que la tendencia de PROKAR cambie de signo según el sensor confirma que es provisional.

---

## 7. Resumen para el texto

1. Un modelo de un solo sensor reproduce el GlobColour *merged* en un año no visto: R² de
   0,95–0,98 con SST, en cualquiera de los tres modelos.
2. En la media del Golfo, el cambio a OLCI de mayo de 2016 no se detecta para la mayoría de los
   grupos. Sí aparece en la franja costera para verdes y haptofitas (y, con cautela, para
   Prochlorococcus).
3. Desde inicios de 2018, GlobColour se separa del modelo en diatomeas, microplancton y
   dinoflagelados con los dos sensores, y la diferencia persiste hasta 2025. En diatomeas alcanza
   +0,22 log10 con MODIS y +0,18 con VIIRS. En verdes y haptofitas el salto de 2018 depende del
   sensor (solo MODIS).
4. PROKAR y PROCHLO son provisionales: dependen de la SST.
5. VIIRS-SNPP reproduce la divergencia de 2018: mismo mes de Pettitt y cerca del 80 % de la magnitud de MODIS. También reproduce la señal costera de 2016 en los primeros 10 km (Anexo A).
6. **El L3 que usó el manuscrito es de la versión anterior a 202611.** Su escalón de verdes ×2,44 (2016-05), el de Prochlorococcus y el cambio de composición (diatomeas 28 → 10 %, verdes 34 → 56 %) son artefactos de esa versión. Desaparecen en la versión 202611, tanto en L3 como en L4 (Anexo B.7).
7. **El descenso de diatomeas de 2012 es real pero más pequeño que en el manuscrito.** El modelo de un solo sensor lo ubica en 2012-08/11, con −21 a −28 % entre 2005–09 y 2015–19, según el modelo y el maestro (el manuscrito da −59 %). Baja la biomasa, no la proporción (Anexo B.5, B.3b).
8. **Elegir L3 o L4 como maestro no cambia las conclusiones** (Anexo B.3b).

---

## 8. Advertencias y trabajo en curso

- **Réplica con VIIRS-SNPP:** terminada, ver Anexo A. Cuatro meses de SST de VIIRS se rellenaron con MODIS corregido.
- **MODIS-Aqua 2022–2025:** desde 2022 el satélite ya no corrige su órbita; su hora de paso se
  retrasa y cambia la geometría solar. VIIRS será la verificación de ese tramo. Algunas fechas de
  Pettitt del glm caen en 2022-01 (PICO, GREEN). VIIRS también ubica un cambio en PICO en 2022-04/05,
  así que no se explica solo por la deriva de MODIS (Anexo A.3, punto 5).
- **Sin validación in situ** (ver circularidad, §2).
- **Resolución de la prueba de saltos:** con 24 meses por lado y autocorrelación, la mitad del
  intervalo del 95 % es de 0,02–0,10 log10 (mediana 0,04). Un salto de 2016 por debajo de eso no se detecta en la media
  regional.
- **Track B** (corrección de OLCI según Xi et al. 2025): pendiente. El conjunto OLCI de 4 km de
  CMEMS solo trae CHL.

---

## 9. Archivos

Carpeta: `C:\datos\goc-pft\results\eof_modisa_2012-05_2015-04\`

| Archivo | Contenido |
|---|---|
| `fig_main_results_golfo_total.png` / `.pdf` | **Figura principal** (§1) |
| `compare_breaks_diff_domains.csv` | Saltos de la diferencia, todos los dominios y modelos (§6) |
| `<dominio>\compare_breaks_diff.csv` | Lo mismo, por dominio |
| `<dominio>\compare_breaks.csv` | Saltos de cada serie por separado (versión anterior del análisis) |
| `<dominio>\compare_regional_series.csv` | Series regionales mensuales de GlobColour, glm, rf, dnn, glm_sst y rf_sst, más la sd de la dnn |
| `<dominio>\fig_compare_<PFT>.png` | Series y diferencias por dominio |
| `predict_modisa_2014-05_2025-12.nc` | Mapas mensuales por píxel de los 5 modelos y la sd de la dnn |
| `transfer.csv`, `cv_summary.csv`, `dnn_calibration.csv` | Validación (§5) |
| `..\eof_modisa_2012-05_2015-04_sst\transfer.csv`, `glm_terms.csv` | glm y rf con SST (§5.2) |
| `..\diag\mask_check.png`, `domain_pixels.csv` | Dominios |
| `C:\datos\goc-pft\results\eof_viirsn_2012-05_2015-04\` (y `..._sst`) | Réplica VIIRS-SNPP, misma estructura (Anexo A) |

Los archivos de la versión anterior (`compare_*.csv`, `fig_compare_*.png` y
`predict_modisa_2014-05_2021-12.nc` en la carpeta raíz, caja completa 2014–2021) se conservan
solo como referencia.

Código: repositorio `GoC-PFT-harmonization`.
- Orden de ejecución: `eof_01_download_rrs.py`, `eof_01_download_sst.py`,
  `eof_02_train_validate.py` (glm, rf y dnn; luego `--models glm rf --extra-features sst
  --tag-suffix _sst`), `eof_03_predict_compare.py --extra-model-tag ..._sst:_sst --period 2014-05
  2025-12`, `check_masks.py` y `fig_main_results.py --domain golfo_total`.
- Configuración en `config/config.yaml`; las rutas de esta máquina están en `config.local.yaml`,
  que no se sube al repositorio.

## 10. Referencias citadas

- Xi, H., et al. (2020). Global retrieval of phytoplankton functional types based on empirical
  orthogonal functions using CMEMS GlobColour merged products and further extension to OLCI data.
  *Remote Sensing of Environment*, 240, 111704.
- Xi, H., Bretagnon, M., Mehdipour, E., Demaria, J., Mangin, A., & Bracher, A. (2025).
  Consistent long-term observations of surface phytoplankton functional types from space.
  *State of the Planet*, 6-osr9, 7.
- Pettitt, A. N. (1979). A non-parametric approach to the change-point problem. *Applied
  Statistics*, 28(2), 126–135.
- Lakshminarayanan, B., Pritzel, A., & Blundell, C. (2017). Simple and scalable predictive
  uncertainty estimation using deep ensembles. *NeurIPS*.

---

## Anexo A. Réplica con VIIRS-SNPP

Mismo procedimiento que con MODIS-Aqua:
- entrenamiento 2012-05 → 2015-04 contra GlobColour *merged*, prueba independiente en 2015-05 → 2016-04 y simulación 2014-05 → 2025-12;
- mismos dominios y misma prueba de saltos sobre la diferencia GlobColour − modelo;
- datos: reflectancia de VIIRS-SNPP en 410, 443, 486, 551 y 671 nm (`VIIRSN_L3m_RRS`) y su SST diurna (`VIIRSN_L3m_SST`), mensuales a 4 km.

Resultados en `C:\datos\goc-pft\results\eof_viirsn_2012-05_2015-04\`, con la misma estructura que la carpeta de MODIS (§9). La figura equivalente a la principal es `fig_main_results_golfo_total.png` / `.pdf` de esa carpeta y sirve como figura suplementaria.

**Relleno de SST.** A NASA le faltan 4 meses del producto mensual de SST de VIIRS-SNPP: 2015-05, 2016-06, 2024-01 y 2024-11. Esos meses se rellenaron con la SST de MODIS-Aqua, a la que se sumó la diferencia media VIIRS − MODIS de cada píxel y mes del año, calculada en 2012-05 → 2021-12. En la media regional esa diferencia va de −0,13 a +0,13 °C según el mes.
- 2015-05 cae en el año de prueba; debe mencionarse en métodos.
- El archivo apilado lleva los meses rellenados en sus atributos. El original se conserva como `viirsn_sst_4km_monthly_unfilled.bak.nc` y el script es `C:\datos\goc-pft\fill_viirs_sst.py`.

### A.1 Prueba independiente 2015-05 → 2016-04 (R²)

| PFT | MODIS glm | MODIS glm + SST | MODIS dnn | VIIRS glm | VIIRS glm + SST | VIIRS rf + SST | VIIRS dnn |
|---|---|---|---|---|---|---|---|
| DIATO | 0,934 | 0,970 | 0,977 | 0,913 | 0,968 | 0,972 | 0,977 |
| DINO | 0,979 | 0,981 | 0,983 | 0,983 | 0,986 | 0,987 | 0,987 |
| GREEN | 0,974 | 0,977 | 0,981 | 0,981 | 0,981 | 0,986 | 0,988 |
| HAPTO/NANO | 0,958 | 0,958 | 0,960 | 0,965 | 0,966 | 0,974 | 0,976 |
| MICRO | 0,953 | 0,975 | 0,980 | 0,944 | 0,976 | 0,979 | 0,982 |
| PICO | 0,910 | 0,966 | 0,976 | 0,915 | 0,962 | 0,977 | 0,983 |
| PROCHLO | 0,843 | 0,936 | 0,964 | 0,869 | 0,946 | 0,968 | 0,979 |
| PROKAR | 0,455 | 0,951 | 0,956 | 0,378 | 0,932 | 0,934 | 0,949 |

- VIIRS reproduce el *merged* igual o algo mejor que MODIS: la dnn llega a R² de 0,95–0,99.
- El patrón del efecto de la SST se repite: sin SST el glm falla en PROKAR (0,38) y la SST lo lleva a 0,93.
- Cobertura de la dnn de VIIRS: el intervalo del 95 % cubre entre 0,93 y 0,97 de los píxeles-mes retenidos, según el PFT.

### A.2 Saltos de la diferencia GlobColour − dnn: MODIS frente a VIIRS

Todos los valores en log10, desestacionalizados. * = p ajustado por autocorrelación < 0,05. "n.s." = no significativo.

**Golfo completo (`golfo_total`):**

| PFT | 2016-05 MODIS | 2016-05 VIIRS | 2018-05 MODIS | 2018-05 VIIRS | Pettitt MODIS | Pettitt VIIRS |
|---|---|---|---|---|---|---|
| DIATO | +0,034 | −0,000 | **+0,220*** | **+0,178*** | 2018-04* | 2018-04* |
| MICRO | +0,029 | −0,000 | **+0,187*** | **+0,152*** | 2018-04 | 2018-04* |
| DINO | +0,006 | −0,011 | **+0,119*** | **+0,096*** | 2018-02* | 2018-02 |
| GREEN | +0,035 | +0,009 | +0,061* | +0,014* | 2017-12 | 2023-01 (n.s.) |
| HAPTO/NANO | −0,015 | −0,034 | +0,038* | +0,017* | 2018-06* | 2018-09 (n.s.) |
| PICO | +0,005 | −0,019* | +0,035 | −0,009* | 2017-12 | **2022-05*** |
| PROCHLO | +0,155* | +0,092* | −0,014 | −0,086* | 2016-11* | 2018-08 |
| PROKAR | −0,057* | −0,072* | −0,049 | −0,086* | 2018-03 | 2018-03* |

**Franja costera y océano, 2016-05 (dnn):**

| PFT | costa ≤ 10 km MODIS | costa ≤ 10 km VIIRS | costa ≤ 25 km MODIS | costa ≤ 25 km VIIRS | océano MODIS | océano VIIRS |
|---|---|---|---|---|---|---|
| GREEN | +0,100* | +0,056* | +0,048* | +0,013 | +0,028 | +0,007 |
| HAPTO/NANO | +0,092* | +0,035 | +0,011 | −0,029 | −0,027 | −0,036 |
| DIATO | −0,182* | −0,225* | −0,075 | −0,113 | +0,084 | +0,052 |
| MICRO | −0,108* | −0,149* | −0,045 | −0,080 | +0,063 | +0,037 |
| PROCHLO | +0,353* | +0,271* | +0,266* | +0,184* | +0,104* | +0,051 |

El glm con SST y el rf con SST dan los mismos signos y significancias en casi todos los casos. Los detalles están en `compare_breaks_diff_domains.csv` de cada carpeta.

### A.3 Interpretación

1. **La divergencia de 2018 no depende del sensor.** VIIRS reproduce el salto de diatomeas, microplancton y dinoflagelados:
   - Pettitt cae en el mismo mes que con MODIS (2018-04 en diatomeas y microplancton; 2018-02 en dinoflagelados);
   - la magnitud con VIIRS es cerca del 80 % de la de MODIS (diatomeas +0,18 frente a +0,22 log10);
   - el salto también aparece con el glm y el rf con SST.
2. **Mayo de 2016 en la media del Golfo.** Con VIIRS, en ese dominio el efecto del cambio de algoritmo no se detecta en la media regional para diatomeas, microplancton, dinoflagelados, verdes y haptofitas, igual que con MODIS. Esto no quiere decir que no haya artefacto: Xi et al. (2025) documentan la inconsistencia entre los PFT de OLCI y el producto *merged*.
3. **Mayo de 2016 en la costa.** El salto se confirma en los primeros 10 km con los dos sensores:
   - verdes positivo (+0,10 con MODIS, +0,06 con VIIRS);
   - diatomeas y microplancton negativos (−0,18 a −0,23);
   - PROCHLO positivo (+0,27 a +0,35).

   A 25 km, el salto de las verdes ya no es significativo con VIIRS; el de haptofitas a 10 km solo lo es con MODIS. La señal costera de 2016 queda confinada a la franja más cercana a la costa y es más robusta para diatomeas, microplancton, verdes y PROCHLO que para haptofitas.
4. **PROKAR y PROCHLO siguen siendo provisionales.**
   - El salto de 2016 se repite con VIIRS: PROCHLO +0,09*, PROKAR −0,07*.
   - Con VIIRS aparece además en 2018 un salto negativo (−0,09*) en ambos grupos que con MODIS no era significativo.
   - Ambos grupos dependen de la SST (§5.2), así que no conviene interpretarlos sin validación in situ.
5. **2022 en picoplancton (nuevo, por revisar).** Con VIIRS, Pettitt sitúa un cambio pequeño en PICO en 2022-04/05, significativo en la dnn (−0,05*) y en el glm (−0,10*). Con MODIS el glm ya ubicaba un cambio en 2022-01, pero entonces podía atribuirse a la deriva orbital de MODIS. VIIRS no tiene esa deriva, por lo que esa explicación no basta. Puede ser un cambio en el procesamiento de GlobColour/OLCI o un cambio real. No debe interpretarse sin revisar la documentación de versiones de CMEMS.

---

## Anexo B. Producto L3 del manuscrito y reconstrucción desde 2002

Resultados en `C:\datos\goc-pft\results_2002\` (`l3_compare_ms\`, `ms_metrics\`, `eof_modisa_2012-05_2015-04\` y `eof_viirsn_2012-05_2015-04\`).

### B.0 Datos

- **L3 del manuscrito.** Es el archivo diario de la máquina virtual (`pft_golfo_california_2000_2024.nc` y `_2025.nc`), agregado a mensual allí con `scripts/l3_01b_monthly_from_daily_file.py`: por píxel, media de los días válidos del mes, más el número de días válidos.
  - Reproduce la serie del polígono del manuscrito (`pft_monthly_statistics_poligono.nc`) con una diferencia relativa ≤ 3·10⁻⁷ en los 270 meses.
  - También reproduce sus cifras: escalón de verdes ×2,44 en 2016-05, quiebre de diatomeas ×0,455 en 2012-10, −59,2 % y amplitud estacional −48,3 %.
- **Máscaras del manuscrito** (`mascaras.npz`), recortadas a la caja:
  - polígono, 13.928 píxeles; coincide con `regionmarinamx.shp` en nuestra malla;
  - profundidad ≥ 50 m y ≥ 10 km de la costa (10.033 píxeles).
- **Polígono del manuscrito frente a `golfo_total`:** 13.433 píxeles en común, 495 solo en el del manuscrito (286 de ellos son tierra en L4) y 51 solo en `golfo_total`.
- **Reconstrucción MODIS-Aqua 2002-08 → 2025-12** con los modelos ya entrenados (2012-05 → 2015-04, sin reentrenar). NASA no tiene SST de MODIS para 2002-07, ni diurna ni nocturna, así que la serie empieza un mes después que la del manuscrito.

### B.1 Hallazgo: el L4 que usa el Track A es una versión más nueva del producto

El L4 se descargó en diciembre de 2026 y corresponde a la versión **202611** de Copernicus Marine. El L3 del manuscrito es de la versión anterior.

En el L3 diario, ambas versiones son idénticas hasta 2016-04: cociente 1,000 en todos los meses comparados. A partir de 2016-05, la versión 202611 reprocesó el periodo OLCI.

| Cociente de medias geométricas en el polígono | antes de 2016 | 2016-05 DIATO | 2016-05 PROCHLO | 2018-06 PROCHLO |
|---|---|---|---|---|
| L3 del manuscrito / L4 202611 | 1,05–1,23 | 0,62 | 3,85 | 7,44 |
| L3 202611 / L4 202611 | igual que arriba | 1,18 | 1,03 | ver B.7 |

**Consecuencias:**
- La comparación "L3 frente a L4" mezcla dos cosas: el cambio de versión (vieja → 202611, solo desde 2016-05) y el tipo de producto (L3 diario sin rellenar frente a L4 interpolado).
- B.7 las separa con el L3 202611 completo: **el artefacto de 2016 es de la versión vieja, no del tipo de producto.**
- Los modelos no se ven afectados, porque se entrenaron con 2012-05 → 2015-04, igual en ambas versiones.

### B.2 L3 frente a L4 (tarea 1c)

**Escalones con el método del manuscrito.** Polígono, media espacial lineal, log10, escalón forzado con efectos de mes sobre todo el registro 2002-07 → 2024-12. * = p < 0,05 (Newey-West).

| PFT | 2012-05 L3 | 2012-05 L4 | 2016-05 L3 | 2016-05 L4 | 2018-05 L3 | 2018-05 L4 | búsqueda L3 | búsqueda L4 |
|---|---|---|---|---|---|---|---|---|
| DIATO | ×0,46* | ×0,80* | ×0,49* | ×1,07 | ×0,68* | ×1,26* | ×0,45* 2012-10 | ×0,77* 2008-07 |
| GREEN | ×1,53* | ×0,74* | **×2,44*** | ×0,88* | ×2,35* | ×0,93 | ×2,44* 2016-05 | ×0,74* 2012-02 |
| PICO | ×1,33* | ×0,71* | ×1,93* | ×0,81* | ×1,90* | ×0,85* | ×1,93* 2016-05 | ×0,71* 2012-02 |
| PROCHLO | ×3,88* | ×0,75* | ×8,95* | ×0,84* | ×7,11* | ×0,81* | ×8,95* 2016-05 | ×0,72* 2012-01 |
| DINO | ×1,35* | ×0,91 | ×1,81* | ×1,05 | ×2,00* | ×1,15* | ×1,99* 2017-11 | ×1,15* 2018-04 |

Archivo: `manuscript_method_steps_L3_L4.csv`.

**Estabilidad de L3 − L4 antes de 2016-05.** Serie desestacionalizada de la diferencia de medias de log10, sobre los píxeles-mes válidos en ambos productos.
- **Polígono:** DINO, GREEN, HAPTO, PICO, PROKAR y PROCHLO son estables (Pettitt n.s. y sin tendencia). **DIATO y MICRO no lo son:** tendencia de −0,024 y −0,019 log10 por década (p < 0,001) y Pettitt en 2007-11/2008-02 (−0,02, p ajustada ≤ 0,006).
- **Costa ≤ 10 km:** tendencias significativas en casi todos los grupos, de 0,02 a 0,06 log10 por década.
- **Decisión:** según el criterio acordado (si no es estable, reentrenar con L3 como maestro), se reentrenaron los cinco modelos con el L3 del manuscrito. Tags `eof_<sensor>_2012-05_2015-04_l3` y `_l3_sst`; resultados en B.3b, pendientes.

Archivos: `l3_minus_l4_stability_pre2016.csv` y `l3_minus_l4_breaks.csv`.

**Cobertura del L3** (días-píxel válidos de DIATO; `l3_coverage.csv`, `fig_l3_minus_l4.png`):

| | 2002-07 → 2012-04 | 2012-05 → 2016-04 | 2016-05 → 2018-04 | 2018-05 → 2025-12 | salto 2016-05 | salto 2018-05 |
|---|---|---|---|---|---|---|
| Polígono | 45,1 % | 43,2 % | 30,7 % | 57,0 % | −12,1 pts* | +17,0 pts* |
| Costa ≤ 10 km | 38,6 % | 35,3 % | 26,5 % | 49,7 % | −7,8 pts* | +14,2 pts* |

El 99,7 % de los píxeles del polígono tiene al menos un día válido cada mes. Por eso la cobertura cambia sobre todo dentro del mes (cuántos días entran en el promedio), no en el espacio.

### B.3 Saltos de la diferencia GlobColour − dnn con L3 y L4 (tareas 1d y 1e)

**Versión preliminar, con los modelos entrenados con L4.** La versión con los modelos entrenados con L3 se agregará en B.3b.
- Media de log10 sobre los píxeles-mes válidos en GlobColour y el modelo; diferencia desestacionalizada; salto de 24 meses a cada lado; * = p ajustada < 0,05.
- "L4@L3" es el L4 sobre exactamente los píxeles-mes del L3.

**Polígono del manuscrito, dnn:**

| PFT | 2016-05 MODIS L3 | 2016-05 MODIS L4 | 2016-05 VIIRS L3 | 2016-05 VIIRS L4 | 2018-05 MODIS L3 | 2018-05 MODIS L4 | 2018-05 VIIRS L3 | 2018-05 VIIRS L4 | Pettitt MODIS L3 | Pettitt MODIS L4 |
|---|---|---|---|---|---|---|---|---|---|---|
| DIATO | −0,211* | +0,034 | −0,245* | +0,001 | +0,231* | +0,220* | +0,188 | +0,177* | 2012-01 (n.s.) | 2017-07* |
| MICRO | −0,068 | +0,029 | −0,097 | +0,000 | +0,210* | +0,187* | +0,175* | +0,152* | 2018-04* | 2017-07* |
| DINO | +0,124 | +0,006 | +0,106 | −0,011 | +0,184* | +0,118* | +0,161* | +0,095* | 2016-05* | 2017-07* |
| GREEN | +0,020 | +0,034 | −0,004 | +0,009 | +0,108* | +0,060 | +0,061* | +0,014 | 2018-02* | 2018-02 |
| HAPTO | +0,032 | −0,016 | +0,012 | −0,035 | +0,053* | +0,038 | +0,033* | +0,017 | 2017-07* | 2011-06 |
| PICO | +0,033 | +0,004 | +0,010 | −0,019* | +0,073 | +0,034 | +0,029* | −0,009 | 2018-02* | 2012-03* |
| PROCHLO | +0,867* | +0,154* | +0,805* | +0,091* | +0,190 | −0,013 | +0,118 | −0,085* | 2016-05* | 2012-01* |
| PROKAR | −0,021 | −0,057* | −0,036 | −0,072* | −0,031 | −0,048 | −0,068* | −0,086* | 2012-10* | 2016-04* |

**Costa ≤ 10 km, dnn, 2016-05:**

| PFT | MODIS L3 | MODIS L4 | VIIRS L3 | VIIRS L4 |
|---|---|---|---|---|
| GREEN | +0,567* | +0,100* | +0,528* | +0,056* |
| PICO | +0,487* | +0,062 | +0,452* | +0,022 |
| DIATO | −0,520* | −0,182* | −0,574* | −0,225* |
| PROCHLO | +2,013* | +0,353* | +1,937* | +0,271* |

**Lectura:**
- **L4 y L4@L3 dan el mismo salto en todos los casos** (diferencias ≤ 0,001). La cobertura espacial del L3 no explica la diferencia entre productos.
- **Píxeles fijos (tarea 1e):**
  - Con los píxeles con dato en ≥ 90 % de los meses (1.754 de 1.868 en la franja de 10 km; 4.431 de 4.546 en la de 25 km), los saltos cambian en ≤ 0,014.
  - Con los píxeles con dato en el 100 % de los meses (1.191 y 3.718), los saltos de 2016 con L3 son algo **mayores**: verdes +0,645 frente a +0,567 (MODIS) y +0,601 frente a +0,528 (VIIRS); picoplancton +0,557 frente a +0,487; Prochlorococcus +2,11 frente a +2,01.
  - El artefacto costero de 2016 no se debe a que cambie el conjunto de píxeles con dato.
- **Media de log10 frente a media lineal.** En la media de log10 del polígono, el salto de verdes de 2016 con L3 es pequeño (+0,02, n.s.). En la franja de 10 km es enorme (+0,57). El ×2,44 del manuscrito sale de la media lineal, que pondera los píxeles costeros de concentración alta.
- **La divergencia de 2018 es la misma con L3 y con L4** en diatomeas, microplancton y dinoflagelados.
- **El salto de 2016 en diatomeas, verdes, picoplancton y Prochlorococcus es mucho mayor con el L3 del manuscrito que con el L4 202611**, sobre todo en la costa. B.7 confirma con el L3 202611 que el artefacto de 2016 es de la versión vieja.
- **Fin de MERIS (2012-05, MODIS):** la diferencia GlobColour − dnn salta −0,060* en diatomeas con L3 y −0,054 (n.s.) con L4. La transición de MERIS deja, a lo sumo, un artefacto pequeño (≈ −13 %).

### B.4 ¿Cuánto del escalón de verdes ×2,44 queda en L3 − modelo?

Método del manuscrito: polígono, media lineal, escalón forzado en 2016-05 sobre todo el registro.
- **total** = escalón del L3;
- **cobertura** = escalón del modelo muestreado en los píxeles-mes del L3 − escalón del modelo en todos sus píxeles;
- **producto** = total − escalón del modelo muestreado en los píxeles-mes del L3.

| | MODIS dnn (2002-08 → 2024-12) | MODIS glm+SST | VIIRS dnn (2012-05 → 2024-12) | VIIRS glm+SST |
|---|---|---|---|---|
| Escalón del L3 (total) | +0,381 (×2,40) | +0,381 | +0,497 (×3,14) | +0,497 |
| Queda en L3 − modelo (producto) | **+0,441** | **+0,415** | **+0,416** | **+0,415** |
| Explicado por cobertura espacial | 0,000 | 0,000 | 0,000 | 0,000 |
| Modelo de un solo sensor (cambio estimado) | −0,060 [−0,085, −0,035] | −0,035 | +0,081 [+0,053, +0,108] | +0,082 |

- **Con MODIS, todo el escalón queda en L3 − modelo** (116 %, porque el modelo baja algo). **Con VIIRS, el 84 %.** La cobertura espacial no explica nada.
- **La cobertura temporal dentro del mes** (días válidos; −12 puntos en 2016-05) no se puede separar con un modelo mensual y queda dentro de "producto".
- **Con la serie de VIIRS, que empieza en 2012, el escalón forzado absorbe también las tendencias positivas de VIIRS** (§6, tendencias). El +0,08 de VIIRS no es un cambio en 2016.

Archivo: `decomposition_manuscript_steps_<sensor>.csv`.

### B.5 Reconstrucción desde 2002 y métricas de diatomeas (tarea 2)

**Control de extrapolación** (`eof_modisa_2012-05_2015-04\extrapolation_by_month.csv`, `fig_extrapolation.png`):
- Por mes se calculan dos cosas: la fracción de píxeles del polígono con EOF1–4 o SST fuera del rango 0,5–99,5 % del entrenamiento, y la sd epistémica mediana de la dnn (dispersión del ensamble).
- Un mes se marca si supera el máximo del año de prueba independiente (2015-05 → 2016-04): 13,2 % de píxeles fuera o sd epistémica de diatomeas de 0,017 log10.
- El umbral basado en el entrenamiento también se reporta, pero es demasiado estricto: esos meses son de la muestra y el ensamble coincide en ellos por construcción.

| Años | meses marcados | sd epistémica mediana (DIATO, log10) | % píxeles fuera de rango |
|---|---|---|---|
| 2002–2004 | 29 de 29 | 0,029–0,038 | 13–19 % |
| 2005–2007 | 25 de 36 | 0,023–0,031 | 5 % |
| 2008–2011 | 15 de 48 | 0,012–0,015 | 7–14 % |
| 2012–2019 | 10 de 96 | 0,004–0,012 | 4–7 % |
| 2020–2025 | 61 de 72 | 0,014–0,028 | 8–23 % |

- La sd epistémica crece al alejarse del entrenamiento en ambas direcciones. **2002–2007 es extrapolación**, sobre todo 2002–2004. 2008–2019 es confiable.
- Fuera de rango están sobre todo los EOF en diciembre-enero (23–26 % de los píxeles): florecimientos invernales que 2012–2015 no contiene. La SST casi nunca sale del rango.
- Desde 2020 se suma la degradación de MODIS.
- **Meses marcados antes de 2012-05 (70 de 117):** 2002-08 a 2005-07 completos; 2005-11 a 2006-07; 2006-09, 2006-12; 2007-01 a 2007-06, 2007-12; 2008-01, 02, 05, 06; 2009-12; 2010-01 a 03, 2010-12; 2011-01, 02, 06, 07, 11, 12; 2012-01.

**Métricas del manuscrito para diatomeas** (`ms_metrics\diatom_metrics.csv`). Polígono, media lineal, 2002 → 2024-12. Los modelos de un solo sensor empiezan en 2002-08.

| Serie | Pettitt | escalón (fecha, factor, p perm.) | cambio % 2005–09 → 2015–19 | ídem, solo meses no marcados* | 2008–11 → 2015–19 | amplitud estacional (antes/desde 2012) | composición diatomeas A → B | composición verdes A → B |
|---|---|---|---|---|---|---|---|---|
| GlobColour L3 (manuscrito) | 2012-11 | 2012-10, ×0,455, 0,002 | −59,2 % | −54,5 % | −59,4 % | −48,3 % | 28,1 → 10,1 % | 33,8 → 55,8 % |
| GlobColour L4 202611 | 2012-02 | 2008-07, ×0,772, 0,016 | −31,1 % | −24,5 % | −33,1 % | −21,5 % | 21,6 → 24,5 % | 36,3 → 34,4 % |
| **dnn MODIS** | **2012-08** | **2012-08, ×0,80, 0,002** | **−23,4 %** | **−20,1 %** | **−24,8 %** | **−12,1 %** | **18,6 → 18,3 %** | **35,1 → 33,8 %** |
| glm+SST MODIS | 2012-11 | 2012-11, ×0,85, 0,002 | −21,0 % | −19,5 % | −24,0 % | −18,3 % | 18,3 → 18,1 % | 35,6 → 34,3 % |

\* Estacionalmente balanceado: media de las medias por mes calendario. Los meses no marcados de 2005–2009 se concentran en verano-otoño, y sin balancear salían +1,6 % (artefacto estacional).

Composición: A = 2002-07 (o 2002-08) → 2011; B = 2017 → 2024.

- **Con la máscara de profundidad ≥ 50 m y ≥ 10 km del manuscrito** (10.033 px): dnn −30,3 % (balanceado sin meses marcados −25,3 %); escalón ×0,74 en 2012-08; composición de diatomeas 16,7 → 15,6 %. El L3 da −48,8 % (el manuscrito, −49 %).
- **Solo con ≥ 10 km de la costa** (11.823 px): dnn −26,9 %.
- **Hasta 2025-12:** mismas fechas. Escalón dnn ×0,81; amplitud −9,8 %; composición de diatomeas 18,6 → 18,6 %.
- **Composición del L3 en el periodo A** (28,1 %): no coincide con el 24,6 % del manuscrito, aunque las verdes sí (33,8 frente a 33,9 %). Posiblemente el manuscrito calculó la composición sobre el rectángulo (`pft_monthly_statistics.nc`); hay que revisarlo.

**MODIS frente a VIIRS en 2022–2025 (tarea 2f).**
- La diferencia log10(MODIS dnn) − log10(VIIRS dnn) de diatomeas en el polígono sube en 2022-01: ×1,09, p ajustada = 0,019. Es la deriva de MODIS, de unos +9 %.
- Con glm+SST no hay salto (×1,00).
- Sustituyendo MODIS por VIIRS desde 2022, la composición B de diatomeas queda en 17,9 % y el escalón de 2012 en ×0,82. Las conclusiones no cambian.

**Lectura:**
1. **La serie de un solo sensor reproduce un quiebre de diatomeas en 2012:** Pettitt en 2012-08 (dnn) o 2012-11 (glm+SST), igual al del manuscrito (2012-11).
2. **La magnitud es mucho menor:** −20 a −25 % frente a −59 %. El escalón es ×0,80–0,85 frente a ×0,46, y la reducción de la amplitud estacional es −12 a −18 % frente a −48 %.
3. **Esa magnitud no depende de los meses extrapolados:** −20 % sin ellos y −25 % comparando 2008–2011 con 2015–2019.
4. **La composición no cambia:** diatomeas 18,6 → 18,3 % y verdes 35,1 → 33,8 %. **Baja la biomasa, no la proporción.**
5. **Coincide con el modelo de Hirata del manuscrito** (−23 a −26 %, solo biomasa). La caída adicional de diatomeas y el aumento de verdes del L3 del manuscrito corresponden a la versión vieja del producto: en el L4 202611 la composición tampoco cambia (21,6 → 24,5 %).

### B.3b Modelos reentrenados con el L3 como maestro (tarea 1d)

L3 − L4 no es estable antes de 2016 (B.2), así que se reentrenaron los cinco modelos (glm, rf, dnn; glm y rf con SST) para MODIS y VIIRS. Se usó el L3 del manuscrito como maestro, con el mismo periodo 2012-05 → 2015-04 y la misma prueba 2015-05 → 2016-04.
- Antes de 2016 el L3 del manuscrito y el L3 202611 son idénticos (B.1). Por eso estos modelos sirven para las dos versiones.
- Tags: `eof_<sensor>_2012-05_2015-04_l3` y `_l3_sst`.
- Resultados en `C:\datos\goc-pft\results_l3teacher\`.

**R² en el año de prueba** (frente al L3; con maestro L4, frente al L4):

| PFT | MODIS dnn, maestro L3 | MODIS dnn, maestro L4 | MODIS glm+SST, maestro L3 | VIIRS dnn, maestro L3 |
|---|---|---|---|---|
| DIATO | 0,968 | 0,977 | 0,942 | 0,939 |
| GREEN | 0,974 | 0,981 | 0,958 | 0,965 |
| HAPTO | 0,972 | 0,960 | 0,944 | 0,959 |
| PROCHLO | 0,699 | 0,964 | 0,684 | 0,729 |
| PROKAR | 0,971 | 0,956 | 0,966 | 0,956 |

Con L3 como maestro, el R² es parecido: algo menor en diatomeas y verdes, algo mayor en haptofitas y PROKAR. La excepción es Prochlorococcus, cuyo R² baja a 0,70; el L3 diario promediado es más ruidoso que el L4 interpolado.

**Saltos de la diferencia GlobColour − dnn, polígono, desestacionalizada** (* = p ajustada < 0,05; "maestro L3/L4" = modelo entrenado con ese producto; "ref." = producto que se compara):

| PFT | fecha | maestro L3, ref. L3 | maestro L3, ref. L4 | maestro L4, ref. L3 | maestro L4, ref. L4 |
|---|---|---|---|---|---|
| DIATO | 2012-05 | −0,058* | −0,051* | −0,060* | −0,054 |
| DIATO | 2016-05 | −0,198 | +0,047 | −0,211* | +0,034 |
| DIATO | 2018-05 | +0,240* | +0,229* | +0,231* | +0,220* |
| MICRO | 2018-05 | +0,219* | +0,196* | +0,210* | +0,187* |
| DINO | 2018-05 | +0,192* | +0,126* | +0,184* | +0,118* |
| GREEN | 2016-05 | +0,023 | +0,037 | +0,020 | +0,034 |
| GREEN | 2018-05 | +0,113* | +0,065 | +0,108* | +0,060 |
| PROCHLO | 2016-05 | +0,851* | +0,138* | +0,867* | +0,154* |

- **En la costa ≤ 10 km y en `golfo_total`** las diferencias entre maestros también son ≤ 0,03. Ejemplos con MODIS en la costa: verdes en 2016 +0,557 frente a +0,567; diatomeas en 2016 −0,538 frente a −0,520.
- **Con VIIRS** las diferencias entre maestros son ≤ 0,015.
- **Descomposición del escalón de verdes ×2,44** (B.4), MODIS dnn: producto +0,448 frente a +0,441 y modelo −0,066 frente a −0,060.

**Métricas de diatomeas con los modelos entrenados con L3** (polígono, hasta 2024-12):

| Serie | Pettitt | escalón | cambio % 2005–09 → 2015–19 | sin meses marcados (balanceado) | 2008–11 → 2015–19 | amplitud | diatomeas A → B | verdes A → B |
|---|---|---|---|---|---|---|---|---|
| dnn MODIS, maestro L3 | 2012-11 | 2012-08, ×0,76 | −27,8 % | −24,7 % | −28,4 % | −25,3 % | 22,2 → 20,9 % | 34,5 → 33,5 % |
| glm+SST MODIS, maestro L3 | 2012-11 | 2012-11, ×0,82 | −24,6 % | −23,4 % | −24,4 % | −26,5 % | 22,4 → 21,8 % | 34,5 → 33,3 % |
| dnn MODIS, maestro L4 (B.5) | 2012-08 | 2012-08, ×0,80 | −23,4 % | −20,1 % | −24,8 % | −12,1 % | 18,6 → 18,3 % | 35,1 → 33,8 % |

Con la máscara de profundidad ≥ 50 m y ≥ 10 km, el dnn entrenado con L3 da −32,8 %, escalón ×0,70 en 2012-10 y diatomeas 19,4 → 17,5 %.

**Lectura:**
- **El maestro no cambia ningún salto en más de 0,03 log10**, ni la fecha del quiebre de 2012.
- Con L3 como maestro, el descenso de diatomeas es algo mayor (−25 a −28 % frente a −21 a −23 %) y la caída de la amplitud estacional también (−25 % frente a −12 %). La composición sigue casi estable (22 → 21 %).
- Esto es coherente con la deriva L3 − L4 de diatomeas antes de 2016 (B.2): el L3 enseña al modelo una relación Rrs → diatomeas algo más empinada.
- **Las conclusiones de B.3–B.5 se mantienen.**

### B.6 Pendiente

1. Revisar si la composición del manuscrito (24,6 % en el periodo A) se calculó sobre el rectángulo y no sobre el polígono (B.5).

### B.7 Versión frente a tipo de producto: L3 202611

Se descargó el L3 diario versión 202611 (`scripts/l3_01_download_monthly.py --version 202611`). Se leyó por HTTPS solo la caja del Golfo y se agregó a mensual igual que el del manuscrito. Se repitieron B.2–B.5 con ese archivo en lugar del L3 del manuscrito, con los mismos modelos entrenados con L4.

Resultados en `results_2002\l3_compare_202611\` y `results_2002\ms_metrics_l3v202611\`.

**Método del manuscrito, polígono (factor del escalón forzado):**

| PFT | fecha | L3 viejo (manuscrito) | L3 202611 | L4 202611 |
|---|---|---|---|---|
| GREEN | 2016-05 | **×2,44*** | ×0,90* | ×0,88* |
| PROCHLO | 2016-05 | **×8,95*** | ×0,73* | ×0,84* |
| DIATO | 2016-05 | ×0,49* | ×0,89* | ×1,07 |
| DIATO | 2012-05 | ×0,46* | ×0,69* | ×0,80* |
| DIATO | búsqueda | ×0,45* en 2012-10 | **×0,68* en 2012-03** | ×0,77* en 2008-07 (Pettitt 2012-02) |
| GREEN | búsqueda | ×2,44* en 2016-05 | ×0,76* en 2012-02 | ×0,74* en 2012-02 |

**Salto de L3 − L4 en 2016-05** (desestacionalizado, log10; * = p ajustada < 0,05):

| PFT | polígono, L3 viejo | polígono, L3 202611 | costa ≤ 10 km, L3 viejo | costa ≤ 10 km, L3 202611 |
|---|---|---|---|---|
| DIATO | −0,246* | +0,008 | −0,350* | +0,104* |
| GREEN | −0,013 | +0,005 | +0,473* | −0,025* |
| PICO | +0,029 | +0,002 | +0,431* | −0,018 |
| PROCHLO | +0,714* | −0,062* | +1,666* | −0,029* |

**¿Cuánto del escalón de verdes ×2,44 queda en L3 − modelo?** (método de B.4, polígono, dnn):
- MODIS: con el L3 viejo, total +0,381 y producto +0,441. Con el L3 202611, total −0,048 y producto +0,012.
- VIIRS: con el L3 viejo, producto +0,416. Con el L3 202611, −0,017.
- La cobertura vale 0,000 en todos los casos.

**Métricas de diatomeas del manuscrito, polígono, hasta 2024-12:**

| Serie | quiebre (búsqueda) | cambio % 2005–09 → 2015–19 | amplitud estacional | composición diatomeas A → B | composición verdes A → B |
|---|---|---|---|---|---|
| L3 viejo (manuscrito) | 2012-10, ×0,455 | −59,2 % | −48,3 % | 28,1 → 10,1 % | 33,8 → 55,8 % |
| **L3 202611** | **2012-03, ×0,684** | **−44,4 %** | **−36,6 %** | **28,1 → 26,1 %** | **33,8 → 34,4 %** |
| L4 202611 | 2008-07, ×0,772 | −31,1 % | −21,5 % | 21,6 → 24,5 % | 36,3 → 34,4 % |
| dnn MODIS | 2012-08, ×0,80 | −23,4 % | −12,1 % | 18,6 → 18,3 % | 35,1 → 33,8 % |

Con ≥ 10 km de la costa, el L3 202611 da −38,1 % y su búsqueda de escalón cae en 2008-07 (×0,75; Pettitt 2009-05).

**Lectura:**
1. **El escalón de verdes ×2,44, el de Prochlorococcus ×8,95 y el cambio de composición del manuscrito (diatomeas 28 → 10 %, verdes 34 → 56 %) son artefactos de la versión vieja del producto en el periodo OLCI.** El reprocesamiento 202611 los elimina tanto en L3 como en L4.
2. **El tipo de producto (L3 frente a L4) apenas importa en 2016.** Con la misma versión, L3 − L4 no salta en el polígono (|salto| ≤ 0,06) y en la costa queda en ≤ 0,10.
3. **La cobertura no explica el artefacto:** la cobertura del L3 es la misma en las dos versiones (−12 puntos en 2016-05 en ambas).
4. **Lo que sí distingue a L3 de L4 es una deriva lenta antes de 2016** en diatomeas y microplancton (−0,02 log10 por década en el polígono). Es la misma en ambas versiones, porque son idénticas antes de 2016.
5. **El descenso de diatomeas alrededor de 2012 sobrevive en todas las series, pero su magnitud depende del producto:** −44 % (L3 202611), −31 % (L4 202611) y −20 a −25 % (modelo de un solo sensor), frente al −59 % del manuscrito. Ninguna serie corregida muestra cambio de composición. **Baja la biomasa de diatomeas, no su proporción.**

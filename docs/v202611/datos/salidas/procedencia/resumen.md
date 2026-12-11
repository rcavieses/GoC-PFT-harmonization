# Procedencia de pft_monthly_statistics.nc

## Atributos del .nc

- `description`: Monthly statistics for PFT variables (Gulf of California 2000-2024, SPATIALLY FILTERED)
- `spatial_filter`: Shapefile polygon filter (Gulf of California): regionmarinamx.shp
- `filter_coverage`: 8.96% of original grid (13,928 points within Gulf of 155,520)
- `filter_pixels`: 13928
- `filter_bounds`: Lat: 20.40-31.81°N, Lon: 105.23-114.85°W (centros de píxel)
- `processed_date`: 2026-12-11T02:52:31.406469
- `original_file`: /home/atlantis/datos_v202611/raw/pft_golfo_california_2000_2024_v202611.nc
- `statistics`: mean, std, min, max (calculated across latitude and longitude AFTER FILTERING)

## Máscaras

- polígono (`regionmarinamx.shp`): 13928 píxeles
- rectángulo (`GULF_OF_CALIFORNIA_BOUNDS` = {'lon_min': -117.0, 'lon_max': -102.0, 'lat_min': 18.0, 'lat_max': 33.0}): 129600 píxeles
- malla completa: 155520 píxeles

## Comparación

| mes     | variable   |   valor_nc |   media_poligono |   dif_poligono |   dif_rel_poligono_pct |   media_rectangulo |   dif_rectangulo |   dif_rel_rectangulo_pct |
|:--------|:-----------|-----------:|-----------------:|---------------:|-----------------------:|-------------------:|-----------------:|-------------------------:|
| 2010-06 | CHL        |  0.625531  |        0.625531  |              0 |                      0 |          0.362714  |      -0.262817   |                 -42.015  |
| 2010-06 | DIATO      |  0.0507913 |        0.0507913 |              0 |                      0 |          0.1245    |       0.0737089  |                 145.121  |
| 2010-06 | GREEN      |  0.124352  |        0.124352  |              0 |                      0 |          0.070823  |      -0.0535293  |                 -43.0465 |
| 2003-01 | CHL        |  1.09973   |        1.09973   |              0 |                      0 |          0.424373  |      -0.675354   |                 -61.4111 |
| 2003-01 | DIATO      |  0.318488  |        0.318488  |              0 |                      0 |          0.0978347 |      -0.220653   |                 -69.2815 |
| 2003-01 | GREEN      |  0.30471   |        0.30471   |              0 |                      0 |          0.120788  |      -0.183922   |                 -60.3598 |
| 2020-08 | CHL        |  0.499723  |        0.499723  |              0 |                      0 |          0.299224  |      -0.200499   |                 -40.1221 |
| 2020-08 | DIATO      |  0.0418671 |        0.0418671 |              0 |                      0 |          0.0320367 |      -0.00983042 |                 -23.4801 |
| 2020-08 | GREEN      |  0.100316  |        0.100316  |              0 |                      0 |          0.0658683 |      -0.0344481  |                 -34.3395 |

# Verificación de pronósticos

El módulo `src/lnm/verification.py` compara pronósticos archivados con observaciones canónicas independientes. No descarga ni fabrica observaciones. La evaluación solo acepta referencias `station_observation` con identidad de estación, hora válida, variable y unidad idénticas; excluye calidad `suspect` y `rejected`. Reanálisis, satélite, radar y pronósticos no son verdad de referencia.

## Archivo de pronósticos\n\n` scripts/descargar_pronosticos_historicos.py` descarga del producto Previous Runs de Open-Meteo las anticipaciones fijas de 1 a 7 días para una estación de referencia y un modelo. Los pronósticos son valores de grilla consultados en las coordenadas de la estación, no mediciones de esa estación.\n\n```bash\npython scripts/descargar_pronosticos_historicos.py --station-id ID_ESTACION --latitude -28.05 --longitude -56.02 --model ecmwf_ifs025 --output data/forecast_runs.json\n```\n\nDebe proporcionarse un ID estable de una estación real; el repositorio no inventa ese identificador. El offset fijo no es el timestamp exacto de inicialización de una corrida.\n\n## Formato de entrada

Ambos archivos pueden ser listas JSON o documentos con una clave `records`. Los pronósticos requieren `observation_kind: forecast`, `model`, `variable`, `value`, `unit`, `valid_time`, `issued_at` o `lead_hours`, y ``location.station_id` o `location.verification_station_id`. Las observaciones siguen el contrato canónico y deben incluir `observation_kind: station_observation`, `time_start`, `quality.flag` y `location.station_id`.

La pareja se forma por estación, variable, instante válido normalizado a UTC y unidad exacta. Si no existe exactamente una observación elegible, el pronóstico se excluye del score. No se interpolan estaciones ni grillas.

## Métricas

Para variables continuas se informan sesgo (pronóstico menos observado), MAE y RMSE. Para precipitación se agrega una tabla de contingencia con umbral configurable (1 mm por defecto), POD, FAR y CSI. Las métricas sin denominador se devuelven como `null`, nunca como cero.

## Ejecución

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_verification.py' -v
python scripts/verificar_pronosticos.py --forecasts forecast_records.json --observations station_observations.json --output verification_report.json
```

Los resultados son descriptivos de los pares disponibles. Siempre deben publicarse junto con cantidad de muestras, modelo, horizonte y período. Una localidad sin observaciones elegibles no produce métricas. Virasoro puede utilizarse como primer sitio de validación, pero no se extrapolan sus resultados a Argentina.

## Archivo histórico de pronósticos

Open-Meteo ofrece archivos distintos para preguntas distintas: Historical Forecast compone una serie continua con las primeras horas de sucesivas corridas; Previous Runs devuelve series por anticipación fija; Single Runs preserva cada corrida individual y su horizonte completo. Para reconstruir exactamente qué se sabía en una hora de decisión se debe preferir Single Runs cuando el modelo y la fecha estén archivados. No debe confundirse ninguno de estos productos con observaciones locales. Ver [Historical Forecast API](https://open-meteo.com/en/docs/historical-forecast-api), [Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api) y [Single Runs API](https://open-meteo.com/en/docs/single-runs-api).

Este módulo implementa el scoring; la adquisición, retención y normalización de corridas históricas y la incorporación de observaciones de estaciones verificadas siguen siendo pasos operativos separados.

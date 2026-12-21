# Motor predictivo multimodelo y contexto histórico

## Qué calcula

El explorador consulta tres modelos numéricos por separado para la localidad seleccionada: ECMWF IFS, NOAA GFS Seamless y DWD ICON Seamless. Para cada fecha combina las salidas disponibles y presenta:
- Media del ensemble para precipitación y temperaturas.
- Rango mínimo–máximo entre modelos, como medida de dispersión intermodelo.
- Normal diaria ERA5 1991–2020 para el mismo mes y día del calendario.
- Anomalía descriptiva entre la media del ensemble y la normal histórica.

La tabla principal conserva la salida del modelo seleccionado y el detalle horario. Las tablas adicionales permiten comparar las tres fuentes y observar dónde coinciden o divergen.

## Cómo utiliza el histórico

La referencia histórica se consulta desde Open-Meteo Archive API con ERA5 para 1991–2020 y las coordenadas elegidas. Para cada día pronosticado, se calcula la media de los valores diarios disponibles para el mismo día calendario en los años de la normal. Se comparan precipitación y temperatura máxima; si el proveedor no devuelve el histórico, el pronóstico sigue disponible y la anomalía queda sin calcular.

## Qué no afirma

Este motor no entrena un modelo propio de aprendizaje automático, no produce una probabilidad calibrada a partir del rango intermodelo y no demuestra habilidad predictiva. La normal climatológica es una referencia de contexto, no un pronóstico. La precisión real se mide con el archivo de corridas Previous Runs y el motor de verificación, únicamente cuando existen observaciones de estación con identidad, variable, instante y unidad compatibles y calidad aceptada.

## Archivo y verificación

El workflow diario conserva Previous Runs de ECMWF, GFS e ICON para el punto territorial de Virasoro y la referencia SIGA documentada. Los pronósticos se mantienen separados de observaciones. El verificador calcula sesgo, MAE y RMSE; para precipitación añade POD, FAR y CSI. Si no hay pares elegibles, publica el estado `awaiting_quality_controlled_station_pairs` sin métricas inventadas.

## Fuentes

- Open-Meteo Forecast API: https://open-meteo.com/en/docs
- Open-Meteo Historical Weather API: https://open-meteo.com/en/docs/historical-weather-api
- Open-Meteo Previous Runs API: https://open-meteo.com/en/docs/previous-runs-api
- ERA5: https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels

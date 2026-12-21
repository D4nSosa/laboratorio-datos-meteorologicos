# Archivo y verificación de pronósticos multimodelo

## Archivo

`scripts/archivar_pronosticos_referencia.py` consulta Previous Runs de Open-Meteo para los modelos configurados en `research/forecast/reference-points.json` y conserva los registros por ubicación, modelo, variable, anticipación fija y hora válida.

Ubicaciones iniciales:
- Gobernador Virasoro: punto geográfico de referencia (-28.5360, -57.1732), explícitamente no estación.
- Ituzaingó: estación SIGA-INTA A872971 (-27.54, -56.58), tomada del catálogo archivado.

Modelos solicitados: ECMWF IFS, NOAA GFS Seamless y DWD ICON Seamless. Cada consulta puede fallar por disponibilidad de modelo o API; los errores se conservan en `latest_run_batch.failed_queries` y no se rellenan con otro modelo.

El workflow `.github/workflows/archivar-pronosticos-multimodelo.yml` está programado diariamente. Los registros son pronósticos de grilla muestreados en coordenadas; no son observaciones. La API Previous Runs entrega offsets fijos de 1 a 7 días y no se debe presentar ese offset como hora exacta de inicialización.

## Verificación

`scripts/evaluar_pronosticos_archivados.py` contrasta los pronósticos archivados contra observaciones canónicas de estación que tengan calidad aceptada. El emparejamiento exige:
- Identidad exacta de estación.
- Misma variable, instante válido y unidad.
- Una única observación de referencia.
- Bandera de calidad elegible.

Se calculan sesgo, MAE y RMSE; para precipitación también POD, FAR y CSI con umbral documentado. El punto de Virasoro no participa como estación. Si no existen pares elegibles, el informe queda en `awaiting_quality_controlled_station_pairs` y no publica métricas.

La ingesta AgroClima mantiene `quality.flag=unchecked`. Por eso sus datos no se utilizan como verdad de referencia hasta una validación independiente. La estación SIGA A872971 requiere que se integre una serie de observaciones con ese mismo identificador y unidades verificadas antes de producir métricas locales.

## Ejecución local

```bash
python scripts/archivar_pronosticos_referencia.py
python scripts/evaluar_pronosticos_archivados.py
```

La CI valida código y pruebas. La operación programada y la evaluación real requieren workflows activos en `main`, conectividad a proveedores y pares observacionales elegibles.


## Pronóstico experimental por analogías históricas

La interfaz incorpora un segundo enfoque, independiente del pronóstico numérico: compara los últimos siete días del estado atmosférico modelado por Open-Meteo con ventanas históricas de ERA5 (1991–2020), selecciona hasta 30 situaciones análogas y resume la precipitación y temperatura de los siete días posteriores mediante mediana, percentiles 10–90 y frecuencia de precipitación diaria igual o superior a 1 mm.

El resultado se contrasta día a día con el pronóstico numérico seleccionado. La condición inicial reciente proviene de Open-Meteo, no de una estación de superficie. Los análogos son reanálisis históricos, no observaciones independientes. El método es experimental: todavía no se publica como pronóstico validado ni se recomienda para decisiones críticas. Antes de elevar su estado se requiere backtesting temporal fuera de muestra, comparación contra climatología simple y modelos numéricos, y evaluación de sesgo, MAE, RMSE, Brier score y calibración de probabilidades por horizonte y región.

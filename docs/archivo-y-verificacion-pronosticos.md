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

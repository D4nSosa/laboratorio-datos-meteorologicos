# Observatorio meteorológico en tiempo casi real

## Alcance de la primera integración

La interfaz pública incorpora un panel de vigilancia visual para Sudamérica austral que combina:

- RainViewer: manifiesto público de cuadros de radar compuesto. El panel muestra la hora del cuadro más reciente y calcula su antigüedad; cobertura parcial y mosaico cualitativo.
- NOAA GOES-19 ABI: comprobación de accesibilidad de GeoColor y visor sectorial de NOAA para GeoColor, bandas 13, 8, 11 y 2.
- NOAA GOES-19 GLM: producto sectorial Flash Extent Density (FED3) sobre GeoColor. Representa extensión/densidad de flashes por celda y ventanas temporales, no localizaciones individuales de descargas.
- NASA GPM IMERG Early: fuente de precipitación casi en tiempo real, con latencia mínima nominal cercana a cuatro horas y resolución aproximada de 0,1°/30 minutos. La extracción automatizada de PPS/GES DISC no se declara operativa en esta primera integración.

## Radar de Ituzaingó (RMA19)

Se informó públicamente una interrupción del RMA19 el 9 de diciembre de 2026. El Laboratorio no dispone de telemetría ni endpoint oficial verificado para determinar su estado actual. Por eso la interfaz lo marca como no verificado y enlaza al visor SMN y a la documentación SINARAME. No se debe inferir que sigue fuera de servicio ni que fue restablecido sin una comprobación actual.

## Qué significa «tiempo casi real»

- RainViewer: se utiliza la marca temporal del cuadro y se informa su antigüedad; una respuesta exitosa no demuestra cobertura sobre cada localidad.
- GOES-19 ABI: las imágenes sectoriales se publican aproximadamente cada diez minutos cuando el servicio está disponible. La hora de adquisición debe leerse en el producto NOAA.
- GOES-19 GLM FED: producto agregado por celdas/ventanas, con cadencia aproximada de cinco minutos. No es una red terrestre de rayos.
- GPM IMERG Early: estimación multisatélite con latencia mínima nominal de unas cuatro horas; no es instantánea ni una medición de superficie.

## Límites de esta etapa

La integración permite observación visual y comprobación de disponibilidad. Todavía no calcula polígonos automáticos de tormenta, trayectorias de celdas, acumulados locales subdiarios de lluvia ni alertas propias. Para detección algorítmica reproducible se necesita acceso estable a datos originales (por ejemplo, volúmenes/tiles de radar y productos GLM), procesamiento geoespacial, control de calidad, persistencia de eventos y evaluación frente a observaciones independientes. Las alertas oficiales corresponden al SMN.

## Fuentes

- NOAA GOES sector austral: https://www.star.nesdis.noaa.gov/GOES/sector.php?sat=G19&sector=ssa
- NOAA GLM FED: https://www.star.nesdis.noaa.gov/GOES/sector_band.php?band=EXTENT3&length=24&sat=G19&sector=ssa
- NASA GPM IMERG: https://gpm.nasa.gov/data/imerg
- RainViewer API: https://api.rainviewer.com/public/weather-maps.json
- SMN radares: https://www.smn.gob.ar/radares
- SINARAME: https://www.argentina.gob.ar/obras-publicas/recursos-hidricos/sistema-nacional-de-radares-meteorologicos-sinarame

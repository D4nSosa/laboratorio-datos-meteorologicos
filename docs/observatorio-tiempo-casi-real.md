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

La integración permite observación visual y comprobación de disponibilidad. El panel de alertas permite consultar el snapshot vigente y buscar documentos/revisiones por mes; las geometrías CAP disponibles (polígonos y círculos) se dibujan como capa oficial independiente en el mapa nacional. El centro nacional añade una secuencia de radar RainViewer con cuadros recientes y nowcast, estaciones AgroClima georreferenciadas con consulta de observaciones subdiarias, potencial convectivo de Open-Meteo a seis horas y consulta del archivo CAP oficial del SMN. La antigüedad de cada observación se calcula desde su hora de medición. Todavía no calcula polígonos automáticos de tormenta ni trayectorias de células a partir de reflectividad cruda. El trazado manual es una herramienta de análisis asistido, no una alerta ni una observación instrumental. La secuencia RainViewer permite seguir visualmente la evolución, pero no equivale a un algoritmo de seguimiento de células. Para detección algorítmica reproducible se necesita acceso estable a reflectividad original georreferenciada y productos GLM, procesamiento geoespacial, segmentación y asociación temporal de núcleos, control de calidad, persistencia de eventos y evaluación frente a observaciones independientes. RainViewer ofrece su API pública gratuita para uso personal/educativo y sin SLA; el uso comercial o de alto volumen requiere acordar condiciones con el proveedor. Las alertas oficiales corresponden al SMN.

## Fuentes

- NOAA GOES sector austral: https://www.star.nesdis.noaa.gov/GOES/sector.php?sat=G19&sector=ssa
- NOAA GLM FED: https://www.star.nesdis.noaa.gov/GOES/sector_band.php?band=EXTENT3&length=24&sat=G19&sector=ssa
- NASA GPM IMERG: https://gpm.nasa.gov/data/imerg
- RainViewer API: https://api.rainviewer.com/public/weather-maps.json
- SMN radares: https://ws2.smn.gob.ar/radar
- SINARAME: https://www.argentina.gob.ar/obras-publicas/recursos-hidricos/sistema-nacional-de-radares-meteorologicos-sinarame

## Centro nacional de vigilancia

El módulo storm-operations.js representa el inventario AgroClima georreferenciado a escala nacional y consulta lecturas recientes de una muestra espacialmente distribuida de hasta doce estaciones para limitar solicitudes. La muestra se elige por proximidad a una malla de referencia sobre Argentina; no implica cobertura uniforme, disponibilidad simultánea ni representatividad estadística. Cuando hay al menos dos observaciones separadas entre dos y cuatro horas, también informa la tendencia de presión, sin convertirla por sí sola en una alerta. La red INTA-SIGA del mapa principal conserva su función de catálogo y cobertura histórica; no se declara como telemetría en vivo. El modelo Open-Meteo se consulta por coordenadas de estaciones y presenta CAPE, probabilidad de tormenta, precipitación y ráfagas para las próximas seis horas como contexto modelado, nunca como observación. El radar RainViewer ofrece los cuadros pasados y los cuadros nowcast cuando el proveedor los publica.

La ingesta CAP archiva documentos y revisiones mensuales. Los mensajes Update y Cancel se aplican para evitar mantener vigentes avisos que el emisor reemplazó o canceló. La ingesta se ejecuta mediante GitHub Actions cada 15 minutos una vez habilitada en la rama principal. Hasta que la primera ejecución tenga éxito, el snapshot se identifica explícitamente como pendiente.


La consulta de alertas distingue `ok`, `partial`, `unavailable` y `pending_first_ingestion`. Si ninguna fuente responde, la interfaz declara el estado desconocido en lugar de mostrar una lista vacía como si no hubiera alertas. `last_checked_at` permite conocer la última consulta; para evitar publicaciones innecesarias, el heartbeat se versiona como máximo cada hora cuando no hay cambios, mientras que los cambios de avisos o disponibilidad se publican de inmediato.


## Alcance territorial nacional

La vigilancia se diseña para toda Argentina. El mapa presenta estaciones AgroClima georreferenciadas de distintas provincias y las alertas oficiales CAP se consultan sin un filtro fijo por Corrientes o Misiones. El radar compuesto RainViewer mantiene la cobertura real que publica el proveedor y puede dejar regiones fuera; GOES-19 ABI/GLM ofrece una vista satelital de Sudamérica, no una observación terrestre puntual. Los productos de precipitación y los modelos globales pueden cubrir áreas más amplias, pero conservan su resolución, latencia y naturaleza de estimación o pronóstico. Virasoro funciona como primer punto de validación local, no como centro geográfico ni límite de operación.


## Ingesta de observaciones oficiales SMN

El endpoint público `https://ws.smn.gob.ar/map_items/weather` devuelve reportes actuales de las estaciones oficiales con coordenadas, temperatura, humedad, presión, visibilidad, viento y un campo de actualización del proveedor. El centro nacional lo consulta directamente para representar la red disponible y selecciona una muestra espacial distribuida de estaciones SMN para añadir contexto de pronóstico por coordenadas. Además, `scripts/ingestar_observaciones_smn.py` normaliza los reportes con timestamp interpretable al esquema canónico y el workflow `ingesta-observaciones-smn.yml` archiva un snapshot cada 15 minutos. Los valores que no tienen timestamp interpretable se excluyen de la serie temporal en lugar de asignarles una hora artificial. Los registros quedan `unchecked`: la publicación por el SMN no reemplaza el control independiente de calidad, y los campos ausentes no se convierten en cero.

El endpoint es un reporte actual por estación; no garantiza cadencia uniforme, variables completas ni telemetría de cada estación del inventario. La muestra de AgroClima continúa como fuente adicional, mientras que INTA-SIGA conserva sus series históricas y metadatos sin ser presentada como telemetría actual. El centro integra además radar RainViewer, imágenes GOES-19 ABI, GLM, alertas oficiales CAP y contexto numérico Open-Meteo. Cada fuente mantiene su propia hora, resolución, cobertura y naturaleza.

## Red nacional de estaciones y calidad de observación

El inventario de estaciones se administra por red y por identificador de origen. Se incorporó el registro federado de SMN, INTA-SIGA, AgroClima, redes provinciales/sectoriales y CRC-SAS, con distinción entre datos públicos, históricos, autenticados y conectores pendientes. Consultar [Red nacional de observaciones meteorológicas](red-nacional-estaciones.md) y el catálogo [redes-estaciones.json](datos/redes-estaciones.json).

La auditoría AgroClima revisa cada ficha del inventario con concurrencia limitada y guarda HTTP, timestamp más reciente, frescura, provincia publicada y cadencia muestral. El catálogo INTA-SIGA se descubre dinámicamente desde el script público de SIGA y conserva metadatos y rangos de series. Ninguna de estas comprobaciones certifica calibración, mantenimiento o representatividad de la estación. Los snapshots iniciales permanecen marcados como pendientes hasta la primera ejecución exitosa de GitHub Actions.

# Laboratorio de Datos Meteorológicos

**Observación, análisis e investigación de fenómenos meteorológicos y su contexto territorial.**

El Laboratorio de Datos Meteorológicos es un proyecto abierto de investigación y desarrollo iniciado desde Gobernador Virasoro, Corrientes, Argentina. Su propósito es reunir, explorar y analizar información meteorológica de distintas escalas para formular preguntas, contrastar evidencia y documentar hallazgos reproducibles.

El alcance de exploración es nacional desde el diseño: se combinan redes de estaciones argentinas con productos satelitales y modelos de cobertura regional o global. La disponibilidad real depende de cada variable, fuente, período, resolución y territorio; una grilla nacional no equivale a una red nacional de observaciones puntuales.

**Sitio público:** [Explorador interactivo](https://d4nsosa.github.io/laboratorio-datos-meteorologicos/explorador-interactivo.html)

## Qué investigamos

El trabajo se organiza alrededor de preguntas que pueden abordarse con las capacidades existentes:

- Cómo varían las precipitaciones entre años, estaciones y regiones.
- Dónde existen registros meteorológicos y qué continuidad temporal tienen.
- Qué diferencias aparecen entre mediciones de estaciones, agregados territoriales, estimaciones satelitales y reanálisis.
- Cómo evolucionan la nubosidad, el viento, la humedad, la presión y la precipitación en distintas escalas.
- Cómo caracterizar sistemas convectivos y episodios de tiempo severo mediante satélite, actividad eléctrica, radar y perfiles atmosféricos cuando haya datos disponibles.
- Qué contexto meteorológico e hidrológico acompaña a crecidas, anegamientos y sequías.
- Qué relaciones estadísticas pueden explorarse entre precipitación, estacionalidad e índices de variabilidad climática como ENSO.

Estas preguntas no anticipan resultados. Cada conclusión debe estar respaldada por datos identificables, un método explícito y una revisión de sus limitaciones.

## El laboratorio hoy

La interfaz pública reúne las siguientes capacidades existentes:

- **Panorama e investigación de precipitaciones:** primera referencia de 35 años de ERA5 para la celda de grilla próxima a Gobernador Virasoro (1991–2025), con totales anuales, climatología mensual y lectura descriptiva.
- **Exploración de series:** filtros temporales, anomalías y acumulados de la serie anual archivada.
- **Registros diarios de Corrientes:** explorador del conjunto publicado por el Departamento de Economía Agraria. El snapshot archivado contiene 5.186 filas, 25 departamentos y fechas entre 2023-01-01 y 2026-10-25; no incluye registros diarios etiquetados explícitamente como Virasoro.
- **Mapa atmosférico nacional:** catálogos INTA-SIGA y AgroClima, límites provinciales IGN/Georef, puntos de muestreo meteorológico sobre el territorio continental y agregados provinciales. Permite consultar campos de pronóstico a 7 días e históricos ERA5 por períodos de hasta 90 días, con precipitación, nubosidad, viento máximo y temperatura máxima; el pronóstico agrega CAPE y probabilidad de tormenta eléctrica.
- **Vigilancia de precipitación:** capa animada de radar compuesto RainViewer con hasta dos horas de cuadros recientes; incluye atribución, escala temporal y advertencia de cobertura parcial. Se enlazan los visores oficiales de radar del SMN y SINARAME.
- **Vigilancia satelital:** GOES-19 GeoColor en Panorama y secuencia ABI de NOAA para el sur de Sudamérica, con selección de canales infrarrojos, vapor de agua y visible.
- **Conjuntos y consulta histórica:** consultas por coordenadas/localidad con ERA5, desde 1940, variables de precipitación, temperatura, humedad, nubosidad, presión, punto de rocío y viento; pronóstico multimodelo de hasta 16 días con variables diarias y horarias, con diagnósticos convectivos como CAPE y probabilidad de tormenta cuando están disponibles. La cobertura de estaciones se consulta por catálogo y fuente.
- **Centro de operaciones:** catálogo de fuentes, estado de integración, cobertura, resoluciones y limitaciones. Informa arquitectura y estado de investigación; no es un monitor en tiempo real.

### Datos archivados y advertencias

- La serie ERA5 de Virasoro contiene 35 años completos (1991–2025) para una celda de reanálisis centrada en -28,00 / -56,00. Es una representación de grilla, no una medición puntual de pluviómetro.
- El repositorio conserva un consolidado comunitario atribuido a SIGA-INTA con 1.177.258 filas y un catálogo de 182 estaciones. La integridad del archivo no demuestra calibración, homogeneidad ni validación instrumental. Hay claves estación-fecha repetidas que requieren tratamiento antes de producir estadísticas definitivas.
- El snapshot provincial de Corrientes contiene registros diarios y mensuales con cobertura desigual. Los agregados departamentales no son equivalentes a mediciones puntuales.
- El conector de AgroClima consulta observaciones publicadas por estación. Su ventana reciente no reemplaza un archivo histórico diario de precipitaciones.
- GOES-19 ABI GeoColor y la secuencia sectorial ABI de NOAA ya se muestran en la interfaz; el visor permite seleccionar bandas visibles e infrarrojas. GLM FED ya se muestra en el visor NOAA para el sector sur de Sudamérica. INA/DSIyAH dispone de un adaptador de consulta directa de series que requiere un `seriesId` válido; la selección y validación sistemática de series sigue pendiente. GPM IMERG, CHIRPS, radiosondeos y SNIH permanecen documentados o en evaluación, sin integración completa.
- RainViewer aporta una capa radar compuesta con cobertura parcial; no equivale a la red oficial completa. El visor del SMN y el visor SINARAME se ofrecen como referencias oficiales externas, todavía sin ingestión propia de sus productos.
- La capa provincial se calcula con puntos de muestreo aproximados de 1° dentro de polígonos IGN/Georef. No es una grilla nativa de modelo, una interpolación ni un promedio areal oficial. Los puntos válidos y las provincias sin muestra se explicitan.

## Cómo trabajamos

1. **Pregunta primero.** Definimos qué fenómeno, territorio, período y escala temporal necesitamos estudiar.
2. **Procedencia.** Identificamos organismo, producto, versión, fecha de consulta, licencia y URL original.
3. **Cobertura.** Revisamos coordenadas, resolución, frecuencia, períodos incompletos, faltantes y cambios de estación.
4. **Calidad.** Separamos integridad técnica, controles automáticos y validación meteorológica. Son niveles distintos.
5. **Análisis reproducible.** Conservamos scripts, fórmulas, decisiones de limpieza y archivos derivados.
6. **Interpretación prudente.** Distinguimos observaciones, estimaciones, reanálisis, modelos, hipótesis y conclusiones.
7. **Revisión.** Los hallazgos se actualizan cuando aparecen nuevos datos o evidencia que modifica la interpretación.

No convertimos datos faltantes en cero, no inventamos mediciones y no presentamos una salida experimental como pronóstico validado. La plataforma no sustituye los sistemas oficiales de alerta.

## Líneas de investigación

| Línea | Pregunta principal | Estado |
|---|---|---|
| [Precipitaciones en Gobernador Virasoro](investigaciones/01-precipitacion-virasoro/README.md) | ¿Qué muestran las referencias históricas y la serie ERA5 del entorno local? | Primera fase documental y descriptiva procesada; falta una serie primaria continua y homogénea. |
| Comparación provincial y regional | ¿Cómo se distribuyen las variables atmosféricas entre zonas comparables? | Parte del alcance nacional; se implementará por fuente, variable y disponibilidad espacial, sin una secuencia territorial obligatoria. |
| [Exploración meteorológica nacional](investigaciones/03-contexto-nacional/README.md) | ¿Cómo varían los patrones atmosféricos entre regiones, provincias y localidades? | Alcance geográfico nacional; integración de capas y agregados en desarrollo según fuente y variable. |
| [Lluvia y variabilidad climática](investigaciones/04-lluvia-y-variabilidad-climatica/README.md) | ¿Qué asociaciones aparecen con ENSO y otros indicadores? | Pendiente de series compatibles y evaluación estadística. |
| Atmósfera y sistemas convectivos | ¿Cómo evolucionan nubosidad, viento, precipitación y actividad eléctrica en distintos episodios? | GOES-19 ABI, GLM FED y radar compuesto RainViewer disponibles; la ingesta directa de productos SINARAME sigue pendiente de integración. |

## Documentación principal

- [Arquitectura y componentes](docs/arquitectura-lnm.md)
- [Fuentes y metodología](fuentes/fuentes_y_metodologia.md)
- [Actualización de fuentes meteorológicas e hidrológicas — 6 de noviembre de 2026](fuentes/actualizacion_fuentes_meteorologicas_hidrologicas_2026-11-06.md)
- [Catálogo público de fuentes](docs/datos/catalogo-fuentes.json)
- [Auditoría técnica y de datos](investigaciones/auditoria-tecnica-datos-2026-10-29.md)
- [Cierre de estabilización y estado de respuestas — 7 de noviembre de 2026](investigaciones/cierre-estabilizacion-2026-11-07.md)
- [Conector AgroClima en Vercel](docs/agroclima-vercel.md)
- [Observatorio meteorológico en tiempo casi real](docs/observatorio-tiempo-casi-real.md) · [Red nacional de estaciones](docs/red-nacional-estaciones.md)
- [Catálogo nacional de fenómenos](docs/datos/catalogo-fenomenos.json) · [Marco de investigación meteorológica e hidrometeorológica](docs/investigacion-fenomenos-nacionales.md)
- [Archivo y criterios de revisión de eventos](research/events/README.md)
- [Contrato canónico de observaciones](schemas/observation-record.schema.json) · [Catálogo de observaciones](research/observations/catalog.json)
- [Entorno experimental de investigación neuronal](research/neural/README.md)

### Verificación de pronósticos\n\nEl flujo experimental descarga pronósticos históricos por anticipación fija y compara esos pronósticos archivados con observaciones de estación que tengan control de calidad aceptable, misma estación, variable, instante válido y unidad. Informa sesgo, MAE, RMSE y, para precipitación, POD/FAR/CSI con umbral explícito. No utiliza ERA5 ni satélite como observaciones de verdad. Ver [metodología y ejecución](docs/verificacion-pronosticos.md).\n\n## Desarrollo y validación

El frontend público estático vive en `docs/` y se publica mediante GitHub Pages. Vercel aloja endpoints API; no es una segunda copia del frontend.

Requisitos principales: Python 3.12 y Node.js para comprobaciones del sitio.

```bash
python -m pip install -r requirements.txt
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m lnm sources
PYTHONPATH=src python -m lnm events
PYTHONPATH=src python -m lnm phenomena
PYTHONPATH=src python -m lnm observations
node --check docs/assets/js/laboratorio-nacional.js
node --check docs/assets/js/lnm-center.js
```

Las dependencias de aprendizaje automático están separadas en `requirements-neural.txt` y no forman parte del flujo de publicación del sitio.

## Autoría y uso

Proyecto personal de **DAN SOSA**, desde Gobernador Virasoro, Corrientes, Argentina.

Sitio personal: https://dansosa.vercel.app

La licencia MIT de la raíz aplica al código original de este repositorio, no a datos, imágenes, documentos ni materiales de terceros. Cada fuente conserva sus propias condiciones de uso y atribución.


## Consulta histórica canónica

Se incorpora una consulta reproducible sobre `research/observations/catalog.json` que conserva cada registro y su procedencia, sin mezclar estaciones con satélite, radar, reanálisis o pronósticos:

```bash
PYTHONPATH=src python -m lnm.cli historical \
  --variable precipitation \
  --start 2026-01-01T00:00:00Z \
  --end 2026-01-31T23:59:59Z
```

Para consultar un identificador de estación que ya figure en los registros, agregar `--station-id IDENTIFICADOR_EXISTENTE`. Se puede seleccionar otro catálogo mediante `--path`. La consulta excluye registros inválidos, conserva unidades y banderas de calidad, no interpola huecos y no interpreta una consulta vacía como precipitación cero. Ver [documentación de consulta histórica](docs/consulta-historica-canonica.md).

Esta capacidad consulta los registros presentes en el catálogo; no descarga automáticamente nuevas fuentes ni implica que la cobertura histórica nacional esté completa.


## Los tres motores del laboratorio

El Laboratorio integra tres circuitos distintos y conserva el tipo de evidencia de cada uno:

- **Histórico:** consulta canónica de observaciones recientes de SMN y AgroClima, registros regionales diarios de Corrientes y totales anuales ERA5 para la celda de Virasoro. Los archivos CHIRPS, GPM, NASA POWER, INA, IGRA y el consolidado INTA-SIGA se mantienen con su resolución, procedencia y semántica; solo se normalizan variables con unidades verificadas. Los registros de estación no se confunden con reanálisis, satélite ni reportes regionales.
- **Tiempo real:** el centro nacional combina reportes actuales de la red oficial SMN, una muestra espacial distribuida de estaciones AgroClima, radar compuesto RainViewer, satélite GOES-19 ABI/GLM, alertas oficiales SMN CAP y contexto modelado Open-Meteo. Los reportes SMN y AgroClima se consultan directamente desde el mapa en tiempo casi real; un workflow combinado archiva snapshots canónicos una vez al día para el histórico, evitando generar despliegues por cada refresco. INTA-SIGA y las demás redes sin telemetría pública validada se muestran como catálogo/archivo, no como sensores en vivo. Los valores de estación permanecen `unchecked` hasta control independiente.
- **Predictivo:** el explorador compara ECMWF IFS, NOAA GFS e ICON, calcula un ensemble diario y contrasta precipitación y temperatura con normales históricas ERA5 1991–2020 para la misma fecha del calendario. También incorpora el motor experimental de analogías históricas de siete días, archiva corridas Previous Runs y calcula métricas de verificación solo cuando existen pares únicos con observaciones de estación de calidad aceptada. La dispersión entre modelos no es una probabilidad calibrada; la comparación climatológica y los análogos requieren backtesting antes de afirmar habilidad predictiva.

Los workflows de ingesta y archivo quedan programados en GitHub Actions. Su primera ejecución efectiva requiere que la PR sea incorporada a `main`; la programación definida en una rama de PR no se ejecuta como tarea recurrente. La CI de la PR valida código y contratos, pero no sustituye esas ejecuciones externas ni acredita telemetría o habilidad predictiva.

La documentación de [archivo, verificación y pronóstico por analogías](docs/archivo-y-verificacion-pronosticos.md) y del [ensemble multimodelo con referencia histórica](docs/motor-predictivo-multimodelo.md) describe los supuestos y límites del motor predictivo. El tablero de [estado de fuentes](docs/explorador-interactivo.html) separa conectividad de productos, inventario de estaciones y observación efectivamente disponible.

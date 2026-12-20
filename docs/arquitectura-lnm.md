# Arquitectura del Laboratorio de Datos Meteorológicos

## Propósito

El Laboratorio reúne una interfaz pública de exploración, conjuntos de datos archivados, conectores y herramientas de investigación reproducible. Su identidad y nombre se mantienen: la evolución consiste en ampliar la capacidad de investigación dentro de las secciones existentes, mejorar la explicación de los métodos y hacer más trazables las fuentes y los hallazgos.

El alcance de exploración es nacional. El laboratorio combina fuentes puntuales argentinas con grillas satelitales y modelos globales. La cobertura nacional de una grilla no significa que existan observaciones de estación en cada localidad ni que todas las variables estén disponibles en cada región.

## Experiencia pública y componentes actuales

El frontend principal se publica como sitio estático desde `docs/` mediante GitHub Pages. La navegación actual integra:

1. **Panorama:** síntesis de la investigación, primera referencia ERA5 de Virasoro y hallazgos descriptivos disponibles.
2. **Precipitaciones:** exploración de totales anuales, anomalías, acumulados y climatología mensual de la serie archivada.
3. **Corrientes · registros diarios:** consulta del snapshot provincial disponible, con su cobertura y limitaciones.
4. **Laboratorio abierto:** consultas históricas por coordenadas/localidad y pronósticos multimodelo; incluye variables atmosféricas y series de estación cuando hay datos verificables.
5. **Centro de operaciones:** estado de las capacidades y catálogo de fuentes.
6. **Mapa atmosférico:** catálogos de estaciones, radar compuesto animado, visor de satélite NOAA, límites provinciales y capas de pronóstico/histórico agregadas desde puntos de muestreo.
7. **Conjuntos de datos:** descripción y acceso a archivos utilizados.
8. **Preguntas climáticas:** agenda de investigación y estado de cada pregunta.
9. **Método y límites:** procedencia, escalas, criterios de calidad e interpretación.
10. **Participar:** recepción de observaciones comunitarias como insumos para formular preguntas, nunca como mediciones validadas automáticamente.

Estas secciones son partes de una misma experiencia. Las nuevas investigaciones deben incorporarse en ellas cuando corresponda, sin crear módulos redundantes ni duplicar consultas o catálogos.

## Arquitectura técnica

- `docs/`: HTML, CSS, JavaScript y archivos de datos públicos del frontend.
- `docs/datos/`: datasets y catálogos servidos por GitHub Pages.
- `backend/api/`: endpoints serverless de Vercel.
- `datos/`: fuentes archivadas, snapshots, metadatos y derivados de investigación.
- `investigaciones/`: preguntas, informes, scripts y resultados reproducibles.
- `fuentes/`: inventarios, metodología y auditorías de fuentes.
- `src/lnm/`: validadores y utilidades de catálogo, manifiestos y eventos.
- `schemas/`: contratos JSON.
- `research/events/`: registro trazable de eventos investigados.
- `research/neural/`: infraestructura experimental de aprendizaje automático.

Vercel aloja endpoints API; no publica una segunda copia del frontend. El sitio estático no debe depender de credenciales privadas ni exponer secretos en el navegador.

## Fuentes y tipos de información

El catálogo público está en `docs/datos/catalogo-fuentes.json`. Los estados significan:

- `archived`: existe una copia archivada en el repositorio; puede seguir pendiente la validación científica.
- `documented`: la fuente y su producto fueron documentados; no implica conector operativo.
- `not_integrated`: fuente candidata todavía no integrada.
- `investigation_required`: faltan verificaciones de acceso, cobertura, licencia o disponibilidad.

Los tipos de dato deben mantenerse separados:

- Observación puntual de estación.
- Registro administrativo o agregado territorial.
- Estimación satelital.
- Producto de radar.
- Reanálisis.
- Pronóstico numérico.
- Variable derivada o resultado estadístico.
- Observación hidrométrica, caudal o producto hidrológico modelado.

La resolución, el período, la hora de referencia, la unidad, el origen y la fecha de recuperación deben acompañar cada dataset. La hora de consulta de una API no equivale a la hora de observación.

## Expansión de capacidades dentro de las secciones existentes

La incorporación de nuevas fuentes debe mejorar preguntas ya presentes en la interfaz:

- **Precipitaciones:** acumulados diarios y multidiarios, comparación temporal y espacial, anomalías e índices de extremos cuando haya series aptas.
- **Mapa y conjuntos de datos:** distinguir cobertura de estaciones, estimaciones en grilla y áreas sin información; mostrar procedencia y período disponible.
- **Preguntas climáticas:** investigar variabilidad, estacionalidad, ENSO y extremos sin anticipar conclusiones.
- **Método y límites:** explicar incertidumbre, resolución, sesgos, datos faltantes y diferencias entre medición, estimación y modelo.
- **Contexto hidrológico:** relacionar episodios de lluvia con series de niveles y caudales cuando exista cobertura de estaciones; no inferir causalidad ni emitir alertas.

NASA GPM IMERG aporta estimaciones globales de precipitación de 0,1° (~10 km), con corridas Early, Late y Final de distinta latencia. GOES-19 (GOES East) ofrece observación geoestacionaria de Sudamérica mediante ABI y actividad eléctrica mediante GLM. SINARAME aporta infraestructura radar nacional, incluido el radar RMA19 de Ituzaingó; la disponibilidad de productos de radar para consumo directo debe verificarse. Open-Meteo ya está integrado en el Laboratorio abierto para consultas puntuales de reanálisis ERA5 y pronósticos; su Historical Forecast API permite evaluar pronósticos archivados. INA-SIyAH y SNIH aportan contexto hidrológico con coberturas de redes y cuencas, no una malla homogénea nacional. El catálogo distingue conectores activos de fuentes documentadas o pendientes.


### Mapa atmosférico: capas y escalas

La sección de mapa conserva las estaciones y referencias existentes y agrega capas de vigilancia y análisis espacial:

- **Radar RainViewer:** consulta el manifiesto público, dibuja teselas de reflectividad compuesta y permite recorrer cuadros recientes (hasta dos horas, aproximadamente cada diez minutos). La API pública tiene zoom nativo máximo 7, cobertura parcial y uso gratuito personal/educativo/comunitario de pequeña escala; se atribuye al proveedor. No se interpreta una zona sin ecos como zona sin lluvia.
- **Radar oficial:** enlaces al visor del SMN y al visor SINARAME. El Laboratorio no descarga ni reprocesa aún los datos originales de esos visores; por tanto no declara mosaicos oficiales propios.
- **GOES-19 ABI:** secuencia NOAA para el sector sur de Sudamérica con bandas 13 (infrarrojo ventana), 8 (vapor de agua), 2 (visible) y 11 (fase nubosa). La banda visible depende de la iluminación solar. Las bandas infrarrojas muestran radiancia/temperatura de brillo de la escena, no temperatura del aire en superficie.
- **Campos por provincia:** geometrías de referencia IGN/Georef, muestreo aproximado de 1° dentro de cada provincia y consultas por lotes a Open-Meteo. Se calcula el promedio de los puntos disponibles para cada provincia. La precipitación histórica se suma por punto en el período; otras variables se promedian. Se muestran puntos válidos, rangos y huecos. El resultado no es un promedio areal oficial ni una interpolación.
- **Histórico y pronóstico:** el mapa nacional permite períodos ERA5 de hasta 90 días y pronósticos de siete días para precipitación, nubosidad, viento máximo y temperatura máxima, además de CAPE máximo diario y probabilidad de tormenta eléctrica en el modo de pronóstico. Laboratorio abierto mantiene la consulta puntual histórica y pronósticos de hasta 16 días.

CAPE y probabilidad de tormenta se calculan desde las series horarias del pronóstico y se agregan como máximos diarios por punto. CAPE describe energía potencial disponible para convección; no confirma por sí solo el desarrollo de tormentas. La probabilidad es una salida de modelo. Los valores del mapa deben interpretarse como productos de reanálisis o modelo, nunca como mediciones de estaciones. Los radares y satélites se muestran como productos separados con sus propias horas, escalas y límites.

## Calidad, procedencia y revisión

La integridad de un archivo, la validez estructural, el control de calidad automático y la validación meteorológica son niveles diferentes. Una ejecución exitosa de CI demuestra que el flujo computacional terminó según sus controles; no certifica por sí sola la calidad instrumental ni la interpretación científica.

Cada análisis debe poder responder:

1. ¿Qué pregunta intenta resolver?
2. ¿Qué fuente, producto y versión se utilizaron?
3. ¿Qué lugar y período representa?
4. ¿Qué unidad y frecuencia tienen los datos?
5. ¿Cómo se trataron duplicados, faltantes y valores atípicos?
6. ¿Qué cálculos y transformaciones se realizaron?
7. ¿Qué resultado se observó y qué no puede concluirse?
8. ¿Cómo se puede reproducir o revisar el resultado?

No convertir ausencias en cero, no mezclar escalas espaciales incompatibles, no presentar estimaciones como mediciones y no inferir causalidad a partir de correlaciones.

## Eventos e investigación experimental

El archivo de eventos comienza vacío deliberadamente. Cada candidato requiere intervalo temporal, región, fenómeno, evidencia trazable y estado de revisión (`candidate`, `reviewed`, `confirmed` o `rejected`). Una detección algorítmica no equivale a un fenómeno confirmado.

El entorno neuronal es experimental. No hay un modelo entrenado ni una predicción propia operativa. Los experimentos futuros requieren datos etiquetados, separación por evento y tiempo, líneas base, evaluación independiente y revisión manual antes de publicar resultados.

## Observatorio meteorológico en tiempo casi real

El Centro de operaciones incorpora una secuencia de radar RainViewer con cuadros pasados y nowcast cuando el proveedor los publica; un mapa nacional con el inventario georreferenciado AgroClima, consulta limitada de una muestra distribuida de observaciones subdiarias, potencial convectivo Open-Meteo a seis horas y consulta de alertas oficiales SMN CAP sin filtro regional fijo. La interfaz clasifica la frescura de cada observación y mantiene separados los registros INTA-SIGA históricos, las lecturas actuales de AgroClima, las estimaciones satelitales, el radar compuesto y los campos de pronóstico. La secuencia permite seguimiento visual y marcado manual de centros de eco con cálculo de distancia, velocidad y rumbo; el trazo se conserva localmente. Los polígonos y círculos CAP oficiales se representan como capa independiente. Todavía no calcula detección automática ni trayectorias algorítmicas de células. GPM IMERG Early se documenta como estimación casi en tiempo real con latencia nominal mínima de unas cuatro horas; su ingesta PPS/GES DISC no se declara operativa. El RMA19 de Ituzaingó se mantiene como estado no verificado porque el Laboratorio no dispone de telemetría oficial. Virasoro es el primer punto de validación, no el límite geográfico del sistema. El alcance y las limitaciones están documentados en [Observatorio en tiempo casi real](observatorio-tiempo-casi-real.md).

## Límites operativos actuales

- El dashboard histórico de Virasoro se basa en ERA5 para una celda de grilla, no en un pluviómetro local.
- El consolidado INTA-SIGA archivado procede de un proyecto comunitario y requiere revisión de duplicados, unidades, frecuencia y homogeneidad.
- Los datos diarios provinciales de Corrientes tienen cobertura desigual y el snapshot archivado no contiene filas diarias explícitamente etiquetadas como Virasoro.
- El conector AgroClima consulta fichas/observaciones recientes; no reemplaza una serie histórica diaria de lluvia.
- RainViewer está integrado como radar compuesto de cobertura parcial; no reemplaza al visor oficial SMN/SINARAME ni a la red completa. GOES-19 ABI y GLM FED tienen visores sectoriales NOAA embebidos. GPM IMERG, CHIRPS, radiosondeos e ingesta directa SINARAME siguen pendientes. Open-Meteo aporta pronóstico e histórico por coordenadas y agregados provinciales muestreados, no una observación continua nacional.
- La vigilancia experimental no es un sistema oficial de pronóstico ni de alerta hidrometeorológica. Los mensajes CAP del SMN se muestran como alertas oficiales; cualquier futura detección propia debe identificarse como experimental, con evidencia, vigencia y evaluación.

## Validación

```bash
python -m pip install -r requirements.txt
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m lnm sources
PYTHONPATH=src python -m lnm events
node --check docs/assets/js/lnm-center.js
node --check docs/assets/js/laboratorio-nacional.js
```


## Inventario federado de estaciones

Las estaciones se identifican por red + station_id. El mapa combina los puntos georreferenciados del directorio AgroClima con el catálogo dinámico INTA-SIGA cuando el snapshot de SIGA está disponible. Las observaciones recientes solo se consultan por el conector AgroClima actualmente implementado y mediante una muestra espacial acotada; los puntos INTA-SIGA se muestran como catálogo de series hasta que se integre y valide su descarga histórica. El registro SMN se mantiene documentado, pero no se conecta a la API de prueba como si fuera producción. Ver [red nacional de estaciones](red-nacional-estaciones.md).


## Alcance integral de observación meteorológica

El Centro de operaciones no es exclusivamente un rastreador de tormentas. Su dominio incluye precipitación y fases (lluvia, nieve, granizo), convección y actividad eléctrica, viento y ráfagas, temperatura y extremos térmicos, humedad y visibilidad, sequía y déficit hídrico, crecidas e inundaciones, tiempo propicio para incendios, humo y dinámica sinóptica/climática. El vocabulario, las variables y los tipos de evidencia están definidos en [catálogo nacional de fenómenos](datos/catalogo-fenomenos.json), y el marco metodológico en [investigación nacional de fenómenos](investigacion-fenomenos-nacionales.md).

La arquitectura debe admitir detectores especializados por fenómeno. Los datos de radar pueden aportar estructura e intensidad de precipitación; satélites, nubosidad, temperatura de brillo y estimaciones de precipitación; estaciones, condiciones puntuales de superficie; redes de rayos, actividad eléctrica; modelos, evolución prevista; y redes hidrométricas, respuesta de ríos y cuencas. Ninguna fuente cubre por sí sola todos los fenómenos. Un producto de potencial convectivo no confirma tormenta, una señal radar no confirma granizo en superficie y la lluvia intensa no confirma inundación.

Virasoro es el primer punto de validación local, Corrientes permite ampliar la evaluación regional y la arquitectura, los catálogos y los contratos de datos mantienen alcance nacional desde el inicio. La expansión de cobertura se reportará por fuente, variable, provincia, período y frescura real; nunca se inferirá cobertura nacional homogénea por el simple hecho de tener un mapa nacional.


## Contrato canónico de observaciones

El laboratorio incorpora un contrato común para representar registros de estación, hidrometría, satélite, radar, actividad eléctrica, reanálisis, pronóstico y variables derivadas sin borrar las diferencias entre sus fuentes. La implementación está en `src/lnm/observations.py`, el contrato formal en `schemas/observation-record.schema.json` y el catálogo inicial en `research/observations/catalog.json`.

Cada registro conserva identificadores de fuente y producto, variable, valor y unidad, tipo de información, intervalo temporal, hora de recuperación, soporte espacial, calidad y procedencia. Las observaciones puntuales se identifican por estación; los puntos y celdas requieren coordenadas; los polígonos, cuencas y regiones requieren una referencia geométrica. La incertidumbre puede acompañarse con su método y unidad.

Los valores ausentes se representan como `null` y requieren un motivo explícito. Cero es un valor medido o estimado, nunca un sustituto de ausencia. Las fechas deben incluir zona horaria y los intervalos se comparan como instantes, no como cadenas. Los registros conservan su clase original: un pronóstico no se convierte en observación por pasar por el mismo contrato.

El validador comprueba estructura, vocabularios, rangos espaciales, tiempos, valores numéricos finitos, ausencia explícita y duplicación de identificadores. Superar esa validación significa consistencia estructural; no certifica la calidad meteorológica del proveedor. La integración de cada conector debe mapear sus campos al contrato sin inventar unidades, coordenadas, timestamps ni valores de calidad.

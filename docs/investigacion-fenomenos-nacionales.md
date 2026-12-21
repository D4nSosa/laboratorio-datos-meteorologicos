# Marco nacional de observación e investigación de fenómenos

## Alcance

El Laboratorio investiga el estado del tiempo, los episodios meteorológicos y sus impactos hidrometeorológicos en Argentina. No se limita a tormentas convectivas. El vocabulario controlado está en [catalogo-fenomenos.json](datos/catalogo-fenomenos.json) y abarca precipitación (incluido granizo), convección y rayos, viento, extremos térmicos, humedad y visibilidad, hidrología, sequía, tiempo propicio para incendios y dinámica sinóptica/climática.

La cobertura es nacional como objetivo de arquitectura. La cobertura efectiva de cada variable depende de la red, el producto, su resolución, su período y su disponibilidad; no se presume homogénea.

## Modelo de observación

Cada registro debe conservar, cuando aplique:

- Identificador y organismo/proveedor de origen.
- Clase de dato: observación, sensor remoto, reanálisis, pronóstico, alerta oficial, indicador derivado, reporte manual o interpretación de investigación.
- Fenómeno y variable con unidad, soporte temporal, altura/profundidad y método.
- Hora original, zona horaria y normalización UTC.
- Geometría o soporte espacial, resolución y área de cobertura.
- Tiempo de publicación/descarga, versión del producto, control de calidad y limitaciones.
- Incertidumbre, faltantes y transformaciones realizadas.

Una observación de estación, un píxel satelital, una celda de modelo y un polígono de alerta no son intercambiables. Los datos faltantes nunca se convierten en cero.

## Reglas de interpretación por fenómeno

- **Lluvia:** separar intensidad, acumulado y período; contrastar pluviómetros, radar y estimaciones satelitales sin tratarlos como idénticos.
- **Granizo:** exigir reportes, mediciones, granizómetros, relevamientos de daño o firmas de radar evaluadas. Una tormenta fuerte, CAPE elevado o alta reflectividad no confirma granizo en superficie.
- **Rayos:** indicar si la fuente mide descargas nube-tierra, nube-nube o destellos ópticos; GLM y una red terrestre tienen distintas capacidades.
- **Viento:** conservar altura, promedio, ráfaga y convención de dirección; no comparar definiciones distintas sin armonización.
- **Calor, frío y heladas:** definir umbrales, duración, región y variable instrumental; distinguir temperatura del aire, superficie, suelo y sensación térmica.
- **Niebla:** separar visibilidad observada, humedad y nubosidad satelital; ninguna variable aislada basta en todos los casos.
- **Sequía:** distinguir sequía meteorológica, agrícola e hidrológica; declarar índice, escala, período base y fuentes.
- **Inundaciones y crecidas:** combinar lluvia con niveles/caudales, humedad antecedente, geometría de cuenca y evidencia de afectación. Lluvia intensa no equivale automáticamente a inundación.
- **Incendios:** los índices meteorológicos describen condiciones favorables; no detectan por sí solos focos ni confirman ignición.
- **Frentes y sistemas de presión:** requieren análisis espacial y temporal de varias variables; no se deducen de una estación aislada.

## Ciclo de vida de un evento

1. **Señal:** una fuente o indicador sugiere un fenómeno.
2. **Candidato:** se crea un registro con período, zona y evidencia inicial.
3. **Seguimiento:** se agregan observaciones posteriores, fuentes independientes y evolución espacial/temporal.
4. **Revisión:** se evalúan calidad, coherencia, incertidumbre y explicaciones alternativas.
5. **Clasificación:** candidate, reviewed, confirmed o rejected. La confirmación depende de criterios específicos del fenómeno.
6. **Archivo:** se preservan datos, versiones, método y decisiones para reproducibilidad.

Una señal de modelo no se publica como evento observado. Las alertas del SMN permanecen separadas de los indicadores experimentales del Laboratorio y no se sustituyen.

## Desarrollo técnico por etapas

- Inventario nacional de redes y productos, con cobertura, variables, cadencia y estado por estación/producto.
- Normalización temporal, espacial, de unidades y metadatos; control de calidad sin borrar valores originales.
- Ingesta persistente de estaciones, precipitación, radar, satélite, rayos, modelos y datos hidrométricos.
- Campos de análisis con incertidumbre explícita y comparación entre fuentes.
- Detectores especializados por fenómeno; no un clasificador genérico que confunda señales.
- Seguimiento temporal de objetos/campos cuando el producto tenga resolución suficiente.
- Evaluación retrospectiva con casos revisados, métricas, falsos positivos, falsos negativos y sesgo de cobertura.

Virasoro es el primer sitio de prueba y calibración operativa; Corrientes permite ampliar la validación regional. Ninguno limita el alcance territorial: los contratos de datos, el catálogo y la arquitectura deben admitir toda Argentina desde el inicio.

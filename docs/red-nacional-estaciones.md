# Red nacional de observaciones meteorológicas

## Objetivo

El Laboratorio mantiene un inventario federado de redes. Cada estación conserva su identidad de origen, organismo publicador, operador conocido o no verificado, ubicación, variables, frecuencia esperada, última observación comprobada, disponibilidad, calidad y enlace a la fuente primaria.

La cobertura nacional no se construye sumando indiscriminadamente pines de distintos mapas. Primero se comprueba qué es una estación, quién publica sus datos, si la ubicación es válida, qué variables ofrece, con qué frecuencia y cuándo fue la última medición.

## Redes identificadas

| Red / fuente | Alcance conocido | Acceso y situación |
|---|---|---|
| SMN | El SMN declara 125 estaciones sinópticas de superficie y observación en altitud, incluyendo Antártida. El total no equivale a 125 estaciones automáticas. | Hay datasets abiertos históricos y un catálogo de estaciones. La API Swagger encontrada está publicada en un host de prueba y requiere autenticación; no se da por habilitada en producción. |
| INTA-SIGA | Sistema agrometeorológico integrado a escala nacional; catálogo dinámico por estación. | El paquete público AgRoMeteorologiaINTA/siga documenta descarga de metadatos y series. Se agregó un actualizador del catálogo, pendiente de su primera ejecución exitosa en Actions. |
| AgroClima | Directorio de fichas públicas; inventario local de 192 fichas, 187 con coordenadas y 138 con campo de último registro en el corte del 2 de noviembre de 2026. | Las fichas exponen observaciones recientes. Se agregó auditoría de disponibilidad, timestamp y cadencia muestral por estación; falta la primera ejecución automatizada. |
| Redes provinciales y sectoriales | Existen redes institucionales regionales, por ejemplo Salta-Jujuy, Chaco-Corrientes, Buenos Aires y nodos sectoriales. | Se mantienen como fuentes candidatas hasta verificar sus catálogos y conectores actuales. |
| CRC-SAS | La documentación informa 384 estaciones convencionales en seis países. | API con autenticación y autorización institucional; no se trata como fuente pública abierta ni se suma ese total a Argentina. |

## Frecuencia: no hay un único intervalo nacional

El SMN documenta observaciones generalmente horarias, aunque algunas estaciones trabajan en régimen trihorario o con ventanas horarias específicas. El catálogo de INTA-SIGA ofrece rangos de series, pero el rango final no es sinónimo de última transmisión actual. En AgroClima, la frecuencia se debe medir a partir de los timestamps de cada estación: algunas fichas muestran muestras subhorarias, pero no se puede extrapolar esa cadencia a toda la red.

Por eso el estado operativo se calcula por estación y no por proveedor. El sistema usa una clasificación inicial de frescura (hasta 2 horas, 2–12 horas y más de 12 horas), pero también debe conservar la frecuencia esperada de cada estación para no marcar como caída una estación que reporta cada tres horas o solo en ciertos horarios.

## Automatizaciones agregadas

- scripts/auditar_estaciones_agroclima.py: recorre el inventario de fichas públicas con concurrencia limitada, registra HTTP, nombre, ubicación, coordenadas, provincia cuando está publicada, último registro, cantidad de filas de muestra e intervalo aproximado. No certifica la calibración del sensor ni su operador.
- scripts/actualizar_catalogo_siga.py: descubre el endpoint dinámico documentado por el paquete SIGA, actualiza los metadatos de estaciones y conserva provincia, localidad, coordenadas y rango de series. No descarga todavía todas las series.
- .github/workflows/auditar-red-estaciones.yml: programa la actualización de SIGA y la auditoría de AgroClima cada seis horas. Los snapshots se guardan en docs/datos/siga/estaciones.json y docs/datos/agroclima/estado-operativo.json.

## Identidad, calidad y deduplicación

La clave primaria de una estación es network_id + station_id, no el nombre. Dos fuentes pueden publicar la misma estación o sensores cercanos. Los candidatos se relacionan usando códigos oficiales, coordenadas, nombre y metadatos, pero no se fusionan sin evidencia.

La atribución del operador físico queda unverified si la ficha no lo declara. La disponibilidad HTTP, la existencia de una tabla y la recencia del timestamp son dimensiones distintas. Ninguna de ellas certifica calibración, mantenimiento, exposición del instrumental ni validación meteorológica.

## Fuentes técnicas

- SMN, presencia territorial: https://www.argentina.gob.ar/smn/institucional/presencia-territorial
- Datos Argentina, listado de estaciones SMN: https://www.datos.gob.ar/dataset/smn-listado-estaciones-meteorologicas-smn
- Datos Argentina, observaciones meteorológicas horarias SMN: https://www.datos.gob.ar/dataset/smn_2
- API de prueba del SMN: https://api-test.smn.gob.ar/v1/api-docs
- INTA, información agroclimática: https://www.argentina.gob.ar/inta/informacion-agroclimatica
- INTA-SIGA: https://siga.inta.gob.ar/
- Paquete público de INTA para consultar SIGA: https://github.com/AgRoMeteorologiaINTA/siga
- AgroClima, mapa de estaciones: https://agroclima.com/3/public/mapa.php
- CRC-SAS, documentación de API y restricciones de acceso: https://github.com/CRC-SAS/web-services-r

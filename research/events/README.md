# Archivo nacional de eventos meteorológicos e hidrometeorológicos

Este catálogo registra episodios investigados por el laboratorio. No es un listado automático de alertas ni una base de fenómenos confirmados. El vocabulario de fenómenos está centralizado en `docs/datos/catalogo-fenomenos.json`; el esquema de cada registro está en `schemas/weather-event.schema.json`.

El alcance incluye precipitación (lluvia, nieve, granizo y otras fases), convección y rayos, viento, extremos térmicos, heladas, niebla, sequía, déficit hídrico, crecidas e inundaciones, tiempo propicio para incendios, humo, frentes y anomalías climáticas. Cada fenómeno tiene criterios y evidencias propios.

Cada evento debe incluir identificador estable, fenómeno del catálogo, intervalo UTC, región, clase de dato, estado de revisión y al menos una evidencia trazable (tipo, fuente, momento observado y referencia al activo archivado o URL). Cuando se desconozca el final del episodio, `end_time` debe permanecer nulo; no inventarlo.

Estados permitidos:

- candidate: señal o candidato todavía no confirmado.
- reviewed: evidencia y método revisados por una persona responsable.
- confirmed: clasificación respaldada por evidencia suficiente y criterios específicos del fenómeno.
- rejected: candidato descartado, conservado para auditoría.

No clasificar tornados, granizo, inundaciones ni otros fenómenos de alto impacto a partir de una sola imagen o de una salida no verificada. Una alerta oficial es un mensaje del organismo emisor, no una observación automática del fenómeno.

Validar el catálogo con: `PYTHONPATH=src python -m lnm events`.

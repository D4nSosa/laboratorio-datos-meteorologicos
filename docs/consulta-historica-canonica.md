# Consulta histórica canónica

El comando `historical` permite consultar registros del catálogo canónico sin mezclar observaciones de estación con satélite, radar, reanálisis o pronósticos.

```bash
PYTHONPATH=src python -m lnm.cli historical \
  --variable precipitation \
  --start 2026-01-01T00:00:00Z \
  --end 2026-01-31T23:59:59Z
```

Para restringir la consulta a un identificador de estación que ya exista en los registros:

```bash
PYTHONPATH=src python -m lnm.cli historical \
  --variable air_temperature \
  --start 2026-01-01T00:00:00Z \
  --end 2026-01-31T23:59:59Z \
  --station-id IDENTIFICADOR_EXISTENTE
```

Se puede seleccionar otro catálogo con `--path ruta/al/catalogo.json`.

## Garantías y límites

- Los límites temporales deben incluir zona horaria y se comparan como instantes UTC.
- Se conservan valor, unidad, tipo de observación, bandera de calidad y procedencia.
- Los registros inválidos se excluyen; no se corrigen ni se convierten silenciosamente.
- No se interpolan huecos, no se agregan unidades incompatibles y no se calcula cero cuando no hay registros.
- Un resultado vacío significa que el catálogo consultado no contiene coincidencias; no significa que no haya ocurrido el fenómeno.
- El filtro `--station-id` usa el identificador literal del registro. No crea, renombra ni modifica estaciones.
- Esta consulta no demuestra por sí sola continuidad temporal, representatividad espacial ni cobertura nacional.

El resultado incluye conteos por unidad, tipo de observación y calidad, además de los registros originales ordenados cronológicamente. Es una consulta histórica reproducible sobre los datos que efectivamente estén presentes en el catálogo; no descarga fuentes externas ni inventa observaciones.

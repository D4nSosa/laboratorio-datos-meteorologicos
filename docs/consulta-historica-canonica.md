# Consulta histórica canónica

El comando `historical` construye por defecto un catálogo de consulta a partir de los archivos históricos que ya están archivados y de las observaciones recientes publicadas. No mezcla observaciones de estación con datos regionales, satélite, radar, reanálisis o pronósticos.

Fuentes adaptadas actualmente:
- **Corrientes:** registros diarios departamentales, 2023–2026. Se conservan como registros regionales reportados, no como pluviómetros puntuales ni como datos específicos de Virasoro.
- **ERA5 Virasoro:** totales anuales 1991–2025 en la celda de grilla -28.0 / -56.0. Se conservan como reanálisis, no como mediciones locales.
- **SMN:** cuando existe el snapshot, incorpora reportes actuales de la red oficial con timestamp interpretable. La ingesta programada conserva temperatura, humedad, presión, viento y visibilidad disponibles; los registros quedan `unchecked`.
- **AgroClima:** cuando existe el snapshot de ingesta, incorpora observaciones recientes de las tablas públicas por estación. Se etiquetan `unchecked` hasta contar con control independiente de calidad.
- **INTA-SIGA consolidado:** permanece sin normalizar automáticamente porque el repositorio no contiene un diccionario de unidades verificado para las 38 columnas. No se inventan unidades.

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

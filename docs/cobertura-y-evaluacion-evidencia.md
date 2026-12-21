# Cobertura nacional y evaluación de evidencia

## Qué calcula la cobertura

El módulo `lnm.coverage` consolida inventarios de redes, metadatos provinciales y resultados de auditoría por estación. No convierte estaciones inventariadas en estaciones activas. La frescura se reporta solo cuando existe una auditoría con timestamp y resultado. La cobertura por variable permanece como `not_assessed` hasta disponer de metadatos verificables de variables por estación y período.

Ejecutar desde la raíz:

```bash
PYTHONPATH=src python -m lnm coverage
```

El informe se genera en stdout para que pueda archivarse o publicarse mediante un proceso explícito. No se agrega un snapshot ficticio al repositorio.

## Evaluación conservadora de fenómenos

El módulo `lnm.diagnostics` contrasta los tipos de evidencia aportados con el vocabulario del catálogo de fenómenos. Su salida es una clasificación de revisión, nunca una detección ni confirmación automática. La clasificación final requiere evaluación humana y evidencia adecuada al fenómeno.

Ejemplo:

```python
from lnm.catalog import load_json
from lnm.diagnostics import evaluate_evidence

catalog = load_json("docs/datos/catalogo-fenomenos.json")
result = evaluate_evidence(catalog, "hail", [
    {"type": "ground_report", "source": "informe trazable",
     "observed_at": "2026-12-20T10:00:00Z"}
])
```

## Límites pendientes para producción

- Inventarios SMN y provinciales con estado de transmisión comprobable.
- Variables, unidades, cadencia y continuidad temporal por estación.
- Ingesta y almacenamiento histórico automatizado, con control de duplicados y revisiones.
- Integración validada de productos de radar, satélite, precipitación estimada y reanálisis.
- Algoritmos específicos por fenómeno, calibrados contra observaciones independientes.
- Pruebas de extremo a extremo del sitio y del backend en un entorno operativo.

El informe de cobertura no reemplaza esas tareas ni implica que estén completadas.

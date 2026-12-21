# Archivo de alertas meteorológicas oficiales

Este archivo conserva documentos CAP publicados por el Servicio Meteorológico Nacional (SMN). No contiene alertas generadas por el Laboratorio.

## Fuentes

- Alertas y advertencias: https://ssl.smn.gob.ar/CAP/AR.php (índice público de documentos XML CAP)
- Avisos a muy corto plazo (ACP): https://ssl.smn.gob.ar/feeds/CAP/avisocortoplazo/rss_acpCAP.xml
- Sistema de Alerta Temprana del SMN: https://www.smn.gob.ar/alertas

Los RSS son índices de documentos CAP. Cada documento contiene emisor, identificador, fecha de emisión, vigencia, fenómeno, severidad, urgencia, certeza, descripción, instrucciones y áreas geográficas. La interfaz debe enlazar siempre al documento original.

## Ingesta y persistencia

El workflow \`.github/workflows/actualizar-alertas-smn.yml\` consulta ambos feeds cada 15 minutos. El script \`scripts/actualizar_alertas_smn.py\` descarga los CAP, conserva cada revisión distinta en \`docs/datos/alertas/historico/AAAA-MM.json\` y publica el snapshot vigente en \`docs/datos/alertas/actuales.json\`.

La ingesta es idempotente por identificador, emisión y huella del contenido. Una modificación oficial de un CAP queda archivada como revisión nueva. Si no se puede recuperar ningún documento, el script falla y no reemplaza el snapshot anterior. Si falla una fuente y la otra responde, el snapshot queda marcado como parcial.

## Interpretación

- \`actuales.json\` contiene mensajes oficiales vigentes según \`expires\`, \`status\` y \`msgType\` del CAP.
- El archivo mensual conserva los documentos y revisiones recuperados, incluso cuando ya expiraron.
- La clasificación territorial se basa en las áreas publicadas por el SMN. La ausencia de una coincidencia textual con Corrientes o Misiones no demuestra ausencia de riesgo local.
- No se crean alertas propias, no se extrapolan polígonos y no se sustituye al SMN, Defensa Civil ni a los canales locales.
- Un fallo de ingesta, una fuente demorada o un archivo vacío nunca debe representarse como “sin alertas”.

## Reproducción

\`\`\`bash
python scripts/actualizar_alertas_smn.py
\`\`\`

La ingesta depende de conectividad saliente hacia los dominios oficiales del SMN. El workflow necesita permiso de escritura de contenido para versionar el snapshot y el archivo histórico.


El snapshot incluye `last_checked_at` y distingue los estados `ok`, `partial`, `unavailable` y `pending_first_ingestion`. Si todas las fuentes fallan, el sitio muestra estado desconocido, nunca “sin alertas”. El timestamp de consulta se versiona como máximo cada hora cuando no hay cambios de contenido; un aviso nuevo, una cancelación, un cambio de vigencia o un cambio de disponibilidad se publica inmediatamente. El workflow solicita una nueva publicación de GitHub Pages solo cuando hay cambios en los archivos públicos.

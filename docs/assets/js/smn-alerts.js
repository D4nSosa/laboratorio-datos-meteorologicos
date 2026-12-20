(() => {
'use strict';
const $ = id => document.getElementById(id);
const DATA = 'datos/alertas/actuales.json';
const ARCHIVE_INDEX = 'datos/alertas/historico/indice.json';
let archiveRecords = [];
let archiveIndexUpdatedAt = null;
const esc = value => String(value == null ? '' : value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const date = value => {
  if (!value) return 'Horario no informado';
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? value : new Intl.DateTimeFormat('es-AR',{dateStyle:'short',timeStyle:'short'}).format(parsed);
};
const regional = alert => {
  const text = (alert.area_descriptions || []).join(' ').toLocaleLowerCase('es');
  return /\bcorrientes\b|\bmisiones\b|\bnea\b|\bvirasoro\b|\bsanto tom[eé]\b|\bituzaing[oó]\b/.test(text);
};
const severity = value => ({'Extreme':'Extrema','Severe':'Severa','Moderate':'Moderada','Minor':'Menor','Unknown':'No determinada'}[value] || value || 'No informada');
function render(payload) {
  const list = $('lnm-smn-alert-list'), status = $('lnm-smn-alert-status');
  if (!list || !status) return;
  if (!payload || !Array.isArray(payload.alerts)) {
    status.textContent = 'El archivo de alertas todavía no tiene una estructura válida.';
    list.innerHTML = '<p class="lnm-alert-empty">No se puede verificar el estado de las alertas.</p>';
    return;
  }
  const regionalAlerts = payload.alerts.filter(regional);
  const shown = regionalAlerts.length ? regionalAlerts : payload.alerts;
  const regionalMode = regionalAlerts.length > 0;
  const partial = payload.status === 'partial';
  const generated = payload.generated_at ? date(payload.generated_at) : 'sin fecha de snapshot';
  const checked = payload.last_checked_at ? date(payload.last_checked_at) : 'sin consulta confirmada';
  if (payload.status === 'pending_first_ingestion') {
    status.textContent = 'Pendiente de la primera ingesta automática. No equivale a “sin alertas”.';
    list.innerHTML = '<p class="lnm-alert-empty">Consultá el Sistema de Alerta Temprana del SMN mientras se ejecuta la primera actualización.</p>';
    return;
  }
  if (payload.status === 'unavailable') {
    status.textContent = 'No se pudo consultar ninguna fuente CAP en la última ejecución · último intento: ' + checked + '. El estado actual es desconocido; no equivale a ausencia de alertas.';
    list.innerHTML = '<p class="lnm-alert-empty">Consultá el Sistema de Alerta Temprana del SMN. El archivo histórico conserva los documentos recuperados anteriormente.</p>';
    return;
  }
  status.textContent = (partial ? 'Ingesta parcial' : 'Última actualización del snapshot') + ' · snapshot: ' + generated + ' · última consulta: ' + checked + ' · ' + payload.active_count + ' alertas vigentes a escala nacional.';
  if (partial) status.textContent += ' Una o más fuentes no respondieron.';
  if (!payload.alerts.length) {
    list.innerHTML = partial
      ? '<p class="lnm-alert-empty">La ingesta fue parcial y no se pudo confirmar el estado completo de las alertas. Consultá el sitio oficial del SMN; no se interpreta el error como ausencia de avisos.</p>'
      : '<p class="lnm-alert-empty">La última ingesta completa no encontró mensajes CAP vigentes. Verificá también el sitio oficial del SMN.</p>';
    return;
  }
  list.innerHTML = (regionalMode ? regionalAlerts : shown).map(alert => {
    const areas = (alert.area_descriptions || []).join(' · ') || 'Área geográfica no especificada';
    return '<article class="lnm-alert-item"><div class="lnm-alert-meta"><span>'+esc(alert.feed_type === 'avisos_corto_plazo' ? 'AVISO A MUY CORTO PLAZO' : 'ALERTA / ADVERTENCIA SMN')+'</span><span>'+esc(severity(alert.severity))+'</span></div><h4>'+esc(alert.headline || alert.event || 'Aviso meteorológico')+'</h4><p>'+esc(alert.description || 'El documento oficial no incluye una descripción textual en el primer bloque.')+'</p><small><b>Área:</b> '+esc(areas)+'</small><small><b>Vigencia:</b> '+esc(date(alert.onset))+' a '+esc(date(alert.expires))+'</small><small><b>Emitida:</b> '+esc(date(alert.sent))+'</small><a href="'+esc(alert.cap_url)+'" target="_blank" rel="noopener noreferrer">Abrir documento CAP oficial ↗</a></article>';
  }).join('');
  if (!regionalMode && payload.alerts.length) {
    list.insertAdjacentHTML('afterbegin','<p class="lnm-alert-scope">No se identificaron coincidencias textuales con Corrientes o Misiones. Se muestran las alertas nacionales disponibles; revisá el mapa oficial para confirmar el área afectada.</p>');
  }
}

function archiveRecordMatches(record, query) {
  if (!query) return true;
  const info = record.info?.[0] || {};
  const areas = (info.areas || []).map(a => a.areaDesc || '').join(' ');
  const text = [record.identifier, record.sent, info.event, info.headline, info.description, areas].join(' ').toLocaleLowerCase('es');
  return text.includes(query.toLocaleLowerCase('es'));
}
function renderArchive() {
  const host = $('lnm-smn-archive-list');
  const status = $('lnm-smn-archive-status');
  if (!host || !status) return;
  const query = $('lnm-smn-archive-search')?.value?.trim() || '';
  const rows = archiveRecords.filter(r => archiveRecordMatches(r, query)).slice().sort((a,b) => String(b.sent||'').localeCompare(String(a.sent||'')));
  status.textContent = archiveRecords.length + ' documentos y revisiones recuperados en el mes seleccionado · ' + rows.length + ' coincidencias.' + (archiveIndexUpdatedAt ? ' · índice actualizado ' + date(archiveIndexUpdatedAt) : '');
  if (!rows.length) {
    host.innerHTML = '<p class="lnm-alert-empty">No hay documentos en este mes o no coinciden con la búsqueda. Esto no indica ausencia de fenómenos meteorológicos.</p>';
    return;
  }
  host.innerHTML = rows.slice(0,100).map(record => {
    const info = record.info?.[0] || {};
    const areas = (info.areas || []).map(a => a.areaDesc).filter(Boolean).join(' · ') || 'Área no especificada';
    const type = String(record.message_type || 'Alert').toUpperCase();
    return '<article class="lnm-alert-archive-item"><div class="lnm-alert-meta"><span>'+esc(type)+' · '+esc(record.feed_type || 'SMN')+'</span><span>'+esc(severity(info.severity))+'</span></div><h4>'+esc(info.headline || info.event || 'Mensaje CAP oficial')+'</h4><p>'+esc(info.description || 'El documento no incluye descripción en el primer bloque.')+'</p><small><b>Área:</b> '+esc(areas)+'</small><small><b>Emitida:</b> '+esc(date(record.sent))+' · <b>Vigencia:</b> '+esc(date(info.onset))+' a '+esc(date(info.expires))+'</small><small><b>ID:</b> '+esc(record.identifier || 'No informado')+'</small><a href="'+esc(record.cap_url || '#')+'" target="_blank" rel="noopener noreferrer">Abrir documento CAP original ↗</a></article>';
  }).join('');
  if (rows.length > 100) host.insertAdjacentHTML('beforeend','<p class="lnm-alert-scope">Se muestran los primeros 100 resultados. Afiná la búsqueda para localizar otros documentos.</p>');
}
async function loadArchive() {
  const select = $('lnm-smn-archive-month'), status = $('lnm-smn-archive-status'), host = $('lnm-smn-archive-list');
  if (!select || !status || !host || !select.value) return;
  status.textContent = 'Consultando archivo mensual…';
  try {
    const response = await fetch('datos/alertas/historico/'+encodeURIComponent(select.value)+'.json?v='+Date.now(), {cache:'no-store'});
    if (!response.ok) throw new Error('HTTP '+response.status);
    const payload = await response.json();
    archiveRecords = Array.isArray(payload.records) ? payload.records : [];
    renderArchive();
  } catch (error) {
    archiveRecords = [];
    status.textContent = 'No se pudo consultar el archivo: '+error.message+'.';
    host.innerHTML = '<p class="lnm-alert-empty">No se puede verificar el histórico de este mes.</p>';
  }
}
async function loadArchiveIndex() {
  const select = $('lnm-smn-archive-month');
  if (!select) return;
  try {
    const response = await fetch(ARCHIVE_INDEX+'?v='+Date.now(), {cache:'no-store'});
    if (!response.ok) throw new Error('HTTP '+response.status);
    const index = await response.json();
    archiveIndexUpdatedAt = index.updated_at || null;
    const months = Array.isArray(index.months) ? index.months.slice().sort((a,b)=>b.month.localeCompare(a.month)) : [];
    select.innerHTML = months.length ? months.map(m=>'<option value="'+esc(m.month)+'">'+esc(m.month)+' · '+fmtCount(m.record_count)+' documentos</option>').join('') : '<option value="">Sin meses archivados</option>';
    if (months.length) await loadArchive();
    else $('lnm-smn-archive-status').textContent = 'El índice todavía no contiene meses archivados.';
  } catch (error) {
    $('lnm-smn-archive-status').textContent = 'No se pudo consultar el índice histórico: '+error.message+'.';
  }
}
function fmtCount(value) { return Number(value||0).toLocaleString('es-AR'); }

async function load() {
  const status = $('lnm-smn-alert-status'), list = $('lnm-smn-alert-list'), button = $('lnm-smn-alert-refresh');
  if (!status || !list) return;
  if (button) { button.disabled = true; button.textContent = 'Consultando…'; }
  status.textContent = 'Consultando el último snapshot archivado…';
  try {
    const response = await fetch(DATA + '?v=' + Date.now(), {cache:'no-store'});
    if (!response.ok) throw new Error('HTTP ' + response.status);
    render(await response.json());
  } catch (error) {
    status.textContent = 'No se pudo consultar el archivo local: ' + error.message;
    list.innerHTML = '<p class="lnm-alert-empty">El estado de las alertas es desconocido. No se interpreta el error como ausencia de alertas.</p>';
  } finally {
    if (button) { button.disabled = false; button.textContent = '↻ Actualizar'; }
  }
}
function init() {
  if (!$('lnm-smn-alerts')) return;
  $('lnm-smn-alert-refresh')?.addEventListener('click', load);
  $('lnm-smn-archive-load')?.addEventListener('click', loadArchive);
  $('lnm-smn-archive-search')?.addEventListener('input', renderArchive);
  $('lnm-smn-archive-month')?.addEventListener('change', loadArchive);
  load();
  loadArchiveIndex();
  window.setInterval(() => { if (document.visibilityState === 'visible') load(); }, 5 * 60 * 1000);
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
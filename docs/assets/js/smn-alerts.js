(() => {
'use strict';
const $ = id => document.getElementById(id);
const DATA = 'datos/alertas/actuales.json';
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
  const generated = payload.generated_at ? date(payload.generated_at) : 'sin fecha de ingesta';
  if (payload.status === 'pending_first_ingestion') {
    status.textContent = 'Pendiente de la primera ingesta automática. No equivale a “sin alertas”.';
    list.innerHTML = '<p class="lnm-alert-empty">Consultá el Sistema de Alerta Temprana del SMN mientras se ejecuta la primera actualización.</p>';
    return;
  }
  status.textContent = (partial ? 'Ingesta parcial' : 'Última ingesta') + ' · ' + generated + ' · ' + payload.active_count + ' alertas vigentes a escala nacional.';
  if (partial) status.textContent += ' Una o más fuentes no respondieron.';
  if (!payload.alerts.length) {
    list.innerHTML = '<p class="lnm-alert-empty">La última ingesta completada no encontró mensajes CAP vigentes. Verificá también el sitio oficial del SMN.</p>';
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
  load();
  window.setInterval(() => { if (document.visibilityState === 'visible') load(); }, 5 * 60 * 1000);
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
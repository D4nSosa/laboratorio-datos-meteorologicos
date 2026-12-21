(()=>{'use strict';
const $=id=>document.getElementById(id);
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=(v,d=1)=>Number(v).toLocaleString('es-AR',{maximumFractionDigits:d});
const statusLabel={archived:'Archivo local',operational:'Conector disponible',documented:'Fuente documentada',not_integrated:'No integrada',investigation_required:'En evaluación'};
const statusClass={archived:'available',operational:'available',documented:'documented',not_integrated:'planned',investigation_required:'planned'};
function renderSources(data){const target=$('lnm-source-grid');if(!target)return;const sources=Array.isArray(data.sources)?data.sources:[];target.innerHTML=sources.map(s=>'<details class="lnm-source"><summary><strong>'+esc(s.name)+'</strong><span class="lnm-pill '+(statusClass[s.status]||'')+'">'+esc(statusLabel[s.status]||'Referencia técnica')+'</span></summary><div class="lnm-source-detail"><small>'+esc(s.organization)+' · '+esc(s.coverage)+'</small><p>'+esc((s.products||[]).join(' · '))+'</p><small><b>Resolución temporal:</b> '+esc(s.temporal_resolution||'Según producto')+'<br><b>Escala espacial:</b> '+esc(s.spatial_resolution||'Según producto')+'</small><p>'+esc(s.limitations||'Consultar documentación del producto.')+'</p><a href="'+esc(s.url)+'" target="_blank" rel="noopener noreferrer">Documentación de la fuente ↗</a></div></details>').join('');const counts=sources.reduce((a,s)=>(a[s.status]=(a[s.status]||0)+1,a),{});if($('lnm-source-count'))$('lnm-source-count').textContent=String(sources.length);if($('lnm-source-summary'))$('lnm-source-summary').textContent=(counts.operational||0)+' conectores · '+(counts.archived||0)+' archivos · '+(counts.documented||0)+' documentadas · '+((counts.not_integrated||0)+(counts.investigation_required||0))+' en evaluación';if($('lnm-catalog-status'))$('lnm-catalog-status').textContent='Catálogo · '+(data.catalog_updated||'fecha no declarada')}
function paint(id,state,label,detail){const el=$(id);if(!el)return;el.className='lnm-health-value '+state;el.textContent=label;const note=$(id+'-detail');if(note)note.textContent=detail||''}
async function timedFetch(url,timeout=12000){const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),timeout);try{const r=await fetch(url,{cache:'no-store',signal:controller.signal});if(!r.ok)throw Error('HTTP '+r.status);return r;}finally{clearTimeout(timer)}}
async function checkWeather(){paint('lnm-weather-state','loading','Consultando…','Open-Meteo · referencia de Gobernador Virasoro');try{const url='https://api.open-meteo.com/v1/forecast?latitude=-28.05&longitude=-56.02&current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,cloud_cover&timezone=UTC&forecast_days=1';const d=await(await timedFetch(url)).json(),c=d.current||{};if(!Number.isFinite(Number(c.temperature_2m)))throw Error('La respuesta no contiene temperatura actual');if(!c.time)throw Error('La fuente no informó la hora del dato');const observedAt=new Date(c.time.endsWith('Z')?c.time:c.time+'Z'),ageMinutes=(Date.now()-observedAt.getTime())/60000;if(!Number.isFinite(observedAt.getTime()))throw Error('La fuente informó una hora inválida');if(ageMinutes < -10)throw Error('La marca temporal está en el futuro; se descarta el dato');const localTime=observedAt.toLocaleString('es-AR',{dateStyle:'short',timeStyle:'short',timeZone:'America/Argentina/Cordoba'}),age=Math.max(0,Math.round(ageMinutes)),fresh=ageMinutes<=180;const detail='Virasoro · '+localTime+' hora local · '+age+' min de antigüedad · HR '+fmt(c.relative_humidity_2m,0)+'% · lluvia '+fmt(c.precipitation,1)+' mm · viento '+fmt(c.wind_speed_10m,0)+' km/h · Open-Meteo (modelo, no estación observada).';paint('lnm-weather-state',fresh?'ok':'error',fmt(c.temperature_2m,1)+' °C · '+(fresh?'reciente':'dato demorado'),detail);}catch(e){paint('lnm-weather-state','error','No disponible',e.message+' · No se reutiliza un dato viejo como actual.')}}
async function checkRadar(){paint('lnm-radar-state','loading','Consultando…','RainViewer · cuadros de radar');try{const d=await(await timedFetch('https://api.rainviewer.com/public/weather-maps.json')).json(),frames=d.radar?.past||[];if(!frames.length)throw Error('El proveedor no publicó cuadros recientes');const f=frames[frames.length-1],when=new Date(f.time*1000).toLocaleString('es-AR',{dateStyle:'short',timeStyle:'short',timeZone:'UTC'});paint('lnm-radar-state','ok',frames.length+' cuadros','Último cuadro: '+when+' UTC · cobertura parcial; mosaico cualitativo.');}catch(e){paint('lnm-radar-state','error','No disponible',e.message)}}
function checkSatellite(){paint('lnm-satellite-state','loading','Verificando…','NOAA GOES-19 ABI GeoColor');const img=new Image();let done=false;const finish=ok=>{if(done)return;done=true;paint('lnm-satellite-state',ok?'ok':'error',ok?'Imagen accesible':'No disponible',ok?'NOAA publicó una imagen accesible. La hora de adquisición debe leerse en el producto.':'No se pudo descargar la imagen NOAA en esta consulta.')};img.onload=()=>finish(true);img.onerror=()=>finish(false);img.src='https://cdn.star.nesdis.noaa.gov/GOES19/ABI/FD/GEOCOLOR/1808x1808.jpg?health='+Date.now();setTimeout(()=>finish(false),15000)}
async function checkStationFeed(){
 paint('lnm-station-state','loading','Consultando…','Snapshot público de observaciones AgroClima');
 try{
  const [obsResponse,auditResponse]=await Promise.all([
   timedFetch('datos/agroclima/observaciones-recientes.json'),
   timedFetch('datos/agroclima/estado-operativo.json')
  ]);
  const [obs,audit]=await Promise.all([obsResponse.json(),auditResponse.json()]);
  if(!obs.generated_at_utc||obs.status==='pending_first_ingestion'){
   paint('lnm-station-state','error','Ingesta pendiente','Todavía no se ejecutó la primera lectura automatizada de estaciones. No se interpreta como ausencia de observaciones.');
   return;
  }
  const generated=new Date(obs.generated_at_utc),age=(Date.now()-generated.getTime())/60000;
  if(!Number.isFinite(generated.getTime()))throw Error('El snapshot no informa una fecha de generación válida');
  if(age < -5)throw Error('La fecha del snapshot está en el futuro');
  const records=Array.isArray(obs.records)?obs.records:[];
  const latest=records.reduce((best,row)=>!best||String(row.time_start)>String(best.time_start)?row:best,null);
  const freshness=audit.summary?.freshness||{};
  const fresh=Number(freshness.fresh||0),delayed=Number(freshness.delayed||0),reachable=Number(audit.summary?.page_reachable||0);
  const latestAt=latest?.time_start?new Date(latest.time_start):null;
  const latestLabel=latestAt&&Number.isFinite(latestAt.getTime())?latestAt.toLocaleString('es-AR',{dateStyle:'short',timeStyle:'short',timeZone:'America/Argentina/Cordoba'}):'sin marca temporal';
  const current=age<=30&&fresh>0&&records.length>0;
  const label=records.length+' registros · '+fresh+' estaciones frescas';
  paint('lnm-station-state',current?'ok':age<=120?'error':'error',current?'Datos recientes':age<=120?'Snapshot demorado':'Snapshot vencido',
   label+' · '+reachable+' fichas accesibles · última observación '+latestLabel+' · snapshot '+Math.max(0,Math.round(age))+' min · calidad unchecked (sin QC independiente).');
 }catch(error){paint('lnm-station-state','error','No disponible',error.message+' · No se muestran datos anteriores como actuales.')}
}
async function checkNetworkCatalogs(){
 paint('lnm-network-state','loading','Leyendo catálogos…','INTA-SIGA y AgroClima · metadatos nacionales');
 try{
  const [sigaResponse,agroResponse]=await Promise.all([
   timedFetch('datos/siga/estaciones.json'),
   timedFetch('datos/agroclima/estaciones.json')
  ]);
  const [siga,agro]=await Promise.all([sigaResponse.json(),agroResponse.json()]);
  const sigaRows=Array.isArray(siga.stations)?siga.stations:[];
  const agroRows=Array.isArray(agro.stations)?agro.stations:[];
  if(!sigaRows.length&&!agroRows.length)throw Error('Los catálogos no contienen estaciones');
  const date=[siga.generated_at_utc,agro.generated_at_utc].filter(Boolean).sort().pop()||'fecha no declarada';
  paint('lnm-network-state','ok',(sigaRows.length+agroRows.length)+' fichas', 'INTA-SIGA: '+sigaRows.length+' · AgroClima: '+agroRows.length+' · actualización más reciente: '+date+'. Son inventarios; la telemetría se verifica por consulta individual y no se infiere del catálogo.');
 }catch(error){paint('lnm-network-state','error','Catálogos no disponibles',error.message+' · No se altera ni se reconstruye el inventario local.')}
}
async function checkOfficialAlerts(){
 paint('lnm-alert-state','loading','Consultando snapshot…','Servicio Meteorológico Nacional · CAP/RSS');
 try{
  const response=await timedFetch('datos/alertas/actuales.json'),payload=await response.json();
  if(payload.status==='pending_first_ingestion'||!payload.last_checked_at){
   paint('lnm-alert-state','error','Ingesta pendiente','Todavía no hay una consulta CAP confirmada. El estado de alertas es desconocido; verificá el sitio oficial del SMN.');
   return;
  }
  if(payload.status==='unavailable'){
   paint('lnm-alert-state','error','Fuente no disponible','La última consulta no pudo confirmar el estado de alertas. No se interpreta como cero alertas.');
   return;
  }
  const checked=new Date(payload.last_checked_at),age=(Date.now()-checked.getTime())/60000;
  if(!Number.isFinite(checked.getTime())||age< -5)throw Error('La fecha de consulta no es válida');
  const active=Number(payload.active_count||0),fresh=age<=60;
  paint('lnm-alert-state',fresh?'ok':'error',active+' alertas · '+(fresh?'consulta reciente':'consulta demorada'),
   'Última consulta '+checked.toLocaleString('es-AR',{dateStyle:'short',timeStyle:'short',timeZone:'America/Argentina/Cordoba'})+' · '+Math.max(0,Math.round(age))+' min. Fuente oficial SMN; no son alertas generadas por el Laboratorio.');
 }catch(error){paint('lnm-alert-state','error','No disponible',error.message+' · Consultá el sistema oficial del SMN.')}
}
async function checkAll(){const button=$('lnm-refresh-status');if(button){button.disabled=true;button.textContent='Actualizando…'}if($('lnm-last-check'))$('lnm-last-check').textContent='Comprobación iniciada · '+new Date().toLocaleString('es-AR');await Promise.all([checkWeather(),checkRadar(),checkSatellite(),checkStationFeed(),checkNetworkCatalogs(),checkOfficialAlerts()]);if($('lnm-last-check'))$('lnm-last-check').textContent='Última comprobación · '+new Date().toLocaleString('es-AR');if(button){button.disabled=false;button.textContent='↻ Actualizar estado'}}
async function init(){if(!$('lnm-center'))return;try{const response=await timedFetch('datos/catalogo-fuentes.json');renderSources(await response.json())}catch(error){if($('lnm-source-grid'))$('lnm-source-grid').innerHTML='<p class="empty">No se pudo cargar el catálogo: '+esc(error.message)+'.</p>';if($('lnm-catalog-status'))$('lnm-catalog-status').textContent='Catálogo no disponible'}const button=$('lnm-refresh-status');if(button)button.addEventListener('click',checkAll);checkAll();setInterval(checkAll,10*60*1000)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
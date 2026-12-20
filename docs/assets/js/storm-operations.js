(() => {
'use strict';
const $ = id => document.getElementById(id);
const INVENTORY = 'datos/agroclima/estaciones.json';
const ALERTS = 'datos/alertas/actuales.json';
const ARGENTINA_BOUNDS = {south:-55.2,north:-21.7,west:-73.6,east:-53.5};
let liveStations = [];
const esc = v => String(v == null ? '' : v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = (v,d=1) => v == null || !Number.isFinite(Number(v)) ? '—' : Number(v).toLocaleString('es-AR',{maximumFractionDigits:d});
const when = v => { if(!v)return 'Hora no informada';let d=new Date(v);if(Number.isNaN(d.getTime()))return v;return new Intl.DateTimeFormat('es-AR',{dateStyle:'short',timeStyle:'short'}).format(d); };
const whenUTC = v => { const d=new Date(v);return Number.isNaN(d.getTime())?'Hora no informada':new Intl.DateTimeFormat('es-AR',{dateStyle:'short',timeStyle:'short',timeZone:'UTC'}).format(d); };
let map, radarLayer, coverageLayer, stationLayer, alertLayer, trackLayer, frames=[], currentFrame=0, playTimer=null, stations=[], readings=new Map(), modelRows=[], markers=new Map(), trackPoints=[], tracking=false, busy=false, radarHost='https://tilecache.rainviewer.com';
const TRACK_STORAGE = 'lnm-storm-manual-track-v1';
function saveTrack(){
 try{localStorage.setItem(TRACK_STORAGE,JSON.stringify(trackPoints));}catch(error){setTrackStatus('El navegador no permitió guardar el seguimiento local.');}
}
function setTrackStatus(message){
 const el=$('lnm-storm-track-status');if(el)el.textContent=message;
}
function bearingLabel(degrees){
 const labels=['N','NE','E','SE','S','SO','O','NO'];
 return labels[Math.round(degrees/45)%8];
}
function distanceAndBearing(a,b){
 const rad=x=>x*Math.PI/180,R=6371;
 const lat1=rad(a.lat),lat2=rad(b.lat),dLat=rad(b.lat-a.lat),dLon=rad(b.lon-a.lon);
 const h=Math.sin(dLat/2)**2+Math.cos(lat1)*Math.cos(lat2)*Math.sin(dLon/2)**2;
 const distance=2*R*Math.asin(Math.sqrt(h));
 const y=Math.sin(dLon)*Math.cos(lat2),x=Math.cos(lat1)*Math.sin(lat2)-Math.sin(lat1)*Math.cos(lat2)*Math.cos(dLon);
 const bearing=(Math.atan2(y,x)*180/Math.PI+360)%360;
 return {distance,bearing};
}
function renderTrack(){
 if(!trackLayer)return;
 trackLayer.clearLayers();
 const exportButton=$('lnm-storm-track-export');if(exportButton)exportButton.disabled=!trackPoints.length;
 if(trackPoints.length>1){
  L.polyline(trackPoints.map(p=>[p.lat,p.lon]),{color:'#f4d06f',weight:3,dashArray:'7 5'}).addTo(trackLayer);
 }
 trackPoints.forEach((p,i)=>{
  L.circleMarker([p.lat,p.lon],{radius:6,color:'#17252a',weight:2,fillColor:'#f4d06f',fillOpacity:1,bubblingMouseEvents:false})
   .bindPopup('<b>Seguimiento manual · punto '+(i+1)+'</b><br>'+esc(when(new Date(p.time)))+'<br>'+fmt(p.lat,4)+', '+fmt(p.lon,4)+'<br>'+esc(p.frame_kind==='nowcast'?'Cuadro nowcast':'Cuadro observado')).addTo(trackLayer);
 });
 if(trackPoints.length>1){
  const a=trackPoints[trackPoints.length-2],b=trackPoints[trackPoints.length-1],metric=distanceAndBearing(a,b),hours=(b.time-a.time)/3600000;
  if(hours>0){
   const speed=metric.distance/hours;
   setTrackStatus(trackPoints.length+' puntos guardados · último tramo '+fmt(metric.distance,1)+' km · '+fmt(speed,1)+' km/h · rumbo '+bearingLabel(metric.bearing)+' ('+Math.round(metric.bearing)+'°).');
   return;
  }
 }
 setTrackStatus(trackPoints.length+' puntos guardados · marcá el centro de un eco en un cuadro posterior para calcular desplazamiento.');
}
function addTrackPoint(event){
 if(!tracking)return;
 const frame=frames[currentFrame];
 if(!frame){setTrackStatus('No hay un cuadro radar válido para asignar hora al punto.');return;}
 const point={lat:event.latlng.lat,lon:event.latlng.lng,time:Number(frame.time)*1000,frame_kind:frame.frame_kind||'observed'};
 const previous=trackPoints[trackPoints.length-1];
 if(previous&&point.time<=previous.time){setTrackStatus('Elegí un cuadro posterior al último punto antes de marcar otra posición.');return;}
 trackPoints.push(point);
 saveTrack();renderTrack();
}
function loadTrack(){
 try{
  const stored=JSON.parse(localStorage.getItem(TRACK_STORAGE)||'[]');
  if(Array.isArray(stored))trackPoints=stored.filter(p=>Number.isFinite(p.lat)&&Number.isFinite(p.lon)&&Number.isFinite(p.time));
 }catch(error){trackPoints=[];}
 renderTrack();
}
function toggleTracking(){
 tracking=!tracking;
 const button=$('lnm-storm-track-toggle');
 if(button){button.textContent=tracking?'Dejar de marcar':'Marcar núcleo';button.classList.toggle('active',tracking);}
 setTrackStatus(tracking?'Modo de seguimiento manual activo: seleccioná un cuadro de radar y tocá el centro del eco en el mapa.':'Seguimiento manual pausado.');
}
function undoTrackPoint(){
 if(!trackPoints.length)return;
 trackPoints.pop();saveTrack();renderTrack();
}
function clearTrack(){
 trackPoints=[];saveTrack();renderTrack();setTrackStatus('Seguimiento local borrado.');
}
function exportTrack(){
 if(!trackPoints.length)return;
 const rows=[['punto','hora_utc','tipo_cuadro','latitud','longitud','distancia_tramo_km','velocidad_kmh','rumbo_grados','rumbo_cardinal']];
 trackPoints.forEach((p,i)=>{
  let distance='',speed='',bearing='',direction='';
  if(i>0){const prev=trackPoints[i-1],metric=distanceAndBearing(prev,p),hours=(p.time-prev.time)/3600000;distance=metric.distance.toFixed(2);speed=hours>0?(metric.distance/hours).toFixed(2):'';bearing=metric.bearing.toFixed(0);direction=bearingLabel(metric.bearing);}
  rows.push([i+1,new Date(p.time).toISOString(),p.frame_kind,p.lat.toFixed(6),p.lon.toFixed(6),distance,speed,bearing,direction]);
 });
 const csv=rows.map(row=>row.join(',')).join('\n');
 const blob=new Blob([csv],{type:'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),a=document.createElement('a');
 a.href=url;a.download='seguimiento-tormenta-'+new Date(trackPoints[trackPoints.length-1].time).toISOString().slice(0,10)+'.csv';a.click();URL.revokeObjectURL(url);
}
function setStatus(message){const el=$('lnm-storm-status');if(el)el.textContent=message;}
function parseObservedAt(value){if(!value)return null;let text=String(value);if(!/(Z|[+-]\d\d:\d\d)$/.test(text))text+='-03:00';const d=new Date(text);return Number.isNaN(d.getTime())?null:d;}
function freshness(payload){const obs=payload?.latest_observation;if(!obs)return {state:'stale',label:'Sin lectura'};const d=parseObservedAt(obs.observed_at_local);if(!d)return {state:'stale',label:'Hora no verificable'};const age=(Date.now()-d.getTime())/3600000;if(age<=2)return {state:'fresh',label:'Reciente'};if(age<=12)return {state:'delayed',label:'Demorada'};return {state:'stale',label:'Antigua'};}
function pressureTrend(payload){
 const current=payload?.latest_observation;
 const currentTime=parseObservedAt(current?.observed_at_local);
 const currentPressure=Number(current?.pressure_hpa);
 if(!currentTime||!Number.isFinite(currentPressure))return null;
 const candidates=(payload.observations||[]).map(o=>({o,t:parseObservedAt(o.observed_at_local),p:Number(o.pressure_hpa)}))
  .filter(x=>x.t&&Number.isFinite(x.p)&&x.t<currentTime);
 const prior=candidates.filter(x=>{const hours=(currentTime-x.t)/3600000;return hours>=2&&hours<=4;}).sort((a,b)=>b.t-a.t)[0];
 if(!prior)return null;
 const hours=(currentTime-prior.t)/3600000;
 return {delta:currentPressure-prior.p,hours};
}
function addStationMarker(station){
 const payload=readings.get(station.station_id),obs=payload?.latest_observation,quality=freshness(payload);
 const marker=markers.get(station.station_id);
 const color=quality.state==='fresh'?'#35bf91':quality.state==='delayed'?'#d8ad55':quality.state==='stale'?'#d87970':'#9ba9aa';
 const rain=Number(obs?.rain_mm),gust=Number(obs?.wind_speed_kmh),trend=pressureTrend(payload);
 const radius=Number.isFinite(rain)&&rain>0?Math.min(13,7+rain/4):Number.isFinite(gust)&&gust>=50?10:7;
 const html='<b>'+esc(station.name||('Estación '+station.station_id))+'</b><br>AgroClima · ID '+station.station_id+'<br><b>Estado:</b> '+esc(quality.label)+'<br><b>Última observación:</b> '+esc(when(obs?.observed_at_local))+'<br><b>Temperatura:</b> '+fmt(obs?.temperature_c)+' °C · <b>HR:</b> '+fmt(obs?.humidity_pct,0)+'%<br><b>Presión:</b> '+fmt(obs?.pressure_hpa)+' hPa<br><b>Viento:</b> '+fmt(obs?.wind_speed_kmh)+' km/h · <b>Lluvia:</b> '+fmt(obs?.rain_mm)+' mm<br><b>Tendencia de presión (2–4 h):</b> '+(trend?((trend.delta>0?'+':'')+fmt(trend.delta)+' hPa en '+fmt(trend.hours,1)+' h'):'Sin intervalo comparable')+'<br><small>Lectura publicada por AgroClima; antigüedad calculada desde la hora de observación, no desde la consulta.</small>'+(payload?.source_url?'<br><a href="'+esc(payload.source_url)+'" target="_blank" rel="noopener noreferrer">Abrir ficha original AgroClima ↗</a>':'');
 if(marker){marker.setStyle({color,fillColor:color,radius});marker.setPopupContent(html);return;}
 const m=L.circleMarker([Number(station.latitude),Number(station.longitude)],{radius,color,weight:1.5,fillColor:color,fillOpacity:.9,bubblingMouseEvents:false}).bindPopup(html);
 m.addTo(stationLayer);markers.set(station.station_id,m);
}
function renderStationTable(){
 const rows=liveStations.map(s=>({s,p:readings.get(s.station_id),o:readings.get(s.station_id)?.latest_observation,q:freshness(readings.get(s.station_id))}));
 const host=$('lnm-storm-stations');if(!host)return;
 host.innerHTML='<div class="lnm-storm-table-wrap"><table class="lnm-storm-table"><thead><tr><th>Estación</th><th>Estado</th><th>Última obs.</th><th>Lluvia</th><th>Viento</th><th>Presión</th><th>Δ presión 2–4 h</th></tr></thead><tbody>'+rows.map(({s,p,o,q})=>'<tr><td>'+esc((s.name||'').replace(/^Estación:\s*/i,''))+'</td><td><span class="lnm-storm-pill '+q.state+'">'+esc(q.label)+'</span></td><td>'+esc(when(o?.observed_at_local))+'</td><td>'+fmt(o?.rain_mm)+' mm</td><td>'+fmt(o?.wind_speed_kmh)+' km/h</td><td>'+fmt(o?.pressure_hpa)+' hPa</td><td>'+((pressureTrend(p))?((pressureTrend(p).delta>0?'+':'')+fmt(pressureTrend(p).delta)+' hPa'):'—')+'</td></tr>').join('')+'</tbody></table></div>';
 const fresh=rows.filter(x=>x.q.state==='fresh').length,delayed=rows.filter(x=>x.q.state==='delayed').length;
 $('lnm-storm-station-summary').textContent=rows.length+' estaciones consultadas · '+fresh+' recientes · '+delayed+' demoradas · '+(rows.length-fresh-delayed)+' antiguas o sin lectura.';
}
async function fetchJson(url,timeout=18000){const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),timeout);try{const r=await fetch(url,{cache:'no-store',signal:controller.signal,headers:{Accept:'application/json'}});if(!r.ok)throw Error('HTTP '+r.status);return await r.json();}finally{clearTimeout(timer);}}
async function loadRadar(){
 const status=$('lnm-storm-radar-status');
 try{
  const data=await fetchJson('https://api.rainviewer.com/public/weather-maps.json');
  radarHost=data.host||'https://tilecache.rainviewer.com';
  frames=[...(data.radar?.past||[]).filter(f=>f.path&&Number.isFinite(Number(f.time))).slice(-9).map(f=>({...f,frame_kind:'observed'})),...(data.radar?.nowcast||[]).filter(f=>f.path&&Number.isFinite(Number(f.time))).slice(0,3).map(f=>({...f,frame_kind:'nowcast'}))];
  if(!frames.length)throw Error('RainViewer no publicó cuadros de radar recientes.');
  currentFrame=frames.length-1;
  const input=$('lnm-storm-frame');input.max=String(frames.length-1);input.value=String(currentFrame);
  updateRadarFrame();
  if($('lnm-storm-frame-count'))$('lnm-storm-frame-count').textContent=String(frames.length);
  if(status)status.textContent='Radar compuesto · '+frames.filter(f=>f.frame_kind==='observed').length+' cuadros recientes + '+frames.filter(f=>f.frame_kind==='nowcast').length+' cuadros de extrapolación (nowcast).';
 }catch(error){frames=[];if(radarLayer&&map)map.removeLayer(radarLayer);radarLayer=null;const slider=$('lnm-storm-frame');if(slider){slider.max='0';slider.value='0';}if($('lnm-storm-frame-count'))$('lnm-storm-frame-count').textContent='0';if($('lnm-storm-frame-time'))$('lnm-storm-frame-time').textContent='—';if(status)status.textContent='Radar no disponible: '+error.message+'. La capa anterior se retiró para no mostrarla como actual.';}
}
function updateRadarFrame(){
 const frame=frames[currentFrame];if(!frame||!map)return;
 const url=radarHost+frame.path+'/256/{z}/{x}/{y}/2/1_1.png';
 if(radarLayer)map.removeLayer(radarLayer);
 radarLayer=L.tileLayer(url,{opacity:.72,attribution:'Radar © <a href="https://www.rainviewer.com/" target="_blank" rel="noopener noreferrer">RainViewer</a>',crossOrigin:true,tileSize:256,maxNativeZoom:7,maxZoom:17});
 if($('lnm-storm-show-radar')?.checked)radarLayer.addTo(map);
 const stamp=$('lnm-storm-frame-time');if(stamp)stamp.textContent=(frame.frame_kind==='nowcast'?'NOWCAST · ':'OBSERVADO · ')+whenUTC(Number(frame.time)*1000)+' UTC';
}
function stopPlay(){if(playTimer)clearInterval(playTimer);playTimer=null;const b=$('lnm-storm-play');if(b)b.textContent='▶ Reproducir';}
function play(){if(playTimer){stopPlay();return;}if(frames.length<2)return;const b=$('lnm-storm-play');if(b)b.textContent='Ⅱ Pausar';playTimer=setInterval(()=>{currentFrame=(currentFrame+1)%frames.length;$('lnm-storm-frame').value=String(currentFrame);updateRadarFrame();},850);}
async function loadStations(){
 const status=$('lnm-storm-station-summary');
 try{
  const inventory=await fetchJson(INVENTORY);
  stations=(inventory.stations||[]).filter(s=>Number.isFinite(Number(s.station_id))&&Number.isFinite(Number(s.latitude))&&Number.isFinite(Number(s.longitude))&&Number(s.latitude)>=-90&&Number(s.latitude)<=90&&Number(s.longitude)>=-180&&Number(s.longitude)<=180);
  if(!stations.length)throw Error('El inventario no contiene estaciones con coordenadas válidas.');
  stations.forEach(s=>addStationMarker(s));
  liveStations=selectNationalSample(stations,12);
  if($('lnm-storm-station-count'))$('lnm-storm-station-count').textContent=String(stations.length);
  if(status)status.textContent=stations.length+' estaciones AgroClima georreferenciadas en Argentina; '+liveStations.length+' puntos distribuidos se consultan como muestra operativa nacional.';
 }catch(error){if(status)status.textContent='No se pudo cargar el inventario regional: '+error.message;}
}
function selectNationalSample(items,limit){
 const targets=[];
 for(const lat of [-25,-35,-45])for(const lon of [-70,-64,-58,-54])targets.push({lat,lon});
 const available=[...items],chosen=[];
 targets.forEach(target=>{
  if(!available.length||chosen.length>=limit)return;
  let bestIndex=0,bestScore=Infinity;
  available.forEach((station,index)=>{const dy=(Number(station.latitude)-target.lat)*Math.cos(target.lat*Math.PI/180),dx=Number(station.longitude)-target.lon,score=dy*dy+dx*dx;if(score<bestScore){bestScore=score;bestIndex=index;}});
  chosen.push(available.splice(bestIndex,1)[0]);
 });
 return chosen;
}
async function loadLiveStations(){
 const selected=liveStations;
 const base=window.LNM_AGROCLIMA_API_BASE_URL;
 if(!base){setStatus('API AgroClima no configurada; se muestran las ubicaciones nacionales del inventario, sin lecturas en vivo.');renderStationTable();return;}
 let completed=0,failed=0,index=0;
 async function worker(){
  while(index<selected.length){
   const s=selected[index++];
   try{const data=await fetchJson(base+'/station?id='+encodeURIComponent(s.station_id)+'&format=compact',16000);if(data.ok&&data.latest_observation){readings.set(s.station_id,data);addStationMarker(s);}else failed++;}
   catch(e){failed++;}
   completed++;
  }
 }
 await Promise.all(Array.from({length:4},worker));
 renderStationTable();
 setStatus('Muestra nacional AgroClima: '+completed+' estaciones consultadas · '+failed+' sin respuesta válida. No representa cobertura homogénea ni un censo de telemetría.');
}
async function loadModelPotential(){
 const selected=liveStations;
 if(!selected.length)return;
 const lat=selected.map(s=>Number(s.latitude)).join(','),lon=selected.map(s=>Number(s.longitude)).join(',');
 try{
  const url='https://api.open-meteo.com/v1/forecast?latitude='+encodeURIComponent(lat)+'&longitude='+encodeURIComponent(lon)+'&hourly=cape,thunderstorm_probability,precipitation_probability,precipitation,wind_gusts_10m&forecast_hours=48&timezone=America%2FArgentina%2FCordoba';
  const data=await fetchJson(url,25000),items=Array.isArray(data)?data:[data];
  modelRows=items.map((d,i)=>{
   const h=d.hourly||{},now=Date.now(),end=now+6*3600000;
   const future=(h.time||[]).map((value,index)=>({index,time:new Date(value).getTime()})).filter(x=>Number.isFinite(x.time)&&x.time>=now-30*60000&&x.time<=end);
   const values=key=>future.map(x=>(h[key]||[])[x.index]).filter(Number.isFinite);
   const prob=values('thunderstorm_probability'),cape=values('cape'),rain=values('precipitation_probability'),gust=values('wind_gusts_10m');
   const maxProb=prob.length?Math.max(...prob):null,maxCape=cape.length?Math.max(...cape):null,maxRain=rain.length?Math.max(...rain):null,maxGust=gust.length?Math.max(...gust):null;
   let label='Sin señal destacada del modelo';
   if(maxProb!==null&&maxProb>=50&&maxCape!==null&&maxCape>=1000)label='Potencial convectivo elevado';
   else if((maxProb!==null&&maxProb>=30)||(maxCape!==null&&maxCape>=700))label='Vigilancia de convección';
   return {station:selected[i],prob:maxProb,cape:maxCape,rain:maxRain,gust:maxGust,label};
  });
  const host=$('lnm-storm-models');
  if(host)host.innerHTML='<div class="lnm-storm-table-wrap"><table class="lnm-storm-table"><thead><tr><th>Punto</th><th>Prob. tormenta máx.</th><th>CAPE máx.</th><th>Ráfaga pronosticada</th><th>Señal del modelo</th></tr></thead><tbody>'+modelRows.map(r=>'<tr><td>'+esc((r.station.name||'').replace(/^Estación:\s*/i,''))+'</td><td>'+fmt(r.prob,0)+'%</td><td>'+fmt(r.cape,0)+' J/kg</td><td>'+fmt(r.gust,0)+' km/h</td><td>'+esc(r.label)+'</td></tr>').join('')+'</tbody></table></div>';
  $('lnm-storm-model-status').textContent='Open-Meteo · próximos 6 h · puntos de grilla próximos a estaciones. Son variables de pronóstico, no detecciones ni mediciones.';
 }catch(error){$('lnm-storm-model-status').textContent='No se pudo consultar el potencial convectivo modelado: '+error.message;$('lnm-storm-models').textContent='No se muestran valores anteriores como si fueran actuales.';}
}
function parseCapPoint(value){
 const pair=String(value||'').trim().split(',');
 if(pair.length<2)return null;
 const lat=Number(pair[0]),lon=Number(pair[1]);
 return Number.isFinite(lat)&&Number.isFinite(lon)&&Math.abs(lat)<=90&&Math.abs(lon)<=180?[lat,lon]:null;
}
function alertTouchesRegion(alert){
 // CAP oficiales se muestran para todo el país; no hay filtro provincial fijo.
 return Boolean(alert && Array.isArray(alert.areas));
}
function drawAlertGeometry(alert){
 (alert.areas||[]).forEach(area=>{
  (area.polygon||[]).forEach(raw=>{
   const points=raw.trim().split(/\s+/).map(parseCapPoint).filter(Boolean);
   if(points.length>=3){
    L.polygon(points,{color:'#e7ad52',weight:2,fillColor:'#e7ad52',fillOpacity:.13,bubblingMouseEvents:false}).bindPopup('<b>'+esc(alert.headline||alert.event||'Alerta SMN')+'</b><br>'+esc(area.description||'Área definida en CAP')+'<br>Vigencia hasta: '+esc(when(alert.expires))+'<br><a href="'+esc(alert.cap_url)+'" target="_blank" rel="noopener noreferrer">Documento oficial ↗</a>').addTo(alertLayer);
   }
  });
  (area.circle||[]).forEach(raw=>{
   const parts=raw.trim().split(/\s+/),center=parseCapPoint(parts[0]),radius=Number(parts[1]);
   if(center&&Number.isFinite(radius)&&radius>0&&radius<=1000){
    L.circle(center,{radius:radius*1000,color:'#e7ad52',weight:2,fillColor:'#e7ad52',fillOpacity:.1,bubblingMouseEvents:false}).bindPopup('<b>'+esc(alert.headline||alert.event||'Alerta SMN')+'</b><br>'+esc(area.description||'Área definida en CAP')+'<br>Vigencia hasta: '+esc(when(alert.expires))+'<br><a href="'+esc(alert.cap_url)+'" target="_blank" rel="noopener noreferrer">Documento oficial ↗</a>').addTo(alertLayer);
   }
  });
 });
}
async function loadAlerts(){
 const host=$('lnm-storm-alerts');if(!host)return;
 try{
  const data=await fetchJson(ALERTS);
  if(data.status==='pending_first_ingestion'){if(alertLayer)alertLayer.clearLayers();host.textContent='La ingesta oficial todavía no completó su primera ejecución.';return;}
  if(data.status==='unavailable'){if(alertLayer)alertLayer.clearLayers();host.textContent='No se pudo consultar ninguna fuente oficial en la última ejecución ('+when(data.last_checked_at)+'). El estado actual es desconocido; verificá el SMN.';return;}
  const alerts=(data.alerts||[]).filter(alertTouchesRegion);
  if(alertLayer){alertLayer.clearLayers();alerts.forEach(drawAlertGeometry);}
  if(data.status==='partial'&&!alerts.length){host.textContent='Ingesta parcial: no se pudo confirmar el estado regional completo. Consultá el visor oficial del SMN.';return;}
  const partialNote=data.status==='partial'?'<p class="lnm-alert-scope">Ingesta parcial · último intento '+esc(when(data.last_checked_at))+': una o más fuentes no respondieron; el listado puede estar incompleto.</p>':'';
  host.innerHTML=partialNote+(alerts.length?alerts.map(a=>'<article class="lnm-storm-alert"><b>'+esc(a.headline||a.event||'Aviso SMN')+'</b>'+esc((a.area_descriptions||[]).join(' · '))+' · vence '+esc(when(a.expires))+'<br><a href="'+esc(a.cap_url)+'" target="_blank" rel="noopener noreferrer">Documento oficial ↗</a></article>').join(''):(data.status==='partial'?'Ingesta parcial: no hay coincidencias regionales verificadas. Consultá el mapa oficial del SMN.':'No hay coincidencias regionales en el snapshot actual. Consultá el mapa oficial del SMN para confirmar el área y vigencia.'));
 }catch(error){if(alertLayer)alertLayer.clearLayers();host.textContent='No se pudo consultar el archivo de alertas: '+error.message+'. Estado desconocido.';}
}
async function refresh(){
 if(busy)return;busy=true;
 const b=$('lnm-storm-refresh');if(b){b.disabled=true;b.textContent='Actualizando…'}
 try{await loadRadar();await loadStations();await Promise.all([loadLiveStations(),loadModelPotential(),loadAlerts()]);$('lnm-storm-updated').textContent='Última actualización del centro: '+when(new Date());}
 finally{busy=false;if(b){b.disabled=false;b.textContent='↻ Actualizar vigilancia'}}
}
function init(){
 if(!$('lnm-storm-desk')||!window.L)return;
 map=L.map('lnm-storm-map',{zoomControl:true}).fitBounds([[-55.2,-73.6],[-21.7,-53.5]],{padding:[12,12]});
 L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:17,attribution:'© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors'}).addTo(map);
 stationLayer=L.layerGroup().addTo(map);
 coverageLayer=L.tileLayer(radarHost+'/v2/coverage/0/256/{z}/{x}/{y}/0/0_0.png',{opacity:.28,attribution:'Cobertura © <a href="https://www.rainviewer.com/" target="_blank" rel="noopener noreferrer">RainViewer</a>',crossOrigin:true,tileSize:256,maxNativeZoom:7,maxZoom:17});
 if($('lnm-storm-show-coverage')?.checked)coverageLayer.addTo(map);
 alertLayer=L.layerGroup().addTo(map);
 $('lnm-storm-show-radar')?.addEventListener('change',e=>{if(!radarLayer)return;if(e.target.checked)radarLayer.addTo(map);else map.removeLayer(radarLayer)});
 $('lnm-storm-show-coverage')?.addEventListener('change',e=>{if(!coverageLayer)return;if(e.target.checked)coverageLayer.addTo(map);else map.removeLayer(coverageLayer)});
 $('lnm-storm-frame')?.addEventListener('input',e=>{stopPlay();currentFrame=Number(e.target.value);updateRadarFrame()});
 $('lnm-storm-play')?.addEventListener('click',play);
 $('lnm-storm-show-stations')?.addEventListener('change',e=>{if(e.target.checked)stationLayer.addTo(map);else map.removeLayer(stationLayer)});
 $('lnm-storm-show-alerts')?.addEventListener('change',e=>{if(e.target.checked)alertLayer.addTo(map);else map.removeLayer(alertLayer)});
 $('lnm-storm-refresh')?.addEventListener('click',refresh);
 $('lnm-storm-track-toggle')?.addEventListener('click',toggleTracking);
 $('lnm-storm-track-undo')?.addEventListener('click',undoTrackPoint);
 $('lnm-storm-track-clear')?.addEventListener('click',clearTrack);
 $('lnm-storm-track-export')?.addEventListener('click',exportTrack);
 map.on('click',addTrackPoint);
 trackLayer=L.layerGroup().addTo(map);
 loadTrack();
 refresh();
 window.setInterval(()=>{if(document.visibilityState==='visible')refresh()},10*60*1000);
 setTimeout(()=>map.invalidateSize(),300);
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
(()=>{'use strict';
const $=id=>document.getElementById(id);
const fmtDate=(date)=>new Intl.DateTimeFormat('es-AR',{dateStyle:'short',timeStyle:'short',timeZone:'UTC'}).format(date)+' UTC';
const set=(id,state,title,detail)=>{const node=$(id);if(!node)return;node.className='lnm-health-value '+state;node.textContent=title;const note=$(id.replace('-state','-detail'));if(note)note.textContent=detail||''};
async function checkRadar(){
 set('lnm-live-radar-state','loading','Consultando…','RainViewer · manifiesto de cuadros');
 try{
  const response=await fetch('https://api.rainviewer.com/public/weather-maps.json',{cache:'no-store'});
  if(!response.ok)throw Error('HTTP '+response.status);
  const data=await response.json(),frames=data.radar?.past||[];
  if(!frames.length)throw Error('El proveedor no publicó cuadros recientes');
  const latest=frames.reduce((a,b)=>Number(a.time)>Number(b.time)?a:b),date=new Date(Number(latest.time)*1000),age=(Date.now()-date.getTime())/60000;
  const state=age<=30?'ok':'error',label=age<=30?'Cuadros recientes':'Cuadro demorado';
  set('lnm-live-radar-state',state,label,frames.length+' cuadros · último: '+fmtDate(date)+' · antigüedad aproximada: '+Math.max(0,Math.round(age))+' min. Mosaico compuesto de cobertura parcial.');
 }catch(error){set('lnm-live-radar-state','error','No disponible',error.message+' · No se reutilizan cuadros antiguos como actuales.')}
}
function checkGoes(){
 set('lnm-live-goes-state','loading','Comprobando…','NOAA / NESDIS · GOES-19 ABI GeoColor');
 const image=new Image();let finished=false;
 const finish=(ok)=>{if(finished)return;finished=true;clearTimeout(timer);set('lnm-live-goes-state',ok?'ok':'error',ok?'Imagen accesible':'No disponible',ok?'NOAA entrega una imagen GeoColor. La hora exacta de adquisición debe verificarse en el visor del producto.':'No se pudo descargar el producto GeoColor en esta consulta.')};
 const timer=setTimeout(()=>finish(false),18000);
 image.onload=()=>finish(true);image.onerror=()=>finish(false);
 image.src='https://cdn.star.nesdis.noaa.gov/GOES19/ABI/FD/GEOCOLOR/1808x1808.jpg?check='+Date.now();
}
const products={
 SMN_RADAR:'Radar oficial del Servicio Meteorológico Nacional · mosaicos y radares individuales; el visor informa las limitaciones de cada producto.',
 WEBMET25:'Visor meteorológico WebMet25 · OHMC; disponibilidad y capas dependen del proveedor.',
 EXTENT3:'GLM FED3 + GeoColor · actividad eléctrica en ventanas aproximadas de cinco minutos.',
 GEOCOLOR:'ABI GeoColor · color verdadero de día y composición infrarroja de noche.',
 '13':'ABI banda 13 · infrarrojo de ventana; temperatura de brillo de la escena.',
 '8':'ABI banda 8 · vapor de agua en niveles medios/altos.',
 '11':'ABI banda 11 · fase y microfísica de nubes.',
 '2':'ABI banda 2 · visible; requiere iluminación solar.'
};
function loadProduct(reload=false){
 const select=$('lnm-live-product'),frame=$('lnm-live-noaa-frame'),link=$('lnm-live-open-noaa');
 if(!select||!frame)return;
 const url=select.value==='SMN_RADAR'?'https://ws2.smn.gob.ar/radar':select.value==='WEBMET25'?'https://webmet.ohmc.ar/':'https://www.star.nesdis.noaa.gov/GOES/sector_band.php?band='+encodeURIComponent(select.value)+'&length=24&sat=G19&sector=ssa';
 if(reload||!frame.src.startsWith(url))frame.src=url;
 if(link)link.href=url;
 const note=$('lnm-live-viewer-note');if(note)note.textContent=products[select.value]+' La hora de cada imagen se muestra dentro del producto NOAA.';
}
async function refresh(){
 const button=$('lnm-live-refresh'),stamp=$('lnm-live-updated');
 if(button){button.disabled=true;button.textContent='Consultando…'}
 if(stamp)stamp.textContent='Consulta iniciada · '+new Date().toLocaleString('es-AR');
 await Promise.all([checkRadar(),Promise.resolve(checkGoes())]);
 loadProduct(true);
 if(stamp)stamp.textContent='Última comprobación · '+new Date().toLocaleString('es-AR');
 if(button){button.disabled=false;button.textContent='↻ Actualizar fuentes'}
}
function init(){
 if(!$('lnm-live-observatory'))return;
 $('lnm-live-refresh')?.addEventListener('click',refresh);
 $('lnm-live-product')?.addEventListener('change',()=>loadProduct(true));
 const frame=$('lnm-live-noaa-frame');
 frame?.addEventListener('load',()=>{const note=$('lnm-live-viewer-note');if(note)note.dataset.loaded='true'});
 frame?.addEventListener('error',()=>{const note=$('lnm-live-viewer-note');if(note)note.textContent='No se pudo cargar el visor embebido. Abrí el producto directamente en NOAA.'});
 refresh();
 window.setInterval(()=>{if(document.visibilityState==='visible')refresh()},5*60*1000);
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
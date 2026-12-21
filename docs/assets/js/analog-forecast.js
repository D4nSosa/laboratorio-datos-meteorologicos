(()=>{'use strict';
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=v=>v===null||v===undefined||!Number.isFinite(Number(v))?null:Number(v);
const url=(base,params)=>base+'?'+new URLSearchParams(params);
const quantile=(values,p)=>{const a=values.map(Number).filter(Number.isFinite).sort((x,y)=>x-y);if(!a.length)return null;const x=(a.length-1)*p,lo=Math.floor(x),hi=Math.ceil(x);return a[lo]+(a[hi]-a[lo])*(x-lo)};
const mean=a=>a.length?a.reduce((x,y)=>x+y,0)/a.length:null;
const sd=a=>{const m=mean(a);return m===null?1:Math.sqrt(mean(a.map(x=>(x-m)**2)))||1};
const dayOfYear=s=>{const d=new Date(s+'T00:00:00Z'),y=d.getUTCFullYear();return Math.floor((d-Date.UTC(y,0,0))/86400000)};
const seasonDistance=(a,b)=>{const d=Math.abs(a-b);return Math.min(d,365-d)};
async function getJson(u){const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),45000);try{const r=await fetch(u,{cache:'no-store',signal:ctl.signal});if(!r.ok)throw Error('HTTP '+r.status);return await r.json()}finally{clearTimeout(timer)}}
function setStatus(s){const e=$('analog-forecast-status');if(e)e.textContent=s}
function render(rows,analogCount,model,origin,analogDates){
 const host=$('analog-forecast-table'),summary=$('analog-forecast-summary');
 if(!rows.length){host.innerHTML='<p class="lab-muted">No se pudieron construir resultados para el período.</p>';return}
 const fmt=(v,d=1)=>v===null?'—':Number(v).toLocaleString('es-AR',{maximumFractionDigits:d});
 summary.innerHTML='<div class="lab-muted"><b>Motor de analogías:</b> '+analogCount+' situaciones históricas seleccionadas · ERA5 1991–2020 · estado inicial '+esc(origin)+' · modelo de contraste '+esc(model)+'.<br><b>Fechas análogas recientes:</b> '+analogDates.map(esc).join(' · ')+'</div>';
 host.innerHTML='<div class="lab-table-wrap"><table><thead><tr><th>Fecha</th><th>Modelo lluvia mm</th><th>Análogo P50 mm</th><th>Rango P10–P90 mm</th><th>P lluvia ≥1 mm</th><th>Modelo T media °C</th><th>Análogo T P50 °C</th><th>Rango T P10–P90 °C</th></tr></thead><tbody>'+rows.map(r=>'<tr><td>'+esc(r.date)+'</td><td>'+fmt(r.modelRain)+'</td><td>'+fmt(r.analogRain)+'</td><td>'+fmt(r.rainLow)+'–'+fmt(r.rainHigh)+'</td><td>'+fmt(r.rainProbability,0)+'%</td><td>'+fmt(r.modelTemp)+'</td><td>'+fmt(r.analogTemp)+'</td><td>'+fmt(r.tempLow)+'–'+fmt(r.tempHigh)+'</td></tr>').join('')+'</tbody></table></div>';
}
async function run(){
 const button=$('analog-forecast-run');if(button)button.disabled=true;
 try{
  const lat=Number($('lab-lat')?.value),lon=Number($('lab-lon')?.value),model=$('forecast-model')?.value||'best_match';
  if(!Number.isFinite(lat)||!Number.isFinite(lon)||lat < -56||lat > -21||lon < -74||lon > -53)throw Error('Primero seleccioná una localidad argentina en el módulo de pronóstico.');
  setStatus('Descargando estado reciente y pronóstico numérico…');
  const recent=await getJson(url('https://api.open-meteo.com/v1/forecast',{latitude:lat,longitude:lon,timezone:'UTC',past_days:7,forecast_days:9,models:model,daily:'temperature_2m_mean,precipitation_sum'}));
  const today=new Date().toISOString().slice(0,10),rTimes=recent.daily?.time||[];
  const past=rTimes.map((date,i)=>({date,temp:num(recent.daily.temperature_2m_mean?.[i]),rain:num(recent.daily.precipitation_sum?.[i])})).filter(x=>x.date<today&&x.temp!==null&&x.rain!==null).slice(-7);
  if(past.length!==7)throw Error('La fuente no entregó siete días recientes completos para construir la condición inicial.');
  setStatus('Consultando ERA5 1991–2020 y buscando situaciones atmosféricas análogas…');
  const history=await getJson(url('https://archive-api.open-meteo.com/v1/archive',{latitude:lat,longitude:lon,start_date:'1991-01-01',end_date:'2020-12-31',daily:'temperature_2m_mean,precipitation_sum',timezone:'UTC',models:'era5'}));
  const hTimes=history.daily?.time||[],hTemp=history.daily?.temperature_2m_mean||[],hRain=history.daily?.precipitation_sum||[];
  if(hTimes.length<7000)throw Error('La serie ERA5 histórica es incompleta ('+hTimes.length+' días); no se genera una predicción con muestra insuficiente.');
  const allT=hTemp.map(num).filter(x=>x!==null),allP=hRain.map(x=>x===null||x===undefined?null:Math.log1p(Math.max(0,Number(x)))).filter(x=>x!==null);
  const scaleT=sd(allT),scaleP=sd(allP),targetDoy=dayOfYear(past[past.length-1].date);
  const candidates=[];
  for(let i=6;i<hTimes.length-7;i++){
   if(Number(hTimes[i].slice(0,4))>=2021)continue;
   if(seasonDistance(dayOfYear(hTimes[i]),targetDoy)>60)continue;
   let score=0,valid=true;
   for(let k=0;k<7;k++){
    const ht=num(hTemp[i-6+k]),hp=num(hRain[i-6+k]),ct=past[k].temp,cp=past[k].rain;
    if(ht===null||hp===null){valid=false;break}
    score+=((ht-ct)/scaleT)**2+((Math.log1p(Math.max(0,hp))-Math.log1p(Math.max(0,cp)))/scaleP)**2;
   }
   if(valid)candidates.push({index:i,score:score/14,date:hTimes[i]});
  }
  candidates.sort((a,b)=>a.score-b.score);
  const selected=candidates.slice(0,30);
  if(selected.length<10)throw Error('Solo se encontraron '+selected.length+' análogos completos; se requieren al menos diez.');
  const future=recent.daily.time.map((date,i)=>({date,modelRain:num(recent.daily.precipitation_sum?.[i]),modelTemp:num(recent.daily.temperature_2m_mean?.[i])})).filter(x=>x.date>past[past.length-1].date).slice(0,7);
  if(future.length<5)throw Error('No hay suficientes días futuros para contrastar el resultado.');
  const rows=future.map((f,lead)=>{
   const rain=[],temp=[];
   for(const a of selected){const idx=a.index+1+lead,p=num(hRain[idx]),t=num(hTemp[idx]);if(p!==null)rain.push(p);if(t!==null)temp.push(t)}
   return {date:f.date,modelRain:f.modelRain,analogRain:quantile(rain,.5),rainLow:quantile(rain,.1),rainHigh:quantile(rain,.9),rainProbability:rain.length?100*rain.filter(x=>x>=1).length/rain.length:null,modelTemp:f.modelTemp,analogTemp:quantile(temp,.5),tempLow:quantile(temp,.1),tempHigh:quantile(temp,.9)};
  });
  render(rows,selected.length,model,past[0].date+' a '+past[6].date,selected.slice(0,8).map(x=>x.date));
  setStatus('Cálculo completado. Análogos históricos experimentales; no se ha medido aún su habilidad predictiva mediante backtesting independiente.');
 }catch(e){setStatus('No se pudo calcular el pronóstico histórico: '+e.message);const host=$('analog-forecast-table');if(host)host.innerHTML='';const summary=$('analog-forecast-summary');if(summary)summary.innerHTML=''}
 finally{if(button)button.disabled=false}
}
function init(){const button=$('analog-forecast-run');if(button)button.addEventListener('click',run)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
import {messages, translate} from './i18n.js';
import {calculateIndicators} from './indicators.js';
import {parseCSV} from './csv.js';
import {DashboardChart, format} from './chart.js';

const $ = id => document.getElementById(id);
let bars = [], rows = [];
const language = () => $('language').value;
const t = key => translate(key, language());
const chart = new DashboardChart($('chart'), messages.zh.noData);

function renderCards() {
  const row = rows.at(-1);
  if (!row) { $('cards').innerHTML = ''; return; }
  const labels=t('cards'), css=row.signal.toLowerCase(), items=[[labels[0],row.signal,css],[labels[1],format(row.close),''],[labels[2],String(row.score),css],[labels[3],format(row.rsi),''],[labels[4],format(row.atr),''],[labels[5],format(row.stop),css]];
  $('cards').innerHTML=items.map(item=>`<div class="card"><div class="label">${item[0]}</div><div class="value ${item[2]}">${item[1]}</div></div>`).join('');
}

function renderTable() {
  $('tbody').innerHTML=rows.slice(Math.max(0,rows.length-30)).reverse().map(row=>`<tr><td>${row.timestamp}</td><td>${format(row.close)}</td><td>${format(row.ef)}</td><td>${format(row.es)}</td><td>${format(row.rsi)}</td><td>${format(row.atr)}</td><td>${row.score}</td><td class="${row.signal.toLowerCase()}">${row.signal}</td><td>${format(row.stop)}</td></tr>`).join('');
}

function render() { renderCards(); renderTable(); chart.setRows(rows); }

function applyLanguage() {
  const m=messages[language()];
  document.documentElement.lang=language()==='zh'?'zh-CN':'en';document.title=m.title;
  $('title').textContent=m.title;$('subtitle').textContent=m.subtitle;$('importText').textContent=m.import;$('languageText').textContent=m.language;$('themeText').textContent=m.theme;$('sizeText').textContent=m.size;$('apiKey').placeholder=m.optional;
  [$('theme').options[0],$('theme').options[1]].forEach((option,i)=>option.textContent=[m.dark,m.light][i]);
  [...$('uiSize').options].forEach((option,i)=>option.textContent=[m.small,m.medium,m.large][i]);
  [...document.querySelectorAll('.controls label')].forEach((label,i)=>label.firstChild.nodeValue=m.controls[i]);
  $('load').textContent=m.load;[...document.querySelectorAll('th')].forEach((cell,i)=>cell.textContent=m.headers[i]);
  [...document.querySelectorAll('.legend span')].forEach((item,i)=>item.lastChild.textContent=m.legend[i]);
  document.querySelector('.hint').textContent=m.hint;[...$('source').options].forEach((option,i)=>option.textContent=m.sources[i]);
  if (!rows.length) $('status').textContent=m.initial;
  chart.setNoDataText(m.noData);renderCards();renderTable();
}

function calculate() {
  try {
    rows=calculateIndicators(bars,{fast:+$('fast').value,slow:+$('slow').value,rsiPeriod:+$('rsiPeriod').value,atrPeriod:+$('atrPeriod').value,channel:+$('channel').value,atrStop:+$('atrStop').value});
    $('status').textContent=`${rows.length} ${t('localCalc')}`;render();
  } catch (error) {
    $('status').textContent=error.message==='PERIOD_ORDER'?(language()==='zh'?'快 EMA 必须小于慢 EMA':'Fast EMA must be below slow EMA'):error.message;
  }
}

async function loadMarket() {
  const source=$('source').value,symbol=$('symbol').value.trim(),interval=$('interval').value;
  $('status').textContent=t('loading');
  try {
    const query=new URLSearchParams({source,symbol,interval,limit:'500',range:interval==='1d'?'1y':'1mo'}),headers={},key=$('apiKey').value.trim();
    if(key)headers['X-Market-API-Key']=key;
    const response=await fetch(`/api/market?${query}`,{headers}),body=await response.json();
    if(!response.ok)throw new Error(body.error||t('requestFailed'));if(!Array.isArray(body.bars)||!body.bars.length)throw new Error(t('noSourceData'));
    bars=body.bars.map(bar=>({...bar,timestamp:typeof bar.timestamp==='number'?new Date(bar.timestamp).toLocaleString(document.documentElement.lang,{hour12:false}):bar.timestamp}));
    calculate();$('status').textContent=`${bars.length} ${t('bars')} · ${$('source').selectedOptions[0].textContent}`;
  } catch(error) { $('status').textContent=t('loadFailed')+error.message; }
}

function savePreferences(){localStorage.setItem('dashboard-language',language());localStorage.setItem('dashboard-theme',$('theme').value);localStorage.setItem('dashboard-size',$('uiSize').value);}
function restorePreferences(){ $('language').value=localStorage.getItem('dashboard-language')||'zh';$('theme').value=localStorage.getItem('dashboard-theme')||'dark';$('uiSize').value=localStorage.getItem('dashboard-size')||'medium';document.body.dataset.theme=$('theme').value;document.body.dataset.size=$('uiSize').value; }

function bindEvents() {
  $('language').onchange=()=>{savePreferences();applyLanguage();};
  $('theme').onchange=()=>{document.body.dataset.theme=$('theme').value;savePreferences();chart.draw();};
  $('uiSize').onchange=()=>{document.body.dataset.size=$('uiSize').value;savePreferences();chart.draw();};
  $('file').addEventListener('change',async event=>{try{bars=parseCSV(await event.target.files[0].text());calculate();}catch(error){$('status').textContent=(language()==='zh'?'导入失败：':'Import failed: ')+error.message;}});
  $('load').onclick=loadMarket;
  $('source').onchange=()=>{const defaults={binance:['BTCUSDT','5m'],yahoo:['GC=F','1d'],sina:['RB0','5m'],shfe:['rb2610','1d']}[$('source').value];$('symbol').value=defaults[0];$('interval').value=defaults[1];loadMarket();};
  $('interval').onchange=loadMarket;$('symbol').addEventListener('keydown',event=>{if(event.key==='Enter')loadMarket();});
  document.querySelectorAll('.controls input[type=number]').forEach(input=>input.addEventListener('change',calculate));
}

restorePreferences();bindEvents();applyLanguage();loadMarket();

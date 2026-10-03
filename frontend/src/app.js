const DEFAULT_DATA_URL = 'data/umbc_rss_synthetic_12_months_2026.csv';
let baseData = [];
let filteredData = [];
let timeView = 'month';
const $ = id => document.getElementById(id);

function parseCSV(text){
  const lines=text.trim().split(/\r?\n/).filter(Boolean); if(!lines.length) return [];
  const headers=splitCSVLine(lines[0]);
  return lines.slice(1).map(line=>{const values=splitCSVLine(line); const o={}; headers.forEach((h,i)=>o[h.trim()]=(values[i]??'').trim()); o.Count=Number(o.Count)||0; return o;});
}
function splitCSVLine(line){let out=[],cur='',q=false;for(let i=0;i<line.length;i++){const c=line[i];if(c==='"'){if(q&&line[i+1]==='"'){cur+='"';i++;}else q=!q;}else if(c===','&&!q){out.push(cur);cur='';}else cur+=c;}out.push(cur);return out;}
function parseDate(s){const [m,d,y]=s.split('/').map(Number);return new Date(y,m-1,d);}
function fmt(n){return Number(n||0).toLocaleString();}
function unique(arr){return [...new Set(arr)].filter(Boolean).sort();}
function loadExtra(){try{return JSON.parse(localStorage.getItem('retrieverExtraData')||'[]');}catch{return [];}}
function saveExtra(rows){localStorage.setItem('retrieverExtraData',JSON.stringify(rows));}
function recordKey(r){
  return [String(r.Department||'').trim(),String(r.Date||'').trim(),String(r['Service Type']||'').trim(),Number(r.Count)||0].join('|');
}
function dedupeRows(rows){
  const seen=new Set();
  return rows.filter(r=>{const key=recordKey(r);if(seen.has(key))return false;seen.add(key);return true;});
}

async function init(){
  const res=await fetch(DEFAULT_DATA_URL);
  const defaultRows=parseCSV(await res.text());
  const savedRows=loadExtra();
  baseData=dedupeRows(defaultRows.concat(savedRows));

  // Clean up duplicate rows that may have been saved by Version 1.
  // Only keep uploaded rows that are not already part of the bundled default dataset.
  const defaultKeys=new Set(defaultRows.map(recordKey));
  const cleanedExtra=dedupeRows(savedRows).filter(r=>!defaultKeys.has(recordKey(r)));
  saveExtra(cleanedExtra);

  populateFilters(); setDefaultDates(); applyFilters(); renderHistory(); bindEvents();
}
function populateFilters(){
  const programs=unique(baseData.map(r=>r.Department)); const services=unique(baseData.map(r=>r['Service Type']));
  $('programFilter').innerHTML='<option value="">All</option>'+programs.map(x=>`<option>${x}</option>`).join('');
  $('serviceFilter').innerHTML='<option value="">All</option>'+services.map(x=>`<option>${x}</option>`).join('');
}
function setDefaultDates(){
  const dates=baseData.map(r=>parseDate(r.Date)).filter(d=>!isNaN(d)); if(!dates.length)return;
  const max=new Date(Math.max(...dates));
  const start=new Date(max.getFullYear(),max.getMonth(),1); const end=new Date(max.getFullYear(),max.getMonth()+1,0);
  $('startDate').value=toInputDate(start); $('endDate').value=toInputDate(end);
}
function toInputDate(d){return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;}
function applyFilters(){
  const s=$('startDate').value?new Date($('startDate').value+'T00:00:00'):null; const e=$('endDate').value?new Date($('endDate').value+'T23:59:59'):null;
  const p=$('programFilter').value, st=$('serviceFilter').value;
  filteredData=baseData.filter(r=>{const d=parseDate(r.Date);return (!s||d>=s)&&(!e||d<=e)&&(!p||r.Department===p)&&(!st||r['Service Type']===st);});
  renderAll();
}
function sum(rows){return rows.reduce((a,r)=>a+(Number(r.Count)||0),0);}
function renderAll(){
  const total=sum(filteredData);
  const essential=sum(filteredData.filter(r=>r.Department==='Essential Needs and Connections'));
  const care=sum(filteredData.filter(r=>r.Department==='Retriever CARE'));
  const types=unique(filteredData.map(r=>r['Service Type'])).length;
  $('totalServices').textContent=fmt(total);
  $('essentialNeeds').textContent=fmt(essential);
  $('careServices').textContent=fmt(care);
  $('serviceTypes').textContent=types;
  $('totalEquation').textContent=`Σ Count = ${fmt(total)}`;
  $('essentialEquation').textContent=`Σ Essential Needs Count = ${fmt(essential)}`;
  $('careEquation').textContent=`Σ Retriever CARE Count = ${fmt(care)}`;
  $('typesEquation').textContent=`Unique Service Types = ${types}`;
  renderBars(); renderTime(); renderRecent(); renderPrograms(); renderYearComparison();
}
function renderBars(){
  const map={}; filteredData.forEach(r=>map[r['Service Type']]=(map[r['Service Type']]||0)+r.Count); const items=Object.entries(map).sort((a,b)=>b[1]-a[1]); const max=Math.max(...items.map(x=>x[1]),1);
  $('barChart').innerHTML=items.length?items.map(([k,v])=>`<div class="bar-row"><div class="bar-label" title="${k}">${k}</div><div class="bar-track"><div class="bar-fill" style="width:${v/max*100}%"></div></div><div class="bar-value">${fmt(v)}</div></div>`).join(''):'<div class="empty">No data available for the selected filters.</div>';
}
function renderTime(){
  const groups={}; filteredData.forEach(r=>{const d=parseDate(r.Date);let key,label;if(timeView==='year'){key=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;label=d.toLocaleString('en',{month:'short'});}else if(timeView==='quarter'){key=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;label=d.toLocaleString('en',{month:'short'});}else{key=toInputDate(d);label=`${d.getMonth()+1}/${d.getDate()}`;} if(!groups[key])groups[key]={label,value:0};groups[key].value+=r.Count;});
  const items=Object.entries(groups).sort((a,b)=>a[0].localeCompare(b[0])).map(x=>x[1]); const max=Math.max(...items.map(x=>x.value),1);
  $('timeChart').innerHTML=items.length?items.map(x=>`<div class="time-col"><div class="time-value">${fmt(x.value)}</div><div class="time-bar" style="height:${Math.max(4,x.value/max*175)}px"></div><div class="time-label">${x.label}</div></div>`).join(''):'<div class="empty">No data available for the selected filters.</div>';
}
function renderRecent(){
  const rows=[...filteredData].sort((a,b)=>parseDate(b.Date)-parseDate(a.Date));
  $('recentBody').innerHTML=rows.length?rows.map(r=>`<tr><td>${r.Date}</td><td>${r.Department}</td><td>${r['Service Type']}</td><td>${fmt(r.Count)}</td></tr>`).join(''):'<tr><td colspan="4" class="empty">No records found.</td></tr>';
}
function renderPrograms(){
  const names=['Essential Needs and Connections','Retriever CARE'];
  $('programSummary').innerHTML=names.map(n=>`<div class="program-item"><div class="program-name">${n}</div><div class="program-meta">${fmt(sum(filteredData.filter(r=>r.Department===n)))} services</div></div>`).join('');
}

function safeDateForYear(year, monthIndex, day){
  const d=new Date(year,monthIndex,day);
  if(d.getMonth()!==monthIndex){
    return new Date(year,monthIndex+1,0);
  }
  return d;
}
function renderYearComparison(){
  const target=$('yoyChart');
  const combinedEl=$('yoyCombined');
  const subtitle=$('yoySubtitle');
  if(!target)return;

  const sVal=$('startDate').value, eVal=$('endDate').value;
  if(!sVal||!eVal){
    target.innerHTML='<div class="empty">Select a start and end date to compare years.</div>';
    combinedEl.textContent='';
    return;
  }
  const s=new Date(sVal+'T00:00:00'), e=new Date(eVal+'T23:59:59');
  if(s.getFullYear()!==e.getFullYear()){
    target.innerHTML='<div class="empty">For Year-over-Year Comparison, choose a date range within one calendar year (for example, Jan 1–30).</div>';
    combinedEl.textContent='';
    subtitle.textContent='Choose a single-year date window to compare the same period across years.';
    return;
  }

  const p=$('programFilter').value, st=$('serviceFilter').value;
  const years=unique(baseData.map(r=>String(parseDate(r.Date).getFullYear()))).map(Number).sort((a,b)=>a-b);
  const results=years.map(year=>{
    const ys=safeDateForYear(year,s.getMonth(),s.getDate());
    const ye=safeDateForYear(year,e.getMonth(),e.getDate());
    ye.setHours(23,59,59,999);
    const rows=baseData.filter(r=>{
      const d=parseDate(r.Date);
      return d>=ys&&d<=ye&&(!p||r.Department===p)&&(!st||r['Service Type']===st);
    });
    return {year,total:sum(rows),rows:rows.length};
  }).filter(x=>x.rows>0);

  const monthDay=d=>`${String(d.getMonth()+1).padStart(2,'0')}/${String(d.getDate()).padStart(2,'0')}`;
  subtitle.textContent=`Same period each year: ${monthDay(s)}–${monthDay(e)}`;
  if(!results.length){
    target.innerHTML='<div class="empty">No matching data is available for this period.</div>';
    combinedEl.textContent='';
    return;
  }
  const max=Math.max(...results.map(x=>x.total),1);
  const combined=results.reduce((a,x)=>a+x.total,0);
  combinedEl.innerHTML=`<span>Combined</span><strong>${fmt(combined)}</strong>`;
  target.innerHTML=results.map(x=>`<div class="yoy-row"><div class="yoy-year">${x.year}</div><div class="yoy-track"><div class="yoy-fill" style="width:${x.total/max*100}%"></div></div><div class="yoy-total">${fmt(x.total)}</div><div class="yoy-rows">${fmt(x.rows)} rows</div></div>`).join('');
}

function setTimeView(view){
  timeView=view; document.querySelectorAll('.time-btn').forEach(b=>b.classList.toggle('active',b.dataset.view===view));
  const dates=baseData.map(r=>parseDate(r.Date)); const max=new Date(Math.max(...dates)); let s,e;
  if(view==='month'){s=new Date(max.getFullYear(),max.getMonth(),1);e=new Date(max.getFullYear(),max.getMonth()+1,0);}else if(view==='quarter'){const q=Math.floor(max.getMonth()/3)*3;s=new Date(max.getFullYear(),q,1);e=new Date(max.getFullYear(),q+3,0);}else{s=new Date(max.getFullYear(),0,1);e=new Date(max.getFullYear(),11,31);}
  $('startDate').value=toInputDate(s);$('endDate').value=toInputDate(e);applyFilters();
}
function showPage(name){document.querySelectorAll('.page').forEach(p=>p.classList.remove('active-page')); $(name+'Page').classList.add('active-page'); document.querySelectorAll('.nav-item[data-page]').forEach(b=>b.classList.toggle('active',b.dataset.page===name)); if(innerWidth<720)$('sidebar').classList.remove('open');}
function csvEscape(v){const s=String(v??'');return /[",\n]/.test(s)?`"${s.replaceAll('"','""')}"`:s;}
function exportFiltered(){const headers=['Department','Date','Service Type','Count','Food Weight'];const csv=[headers.join(','),...filteredData.map(r=>headers.map(h=>csvEscape(r[h])).join(','))].join('\n');const blob=new Blob([csv],{type:'text/csv'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='retriever-essentials-report.csv';a.click();URL.revokeObjectURL(a.href);}
function getUploadHistory(){
  try{return JSON.parse(localStorage.getItem('retrieverUploadHistory')||'[]');}
  catch{return [];}
}
function saveUploadHistory(history){
  localStorage.setItem('retrieverUploadHistory',JSON.stringify(history));
}
function renderHistory(){
  const h=getUploadHistory();
  $('historyBody').innerHTML=h.length?h.map((x,i)=>`<tr><td>${x.date}</td><td>${x.name}</td><td>${x.records}</td><td>${x.status}</td><td><button class="delete-history-btn" type="button" data-history-index="${i}" aria-label="Delete history entry for ${x.name}">Delete</button></td></tr>`).join(''):'<tr><td colspan="5" class="empty">No uploads yet.</td></tr>';
  document.querySelectorAll('.delete-history-btn').forEach(btn=>btn.onclick=()=>deleteHistoryEntry(Number(btn.dataset.historyIndex)));
}
function deleteHistoryEntry(index){
  const h=getUploadHistory();
  const entry=h[index];
  if(!entry)return;
  const ok=window.confirm(`Delete this Data History entry?

${entry.name}
${entry.date}

This only deletes the history log. Dashboard data will NOT be removed.`);
  if(!ok)return;
  h.splice(index,1);
  saveUploadHistory(h);
  renderHistory();
}

async function uploadCSV(){
  const f=$('csvFile').files[0];
  if(!f){$('uploadMessage').textContent='Please choose a CSV file.';return;}
  const rows=parseCSV(await f.text());
  const required=['Department','Date','Service Type','Count'];
  const valid=rows.length&&required.every(k=>Object.prototype.hasOwnProperty.call(rows[0],k));
  if(!valid){$('uploadMessage').textContent='Invalid CSV. Check the required columns.';return;}

  // A record is unique by Department + Date + Service Type + Count.
  // This prevents the bundled dataset or a previously uploaded CSV from being added twice.
  const existingKeys=new Set(baseData.map(recordKey));
  const fileKeys=new Set();
  const newRows=[];
  let duplicates=0;
  for(const row of rows){
    const key=recordKey(row);
    if(existingKeys.has(key)||fileKeys.has(key)){duplicates++;continue;}
    fileKeys.add(key);
    newRows.push(row);
  }

  if(newRows.length){
    const extra=dedupeRows(loadExtra().concat(newRows));
    saveExtra(extra);
    baseData=dedupeRows(baseData.concat(newRows));
  }

  let h=getUploadHistory();
  const status=newRows.length?'Success':'Duplicate - skipped';
  h.unshift({date:new Date().toLocaleString(),name:f.name,records:newRows.length,status:`${status}${duplicates?` (${duplicates} duplicate${duplicates===1?'':'s'})`:''}`});
  saveUploadHistory(h);
  populateFilters();applyFilters();renderHistory();
  $('uploadMessage').textContent=`Upload completed: ${rows.length} rows checked, ${newRows.length} new record${newRows.length===1?'':'s'} added, ${duplicates} duplicate record${duplicates===1?'':'s'} skipped.`;
}
function bindEvents(){
  $('applyBtn').onclick=applyFilters; document.querySelectorAll('.time-btn').forEach(b=>b.onclick=()=>setTimeView(b.dataset.view));
  $('programToggle').onclick=()=>$('programChildren').classList.toggle('hidden');
  document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>showPage(b.dataset.page));
  document.querySelectorAll('[data-program]').forEach(b=>b.onclick=()=>{$('programFilter').value=b.dataset.program;showPage('overview');applyFilters();});
  $('exportBtn').onclick=exportFiltered;$('reportExportBtn').onclick=exportFiltered;$('uploadBtn').onclick=uploadCSV;$('menuBtn').onclick=()=>$('sidebar').classList.toggle('open');
}
init().catch(err=>{console.error(err);document.body.insertAdjacentHTML('beforeend','<div class="empty">Could not load dashboard data. Run the site through the included local server.</div>');});

// ---------- V3 authentication, search, and report enhancements ----------
async function checkSession(){
  try{
    const r=await fetch('/api/session',{credentials:'same-origin',cache:'no-store'});
    const j=await r.json();
    setAuthenticated(Boolean(j.authenticated));
    if(!j.authenticated){
      $('loginPassword').value='';
      showPage('overview');
    }
  }catch{
    setAuthenticated(false);
  }
}
function setAuthenticated(ok){
  $('loginPage').classList.toggle('hidden',ok);
  $('appShell').classList.toggle('hidden-app',!ok);
}
async function login(){
  $('loginMessage').textContent='';
  const r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',cache:'no-store',body:JSON.stringify({email:$('loginEmail').value,password:$('loginPassword').value})});
  const j=await r.json();
  if(r.ok){setAuthenticated(true);showPage('overview');}else $('loginMessage').textContent=j.message||'Sign in failed.';
}
async function logout(){
  const btn=$('signOutBtn');
  if(btn){btn.disabled=true;btn.textContent='Signing Out...';}
  try{
    const r=await fetch('/api/logout',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:'{}',
      credentials:'same-origin',
      cache:'no-store'
    });
    if(!r.ok) throw new Error('Logout request failed');
    // Immediately hide protected UI, clear local UI state, then reload.
    setAuthenticated(false);
    $('loginPassword').value='';
    $('searchInput').value='';
    document.querySelector('.search-results')?.remove();
    // Reloading forces /api/session to be checked again with the deleted cookie.
    window.location.replace('/?signedout=1');
  }catch(err){
    console.error(err);
    // Fail closed: hide the dashboard even if the network request fails.
    setAuthenticated(false);
    $('loginMessage').textContent='Signed out locally. Refresh to confirm the session ended.';
  }finally{
    if(btn){btn.disabled=false;btn.textContent='Sign Out';}
  }
}
function updateReportSummary(){
  const total=sum(filteredData), p=$('programFilter').value||'All programs', st=$('serviceFilter').value||'All service types';
  const pairs=[['Date Range',`${$('startDate').value||'Any'} to ${$('endDate').value||'Any'}`],['Program',p],['Service Type',st],['Total Services',fmt(total)],['Rows Included',fmt(filteredData.length)],['Unique Service Types',unique(filteredData.map(r=>r['Service Type'])).length]];
  $('reportSummary').innerHTML=pairs.map(([a,b])=>`<div class="summary-item"><span>${a}</span><strong>${b}</strong></div>`).join('');
}
const SEARCH_ITEMS=[
  {label:'Dashboard Overview',detail:'Dashboard',type:'page',value:'overview'},
  {label:'Upload Data',detail:'Data',type:'page',value:'upload'},
  {label:'Data History',detail:'Data',type:'page',value:'history'},
  {label:'Reports',detail:'Data',type:'page',value:'reports'},
  {label:'Help',detail:'System',type:'page',value:'help'},
  {label:'Retriever CARE',detail:'Program',type:'program',value:'Retriever CARE'},
  {label:'Essential Needs & Connections',detail:'Program',type:'program',value:'Essential Needs and Connections'},
  {label:'Groceries',detail:'Service Type',type:'service',value:'Groceries'},
  {label:'Toiletries',detail:'Service Type',type:'service',value:'Toiletries'},
  {label:'Baby Items',detail:'Service Type',type:'service',value:'Baby Items'},
  {label:'Meal Swipes',detail:'Service Type',type:'service',value:'Meal Swipes'},
  {label:'Referral',detail:'Service Type',type:'service',value:'Referral'},
  {label:'Support / Care Coordination',detail:'Service Type',type:'service',value:'Support / Care Coordination'}
];
let activeSearchHits=[];
function runSearchResult(item){
  if(!item)return;
  document.querySelector('.search-results')?.remove();
  $('searchInput').value='';
  if(item.type==='page'){
    showPage(item.value);
    if(item.value==='reports')updateReportSummary();
  }else if(item.type==='program'){
    showPage('overview');
    $('programFilter').value=item.value;
    // Reset Service Type so an old incompatible service filter cannot hide the program results.
    $('serviceFilter').value='';
    applyFilters();
  }else if(item.type==='service'){
    showPage('overview');
    // Search by service across all programs unless the user later narrows Program manually.
    $('programFilter').value='';
    $('serviceFilter').value=item.value;
    applyFilters();
  }
  window.scrollTo({top:0,behavior:'smooth'});
}
function renderSearch(q){
  document.querySelector('.search-results')?.remove();
  const term=q.trim().toLowerCase();
  if(!term){activeSearchHits=[];return;}
  activeSearchHits=SEARCH_ITEMS.filter(x=>`${x.label} ${x.detail}`.toLowerCase().includes(term)).slice(0,7);
  const box=document.createElement('div');
  box.className='search-results';
  box.setAttribute('role','listbox');
  box.innerHTML=activeSearchHits.length
    ?activeSearchHits.map((x,i)=>`<button type="button" class="search-result" data-search-index="${i}" role="option"><strong>${x.label}</strong><small>${x.detail} · click to open</small></button>`).join('')
    :'<div class="search-result search-empty">No matching page, program, or service type.</div>';
  document.body.appendChild(box);
}
function activateSearchIndex(i){runSearchResult(activeSearchHits[i]);}
// Enhance existing render/show functions without changing the shared filtered-data model.
const _renderAll=renderAll; renderAll=function(){_renderAll(); if($('reportSummary'))updateReportSummary();};
const _showPage=showPage; showPage=function(name){_showPage(name); if(name==='reports')updateReportSummary();};

$('loginBtn').onclick=login;
$('loginPassword').addEventListener('keydown',e=>{if(e.key==='Enter')login();});
$('signOutBtn').addEventListener('click',e=>{e.preventDefault();logout();});
$('searchInput').oninput=e=>renderSearch(e.target.value);
$('searchInput').addEventListener('keydown',e=>{if(e.key==='Enter'&&activeSearchHits.length){e.preventDefault();activateSearchIndex(0);}if(e.key==='Escape')document.querySelector('.search-results')?.remove();});
document.addEventListener('click',e=>{const hit=e.target.closest('[data-search-index]');if(hit){e.preventDefault();activateSearchIndex(Number(hit.dataset.searchIndex));return;}if(!e.target.closest('.search')&&!e.target.closest('.search-results'))document.querySelector('.search-results')?.remove();});
checkSession();

'use strict';
const $ = id => document.getElementById(id);
const $$ = s => [...document.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const SENSORS = ['temperature', 'vibration', 'voltage'];
const UNIT = {temperature: '°C', vibration: 'mm', voltage: 'V'};
const COLOR = {temperature: '#fb923c', vibration: '#22d3ee', voltage: '#3b82f6'};
const num = (v, d = 2) => v === null || v === undefined || v === '' ? 'n/a' : Number(v).toFixed(d);
const title = s => s[0].toUpperCase() + s.slice(1);
const badge = v => v ? `<span class="badge ${esc(v)}">${esc(v)}</span>` : '<span class="note">Not assessed</span>';

function say(text, kind = '') { const m = $('msg'); m.textContent = text; m.className = kind; if (kind === 'error') m.scrollIntoView({block: 'nearest'}); }

async function api(url, {json, form} = {}) {
  const options = json ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(json)} : form ? {method: 'POST', body: form} : {};
  let response;
  try { response = await fetch(url, options); } catch { say('Cannot reach the local server. Is run.bat still running?', 'error'); throw new Error('offline'); }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) { say(data.error || `Request failed (${response.status}).`, 'error'); throw new Error(data.error || response.status); }
  return data;
}

/* Paged table. Cells are escaped unless the column returns {html}. */
function table(id, columns, rows, {empty = 'No records yet.', size = 10} = {}) {
  const host = $(id);
  if (!rows.length) { host.innerHTML = `<p class="empty">${esc(empty)}</p>`; return; }
  let page = 0;
  const cell = v => v && typeof v === 'object' && 'html' in v ? v.html : esc(v ?? 'n/a');
  const draw = () => {
    const pages = Math.ceil(rows.length / size);
    host.innerHTML = `<div class="scroll" tabindex="0"><table><thead><tr>${columns.map(c => `<th>${esc(c[0])}`).join('')}</tr></thead><tbody>` +
      rows.slice(page * size, (page + 1) * size).map(r => `<tr>${columns.map(c => `<td class="${c[2] || ''}">${cell(c[1](r))}`).join('')}</tr>`).join('') + '</tbody></table></div>' +
      (pages > 1 ? `<div class="pager">${rows.length} rows · page ${page + 1} of ${pages}<button type="button" data-step="-1" ${page ? '' : 'disabled'}>Previous</button><button type="button" data-step="1" ${page < pages - 1 ? '' : 'disabled'}>Next</button></div>` : '');
    host.querySelectorAll('[data-step]').forEach(b => b.onclick = () => { page += Number(b.dataset.step); draw(); });
  };
  draw();
}

function kpis(id, items) { $(id).innerHTML = items.map(([label, value, kind]) => `<div class="kpi ${kind || ''}"><span>${esc(label)}</span><b>${esc(value)}</b></div>`).join(''); }

Chart.defaults.color = '#8da1bf';
Chart.defaults.borderColor = '#1e2e4a';
Chart.defaults.font.family = 'Inter, "Segoe UI", system-ui, sans-serif';
const charts = {};
function draw(id, config) { charts[id]?.destroy(); config.options = {maintainAspectRatio: false, animation: false, ...config.options}; return charts[id] = new Chart($(id), config); }
function line(id, labels, datasets, yTitle, xTitle = 'Time') {
  return draw(id, {type: 'line', data: {labels, datasets: datasets.map(d => ({borderWidth: 1.5, pointRadius: labels.length < 3 ? 3 : 0, backgroundColor: d.borderColor, ...d}))},
    options: {interaction: {mode: 'index', intersect: false}, plugins: {legend: {labels: {boxWidth: 10}}},
      scales: {x: {title: {display: true, text: xTitle}, ticks: {maxTicksLimit: 5, maxRotation: 0}}, y: {title: {display: true, text: yTitle}}}}});
}
function bars(id, labels, datasets, yTitle, horizontal = false) {
  const value = {title: {display: true, text: yTitle}, beginAtZero: true};
  return draw(id, {type: 'bar', data: {labels, datasets}, options: {indexAxis: horizontal ? 'y' : 'x', plugins: {legend: {display: datasets.length > 1}},
    scales: horizontal ? {x: value} : {y: value, x: {ticks: {maxRotation: 45}}}}});
}

/* The analysis being viewed: the one chosen in history, otherwise the latest. */
async function currentAnalysis() {
  const id = sessionStorage.getItem('analysis');
  if (id) { const r = await fetch(`/api/analyses/${id}`); if (r.ok) return r.json(); sessionStorage.removeItem('analysis'); }
  return api('/api/analyses/latest');
}

/* Sub-tabs, addressed by the URL hash. */
const tabButtons = $$('[data-tab]');
function showTab() {
  if (!tabButtons.length) return;
  const wanted = location.hash.slice(1);
  const active = tabButtons.find(b => b.dataset.tab === wanted) || tabButtons[0];
  tabButtons.forEach(b => b.setAttribute('aria-selected', b === active));
  $$('[data-panel]').forEach(p => p.hidden = p.dataset.panel !== active.dataset.tab);
  $('crumb-tab').innerHTML = ` <i>›</i> ${esc(active.textContent)}`;
  dispatchEvent(new CustomEvent('tab', {detail: active.dataset.tab}));
}
tabButtons.forEach(b => b.onclick = () => { say(''); location.hash = b.dataset.tab; });
addEventListener('hashchange', showTab);
addEventListener('DOMContentLoaded', showTab);

$('menu').onclick = () => document.body.classList.toggle(matchMedia('(max-width: 899px)').matches ? 'open' : 'collapsed');
$('scrim').onclick = () => document.body.classList.remove('open');
addEventListener('keydown', e => { if (e.key === 'Escape') document.body.classList.remove('open'); });

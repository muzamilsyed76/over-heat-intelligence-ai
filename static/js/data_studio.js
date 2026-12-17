'use strict';
const FIELDS = ['timestamp', 'machine', 'temperature', 'vibration', 'voltage', 'failure'];
let file = null, useDemo = false, analysis = null;

function formData() {
  const d = new FormData();
  if (useDemo) d.append('demo', '1');
  else { d.append('file', file); FIELDS.forEach(k => d.append(k, $('m_' + k).value)); }
  return d;
}
async function choose(f) {
  if (!f) return;
  file = f; useDemo = false; $('run').hidden = true; say('Reading file…');
  const d = new FormData(); d.append('file', f);
  const j = await api('/api/preview', {form: d});
  $('size').textContent = `${f.name} · ${(f.size / 1024).toFixed(1)} KB · ${j.rows.toLocaleString()} rows`;
  $('map').innerHTML = FIELDS.map(k => `<label>${title(k)}${['machine', 'failure'].includes(k) ? ' (optional)' : ''}<select id="m_${k}"><option value="">Not mapped</option>${j.columns.map(c => `<option ${c === j.mapping[k] ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select></label>`).join('');
  table('preview', j.columns.map((c, i) => [c, r => r[i]]), j.head);
  $('run').hidden = false; say('Check the column mapping, then analyse.', 'ok');
}
async function analyse() {
  say('Analysing…'); $('run').disabled = $('demo').disabled = true;
  try {
    const j = await api('/api/analyze', {form: formData()});
    sessionStorage.removeItem('analysis');
    analysis = await api('/api/analyses/latest');
    render(); history(); say(`Analysis #${analysis.id} saved: ${j.quality.used} of ${j.quality.rows} rows used.`, 'ok'); location.hash = 'quality';
  } finally { $('run').disabled = $('demo').disabled = false; }
}
function render() {
  const a = analysis;
  if (!a) { ['issues', 'summary', 'corr', 'outliers'].forEach(id => $(id).innerHTML = '<p class="empty">Analyse a dataset first.</p>'); return; }
  const q = a.quality;
  kpis('q-kpis', [['Rows in file', q.rows.toLocaleString()], ['Rows used', q.used.toLocaleString(), 'Normal'], ['Quality score', q.score + '%'], ['Invalid or missing rows', q.invalid_or_missing, q.invalid_or_missing ? 'Warning' : ''], ['Repeated machine + time', q.duplicates, q.duplicates ? 'Warning' : '']]);
  const issues = [];
  Object.entries(q.missing || {}).forEach(([k, n]) => n && issues.push([`Missing ${k}`, n, 'Empty cells. Rows missing a time or sensor value are excluded.']));
  if (q.invalid_timestamps) issues.push(['Invalid timestamps', q.invalid_timestamps, 'The text could not be read as a date and time; the row is excluded.']);
  Object.entries(q.invalid_sensor_values || {}).forEach(([k, n]) => n && issues.push([`Invalid ${k}`, n, 'Not a number, or outside the accepted range; the row is excluded.']));
  if (q.duplicate_rows) issues.push(['Identical duplicate rows', q.duplicate_rows, 'Only one copy is kept.']);
  if (q.duplicates) issues.push(['Same machine and time', q.duplicates, 'Only the first reading is kept.']);
  table('issues', [['Problem', r => r[0]], ['Count', r => r[1]], ['What happens', r => r[2], 'wrap']], issues, {empty: 'No problems found in this dataset.'});
  table('summary', [['Sensor', k => title(k)], ['Mean', k => num(a.stats[k].mean)], ['Median', k => num(a.stats[k]['50%'])], ['Std dev', k => num(a.stats[k].std)], ['Minimum', k => num(a.stats[k].min)], ['Maximum', k => num(a.stats[k].max)], ['Unit', k => UNIT[k]]], SENSORS);
  if (a.distribution) {
    for (const k of SENSORS) { const h = a.distribution[k]; bars('h-' + k, h.counts.map((_, i) => num(h.edges[i], 1)), [{label: 'Readings', data: h.counts, backgroundColor: COLOR[k]}], 'Readings'); }
    table('outliers', [['Sensor', title], ['Outliers', k => a.distribution[k].outliers], ['Expected from', k => a.distribution[k].low], ['to', k => a.distribution[k].high], ['Unit', k => UNIT[k]]], SENSORS);
  }
  table('corr', [['', k => title(k)], ...SENSORS.map(s => [title(s), k => { const v = a.correlation[k][s]; return v === null ? 'n/a' : {html: `<div style="background:rgba(${v < 0 ? '251,146,60' : '34,211,238'},${Math.abs(v) * .55});padding:6px;text-align:center">${v}</div>`}; }])], SENSORS);
  const names = Object.keys(a.trends);
  $('machine').innerHTML = names.map(n => `<option>${esc(n)}</option>`).join('');
  series();
}
function series() {
  const t = analysis?.trends[$('machine').value];
  if (!t) return;
  for (const k of SENSORS) line('s-' + k, t.time, [{label: `${title(k)} (${UNIT[k]})`, data: t[k], borderColor: COLOR[k], pointRadius: t.anomaly.map(x => x ? 3 : 0), pointBackgroundColor: '#f87171'}], UNIT[k]);
}
async function history() {
  const rows = await api('/api/analyses');
  table('history', [['#', r => r.id], ['Time (UTC)', r => r.created], ['Source', r => r.source || 'earlier version'], ['Rows used', r => r.rows], ['', r => ({html: r.stored ? `<button data-open="${r.id}">Open</button>` : 'Summary only'})]], rows, {empty: 'No analyses yet.'});
}
$('history').onclick = async e => {
  const id = e.target.dataset.open; if (!id) return;
  sessionStorage.setItem('analysis', id); analysis = await currentAnalysis(); useDemo = false; file = null; render(); say(`Showing analysis #${id}.`, 'ok'); location.hash = 'quality';
};
$('file').onchange = e => choose(e.target.files[0]);
$('drop').ondragover = e => { e.preventDefault(); $('drop').classList.add('over'); };
$('drop').ondragleave = () => $('drop').classList.remove('over');
$('drop').ondrop = e => { e.preventDefault(); $('drop').classList.remove('over'); choose(e.dataTransfer.files[0]); };
$('demo').onclick = () => { useDemo = true; analyse(); };
$('run').onclick = () => { useDemo = false; analyse(); };
$('machine').onchange = series;
$('clean').onclick = async () => {
  if (!file && !useDemo) { say('Choose the file again on the Upload tab: files are not kept after the page is closed.', 'error'); return; }
  const r = await fetch('/api/clean', {method: 'POST', body: formData()});
  if (!r.ok) return say((await r.json()).error, 'error');
  const a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = 'cleaned.csv'; a.click(); say('Cleaned dataset downloaded.', 'ok');
};
$('clean-note').textContent = 'Cleaning removes only the rows counted above. Your original file is not changed.';
(async () => { analysis = await currentAnalysis(); render(); history(); })();

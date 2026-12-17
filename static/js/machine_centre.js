'use strict';
let fleet = [], offset = 0, selected = '';
const PAGE = 50;
const link = m => ({html: `<button data-open="${esc(m.machine)}">${esc(m.machine)}</button>`});
function drawFleet() {
  const q = $('search').value.toLowerCase();
  const rows = fleet.filter(m => [m.machine, m.name, m.type, m.location].join(' ').toLowerCase().includes(q));
  table('fleet', [['Machine', link], ['Name', m => m.name || '-'], ['Type', m => m.type || '-'], ['Location', m => m.location || '-'], ['Operating', m => m.status || '-'], ['Health', m => ({html: badge(m.health)})], ['°C', m => num(m.temperature)], ['mm', m => num(m.vibration, 3)], ['V', m => num(m.voltage)], ['Open alerts', m => m.open_alerts], ['Anomalies', m => m.anomalies], ['Last reading', m => m.last_seen?.slice(0, 19) || '-']], rows, {empty: 'No machines yet. Analyse data or add a profile.'});
}
async function load() {
  fleet = await api('/api/fleet');
  drawFleet();
  if (!fleet.some(m => m.machine === selected)) selected = fleet[0]?.machine || '';
  $('machine').innerHTML = fleet.map(m => `<option>${esc(m.machine)}</option>`).join('');
  $('machine').value = selected;
  const checked = new Set($$('#picks input:checked').map(i => i.value));
  $('picks').innerHTML = fleet.map((m, i) => `<label><input type="checkbox" value="${esc(m.machine)}" ${checked.has(m.machine) || (!checked.size && i < 3) ? 'checked' : ''}>${esc(m.machine)}</label>`).join('') || '<p class="empty">No machines yet.</p>';
}
async function readings() {
  const r = await fetch(`/api/machines/${encodeURIComponent(selected)}?limit=${PAGE}&offset=${offset}`);
  const rows = await r.json(), total = Number(r.headers.get('X-Total-Count'));
  table('d-readings', [['Time', x => x.ts.slice(0, 19)], ['°C', x => x.temperature], ['mm', x => x.vibration], ['V', x => x.voltage], ['Source', x => x.source], ['Notes', x => x.notes]], rows, {size: PAGE, empty: 'No stored readings.'});
  $('pos').textContent = total ? `${offset + 1}–${offset + rows.length} of ${total.toLocaleString()}` : '';
  $('prev').disabled = !offset; $('next').disabled = offset + PAGE >= total;
}
async function detail() {
  const m = fleet.find(x => x.machine === selected);
  if (!m) return;
  const form = $('profile');
  for (const k of ['machine', 'name', 'type', 'location']) form[k].value = m[k] || '';
  form.status.value = m.status || 'Running';
  kpis('d-kpis', [['Health', m.health || 'Not assessed', m.health], ['Operating status', m.status || 'Not set'], ['Temperature °C', num(m.temperature)], ['Vibration mm', num(m.vibration, 3)], ['Voltage V', num(m.voltage)], ['Stored readings', m.readings.toLocaleString()], ['Open alerts', m.open_alerts, m.open_alerts ? 'Warning' : '']]);
  const s = await api('/api/series?machine=' + encodeURIComponent(selected));
  for (const k of SENSORS) line('d-' + k, s.points.map(p => p.t), [{label: `${title(k)} (${UNIT[k]})`, data: s.points.map(p => p[k]), borderColor: COLOR[k]}], UNIT[k], `Time (per ${s.bucket})`);
  const r = await api('/api/records?limit=5000');
  table('d-alerts', [['Time', a => a.reading_time.slice(0, 19)], ['Level', a => ({html: badge(a.level)})], ['Reason', a => a.reason, 'wrap'], ['Status', a => a.status]], r.alerts.filter(a => a.machine === selected), {size: 6, empty: 'No alerts.'});
  table('d-maintenance', [['Due', a => a.due], ['Task', a => a.note, 'wrap'], ['Priority', a => a.priority], ['Status', a => a.status]], r.maintenance.filter(a => a.machine === selected), {size: 6, empty: 'No maintenance history.'});
  await readings();
}
async function compare() {
  const names = $$('#picks input:checked').map(i => i.value).slice(0, 6), sensor = $('c-sensor').value;
  table('c-table', [['Machine', m => m.machine], ['Health', m => ({html: badge(m.health)})], ['Temperature °C', m => num(m.temperature)], ['Vibration mm', m => num(m.vibration, 3)], ['Voltage V', m => num(m.voltage)], ['Anomalies', m => m.anomalies], ['Open alerts', m => m.open_alerts]], fleet.filter(m => names.includes(m.machine)), {empty: 'Select at least one machine.'});
  const all = await Promise.all(names.map(n => api('/api/series?machine=' + encodeURIComponent(n))));
  const labels = [...new Set(all.flatMap(s => s.points.map(p => p.t)))].sort();
  const palette = ['#22d3ee', '#fb923c', '#3b82f6', '#2dd4bf', '#a78bfa', '#f472b6'];
  line('c-trend', labels, all.map((s, i) => { const map = new Map(s.points.map(p => [p.t, p[sensor]])); return {label: names[i], data: labels.map(t => map.get(t) ?? null), borderColor: palette[i], spanGaps: true}; }), UNIT[sensor]);
}
$('search').oninput = drawFleet;
$('fleet').onclick = e => { const m = e.target.dataset.open; if (!m) return; selected = m; $('machine').value = m; offset = 0; location.hash = 'detail'; };
$('machine').onchange = () => { selected = $('machine').value; offset = 0; detail(); };
$('prev').onclick = () => { offset = Math.max(0, offset - PAGE); readings(); };
$('next').onclick = () => { offset += PAGE; readings(); };
$('picks').onchange = compare; $('c-sensor').onchange = compare;
$('profile').onsubmit = async e => {
  e.preventDefault();
  const values = Object.fromEntries(new FormData(e.target));
  await api('/api/profiles', {json: values});
  selected = values.machine.trim(); await load(); await detail(); say('Profile saved.', 'ok');
};
const ready = load();
addEventListener('tab', async e => { await ready; if (e.detail === 'detail') detail(); if (e.detail === 'compare') compare(); });

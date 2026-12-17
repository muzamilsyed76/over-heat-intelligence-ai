'use strict';
const form = $('filters');
async function load() {
  const d = await api('/api/overview?' + new URLSearchParams(new FormData(form)));
  const select = form.machine, chosen = select.value;
  select.innerHTML = '<option value="">All machines</option>' + d.machines.map(m => `<option>${esc(m)}</option>`).join('');
  select.value = chosen;
  $('updated').textContent = 'Last updated ' + d.updated;
  kpis('kpis', [['Monitored machines', d.total], ['Healthy', d.healthy, 'Normal'], ['Warning', d.warning, 'Warning'], ['Critical', d.critical, 'Critical'],
    ['Overall health', d.health_percent === null ? 'n/a' : d.health_percent + '%', 'Normal'], ['Active alerts', d.active_alerts, 'Warning'], ['Pending maintenance', d.pending], ['Overdue', d.overdue, d.overdue ? 'Critical' : '']]);
  $('sources').textContent = d.total ? 'Readings shown: ' + (d.sources.map(s => `${s.n.toLocaleString()} ${s.source === 'demo' ? 'synthetic demo' : s.source === 'simulation' ? 'simulated' : s.source}`).join(', ') || 'none for these filters') + '.' : 'No data yet. Analyse a dataset in Data Studio or start a simulation.';
  for (const k of SENSORS) line('t-' + k, d.series.points.map(p => p.t), [{label: `Average ${k} (${UNIT[k]})`, data: d.series.points.map(p => p[k]), borderColor: COLOR[k]}], UNIT[k], `Time (per ${d.series.bucket})`);
  draw('health', {type: 'doughnut', data: {labels: ['Normal', 'Warning', 'Critical', 'Not assessed'], datasets: [{data: [d.healthy, d.warning, d.critical, d.unassessed], backgroundColor: ['#2dd4bf', '#fb923c', '#f87171', '#475569'], borderWidth: 0}]}, options: {cutout: '68%', plugins: {legend: {position: 'right'}}}});
  table('stats', [['Sensor', r => r], ['Average', k => num(d.stats[k + '_avg'])], ['Minimum', k => num(d.stats[k + '_min'])], ['Maximum', k => num(d.stats[k + '_max'])], ['Unit', k => UNIT[k]]], d.stats.readings ? SENSORS : [], {empty: 'No readings for these filters.'});
  table('events', [['Time', r => r.created.slice(0, 19)], ['Machine', r => r.machine], ['Status', r => ({html: badge(r.status)})], ['°C', r => r.temperature]], d.events, {empty: 'No simulation events.'});
  table('predictions', [['Time', r => r.created], ['Machine', r => r.machine], ['Risk score', r => num(r.score, 3)], ['Flag', r => r.flag ? 'Yes' : 'No']], d.predictions, {empty: 'No predictions. They need failure labels.'});
  table('analyses', [['#', r => r.id], ['Time (UTC)', r => r.created], ['Source', r => r.source || 'earlier version'], ['Rows', r => r.rows]], d.analyses, {empty: 'No analyses yet.'});
  table('maintenance', [['Due', r => r.due], ['Machine', r => r.machine], ['Task', r => r.note], ['Status', r => r.status]], d.maintenance, {empty: 'No maintenance records.'});
}
form.onsubmit = e => { e.preventDefault(); say(''); load(); };
form.onchange = load;
$('clear').onclick = () => { form.reset(); load(); };
load();

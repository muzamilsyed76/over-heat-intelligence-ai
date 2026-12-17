'use strict';
let analysis = null;
const pct = v => v === null || v === undefined ? 'n/a' : Number(v).toFixed(3);
const confusion = (id, models) => table(id, [['Model', r => r[0]], ['Actual', r => r[1]], ['Predicted no failure', r => r[2]], ['Predicted failure', r => r[3]]],
  models.flatMap(([name, m]) => [[name, 'No failure', m[0][0], m[0][1]], [name, 'Failure', m[1][0], m[1][1]]]), {empty: 'No evaluation yet.'});
const importance = (id, values) => { const e = Object.entries(values).sort((a, b) => b[1] - a[1]); bars(id, e.map(x => x[0]), [{label: 'Importance', data: e.map(x => x[1]), backgroundColor: '#a78bfa'}], 'Relative importance', true); };

/* A. Original internship model */
function original(source, r) {
  $('o-source').textContent = `Latest run on the ${source}. ${r.note}`;
  kpis('o-kpis', [['Threshold', pct(r.threshold)], ['Precision', pct(r.tuned.precision)], ['Recall', pct(r.tuned.recall)], ['F1', pct(r.tuned.f1)], ['PR-AUC', pct(r.pr_auc)]]);
  table('o-compare', [['Strategy', x => x[0]], ['Precision', x => pct(x[1].precision)], ['Recall', x => pct(x[1].recall)], ['F1', x => pct(x[1].f1)], ['Accuracy', x => pct(x[1].accuracy)]], [['Tuned threshold', r.tuned], ['Default 0.5', r.default], ['Always "no failure"', r.baseline]]);
  confusion('o-confusion', [['Original', r.tuned.confusion]]);
  table('o-split', [['Part', x => title(x[0])], ['Rows', x => x[1].rows], ['Failures', x => x[1].failures]], Object.entries(r.split));
  importance('o-importance', r.importance);
}
async function loadOriginal() {
  const j = await api('/api/models/original'), n = j.notebook;
  table('o-record', [['Train rows', () => n.rows.train], ['Validation rows', () => n.rows.validation], ['Test rows', () => n.rows.test], ['Threshold', () => n.threshold], ['Precision', () => n.precision], ['Recall', () => n.recall], ['F1', () => n.f1], ['PR-AUC', () => n.pr_auc]], [n]);
  $('o-internship').disabled = !j.dataset_available;
  if (j.latest) original(j.latest.source, j.latest.result);
  else { $('o-source').textContent = 'Not run yet on this computer.'; ['o-compare', 'o-confusion', 'o-split'].forEach(i => $(i).innerHTML = '<p class="empty">Run the model to see results.</p>'); }
}
async function runOriginal(form) {
  say('Training 300 trees…'); $('o-internship').disabled = true;
  try { const j = await api('/api/models/original', {form}); original(j.source, j.result); say('Original model evaluated.', 'ok'); } finally { $('o-internship').disabled = false; }
}
$('o-internship').onclick = () => { const d = new FormData(); d.append('internship', '1'); runOriginal(d); };
$('o-file').onchange = e => { if (!e.target.files[0]) return; const d = new FormData(); d.append('file', e.target.files[0]); runOriginal(d); e.target.value = ''; };

/* B. Enhanced model */
function enhanced() {
  const p = analysis?.prediction;
  if (!p || p.status !== 'ok') {
    $('e-status').textContent = p ? p.status : 'No analysis yet. Run one in Data Studio.';
    ['e-models', 'e-confusion', 'e-risk'].forEach(i => $(i).innerHTML = '<p class="empty">No supervised evaluation available.</p>');
    return;
  }
  $('e-status').textContent = `Analysis #${analysis.id}. Selected on validation data: ${p.best}.`;
  const models = Object.entries(p.models);
  table('e-models', [['Model', x => x[0]], ['Precision', x => pct(x[1].precision)], ['Recall', x => pct(x[1].recall)], ['F1', x => pct(x[1].f1)], ['PR-AUC', x => pct(x[1].pr_auc)], ['Validation PR-AUC', x => pct(x[1].val_pr_auc)], ['Threshold', x => pct(x[1].threshold)]], models);
  bars('e-chart', ['Precision', 'Recall', 'F1', 'PR-AUC'], models.map(([n, m], i) => ({label: n, data: [m.precision, m.recall, m.f1, m.pr_auc], backgroundColor: ['#3b82f6', '#2dd4bf'][i]})), 'Score');
  importance('e-importance', p.importance);
  confusion('e-confusion', models.map(([n, m]) => [n, m.confusion]));
  table('e-risk', [['Machine', r => r.machine], ['Score', r => pct(r.score)], ['Flagged', r => r.flag ? 'Yes' : 'No']], p.risk);
}

/* C. Anomaly detection */
function anomalyView() {
  const t = analysis?.trends[$('a-machine').value];
  if (!t || !t.score) return;
  line('a-timeline', t.time, [{label: 'Anomaly score', data: t.score, borderColor: '#a78bfa', pointRadius: t.anomaly.map(x => x ? 3 : 0), pointBackgroundColor: '#f87171'}], 'Score');
}
async function anomalies() {
  if (analysis?.anomaly_list) {
    const affected = analysis.machines.filter(m => m.anomalies).length;
    kpis('a-kpis', [['Readings analysed', analysis.quality.used.toLocaleString()], ['Flagged', analysis.anomaly_total, 'Warning'], ['Flagged share', num(100 * analysis.anomaly_total / analysis.quality.used, 1) + '%'], ['Machines affected', affected]]);
    anomalyView();
    bars('a-dist', analysis.machines.map(m => m.machine), [{label: 'Anomalies', data: analysis.machines.map(m => m.anomalies), backgroundColor: '#f87171'}], 'Flagged readings');
    const why = x => SENSORS.filter(k => Math.abs(x.deviation[k]) >= 2).map(k => `${k} ${x.deviation[k] > 0 ? '+' : ''}${x.deviation[k]}σ`).join(', ') || 'unusual combination of values';
    table('a-list', [['Machine', x => x.machine], ['Time', x => x.time], ['Score', x => x.score], ['Explanation', why, 'wrap']], analysis.anomaly_list, {size: 8});
  } else { $('a-list').innerHTML = '<p class="empty">Run an analysis in Data Studio.</p>'; }
  const rows = await api('/api/anomalies?limit=500');
  table('a-history', [['Analysis', r => r.analysis_id], ['Machine', r => r.machine], ['Time', r => r.ts], ['Score', r => num(r.score, 4)], ['°C', r => r.temperature], ['mm', r => r.vibration], ['V', r => r.voltage]], rows, {empty: 'No saved anomalies.'});
}

/* Tools */
const note = j => j.findings.map(t => `<p>${esc(t)}</p>`).join('') + `<p class="note">${esc(j.note)}</p>`;
$('manual').onsubmit = async e => { e.preventDefault(); const j = await api('/api/manual', {json: Object.fromEntries(new FormData(e.target))}); $('m-out').innerHTML = note(j); say('Reading saved.', 'ok'); };
$('whatif').onsubmit = async e => { e.preventDefault(); const j = await api('/api/manual', {json: Object.fromEntries(new FormData(e.target))}); $('w-out').innerHTML = '<p><b>Hypothetical result</b></p>' + note(j); };
$('w-machine').onchange = () => { const m = analysis?.machines.find(x => x.machine === $('w-machine').value); if (m) SENSORS.forEach(k => $('whatif')[k].value = m[k]); };
$('ask').onsubmit = e => {
  e.preventDefault();
  const q = $('question').value.toLowerCase(), a = analysis;
  let answer = 'Run an analysis in Data Studio first.';
  if (a) {
    const list = s => a.machines.filter(m => m.status === s).map(m => m.machine).join(', ') || 'none';
    answer = q.includes('critical') ? 'Critical machines: ' + list('Critical') : q.includes('warn') ? 'Warning machines: ' + list('Warning')
      : /average|mean/.test(q) ? SENSORS.map(k => `${k} ${a.stats[k].mean} ${UNIT[k]}`).join(', ') : q.includes('anomal') ? `${a.anomaly_total} flagged. ` + a.machines.map(m => `${m.machine}: ${m.anomalies}`).join(', ')
      : q.includes('correl') ? `Temperature and vibration correlation: ${a.correlation.temperature.vibration}` : q.includes('quality') ? `${a.quality.used} of ${a.quality.rows} rows used (${a.quality.score}%).`
      : q.includes('model') ? (a.prediction.best ? `Enhanced model selected: ${a.prediction.best}` : a.prediction.status) : 'I can answer about critical, warning, average, anomalies, correlation, quality or model.';
    answer += ` (analysis #${a.id})`;
  }
  $('answers').insertAdjacentHTML('afterbegin', `<p><b>${esc($('question').value)}</b><br>${esc(answer)}</p>`);
  $('question').value = '';
};
async function history() {
  table('p-history', [['Time (UTC)', r => r.created], ['Machine', r => r.machine], ['Model', r => 'Enhanced · ' + r.model], ['Score', r => pct(r.score)], ['Flagged', r => r.flag ? 'Yes' : 'No']], await api('/api/predictions?limit=500'), {size: 15, empty: 'No predictions saved yet.'});
}

const ready = (async () => {
  analysis = await currentAnalysis();
  const options = (analysis?.machines || []).map(m => `<option>${esc(m.machine)}</option>`).join('');
  $('a-machine').innerHTML = options; $('w-machine').innerHTML = options; $('w-machine').onchange();
  const now = new Date(); $('manual').timestamp.value = new Date(now - now.getTimezoneOffset() * 6e4).toISOString().slice(0, 16);
})();
$('a-machine').onchange = anomalyView;
addEventListener('tab', async e => {
  await ready;
  ({original: loadOriginal, enhanced, anomaly: anomalies, history}[e.detail])?.();
});

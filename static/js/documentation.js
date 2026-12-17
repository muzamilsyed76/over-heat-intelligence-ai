'use strict';
const mb = n => (n / 1048576).toFixed(2) + ' MB';
async function system() {
  const [h, s] = await Promise.all([fetch('/api/health').then(r => r.json()), api('/api/system')]);
  kpis('sys-kpis', [['Backend', h.status === 'ok' ? 'Healthy' : 'Error', h.status === 'ok' ? 'Normal' : 'Critical'], ['Database check', s.database_check, s.database_check === 'ok' ? 'Normal' : 'Critical'], ['Schema', `${s.schema_version} of ${s.latest_schema}`], ['Database size', mb(s.database_bytes)], ['Free disk', (s.disk_free_bytes / 1073741824).toFixed(1) + ' GB']]);
  table('sys-info', [['Item', r => r[0]], ['Value', r => r[1], 'wrap']], [['Application version', h.version], ['Machine learning', h.machine_learning], ['Available models', h.models],
    ['Original model last run', s.model_runs.find(m => m.model === 'original')?.created || 'not run'], ['Last analysis', s.last_analysis ? `${s.last_analysis.created} UTC, ${s.last_analysis.rows} rows` : 'none']], {size: 20});
  table('sys-records', [['Table', r => r[0]], ['Records', r => r[1]]], Object.entries(s.records), {size: 20});
}
$('sys-refresh').onclick = system;
addEventListener('tab', e => { if (e.detail === 'system') system(); });

'use strict';
let data = {alerts: [], maintenance: []}, month = new Date();
const iso = d => new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
const today = iso(new Date());
const late = r => r.status === 'Pending' && r.due < today;
function alerts() {
  const level = $('f-level').value, status = $('f-status').value, machine = $('f-machine').value.toLowerCase();
  const rows = data.alerts.filter(a => (!level || a.level === level) && (!status || a.status === status) && a.machine.toLowerCase().includes(machine));
  table('alerts', [['Time', a => a.reading_time.slice(0, 19)], ['Machine', a => a.machine], ['Level', a => ({html: badge(a.level)})], ['Reason and sensor', a => a.reason, 'wrap'], ['Status', a => a.status],
    ['Note', a => ({html: `<input id="note-${a.id}" value="${esc(a.note)}" aria-label="Note for alert ${a.id}" ${a.status === 'Resolved' ? 'disabled' : ''}>`})],
    ['Action', a => ({html: a.status === 'Resolved' ? '-' : `${a.status === 'Open' ? `<button data-id="${a.id}" data-status="Acknowledged">Acknowledge</button> ` : ''}<button data-id="${a.id}" data-status="Resolved">Resolve</button>`})]], rows, {empty: 'No alerts match.'});
}
function maintenance() {
  const filter = $('m-filter').value;
  const rows = data.maintenance.filter(r => !filter || (filter === 'overdue' ? late(r) : filter === 'upcoming' ? r.status === 'Pending' && r.due >= today : r.status === filter));
  kpis('m-kpis', [['Pending', data.maintenance.filter(r => r.status === 'Pending').length], ['Upcoming', data.maintenance.filter(r => r.status === 'Pending' && r.due >= today).length], ['Overdue', data.maintenance.filter(late).length, 'Critical'], ['Completed', data.maintenance.filter(r => r.status === 'Completed').length, 'Normal']]);
  table('records', [['Scheduled', r => r.due], ['Machine', r => r.machine], ['Description', r => r.note, 'wrap'], ['Priority', r => ({html: badge(r.priority)})], ['Status', r => late(r) ? {html: '<span class="Critical">Overdue</span>'} : r.status], ['Action', r => ({html: r.status === 'Pending' ? `<button data-done="${r.id}">Mark complete</button>` : esc(r.completed || '-')})]], rows, {empty: 'No maintenance records match.'});
}
function calendar() {
  const y = month.getFullYear(), m = month.getMonth();
  $('c-title').textContent = month.toLocaleDateString(undefined, {month: 'long', year: 'numeric'});
  const blank = (new Date(y, m, 1).getDay() + 6) % 7, days = new Date(y, m + 1, 0).getDate();
  let html = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map(d => `<div class="head">${d}</div>`).join('') + '<div></div>'.repeat(blank);
  for (let d = 1; d <= days; d++) {
    const key = iso(new Date(y, m, d));
    html += `<div class="${key === today ? 'today' : ''}">${d}${data.maintenance.filter(r => r.due === key).map(r => `<span class="event ${r.status === 'Completed' ? 'done' : late(r) ? 'late' : ''}" title="${esc(r.machine + ': ' + r.note + ' (' + r.status + ')')}">${esc(r.machine)}: ${esc(r.note)}</span>`).join('')}</div>`;
  }
  $('calendar').innerHTML = html + '<div></div>'.repeat((7 - (blank + days) % 7) % 7);
}
async function load() {
  data = await api('/api/records?limit=5000');
  alerts(); maintenance(); calendar();
  $('machines').innerHTML = (await api('/api/fleet')).map(m => `<option value="${esc(m.machine)}">`).join('');
}
$('alerts').onclick = async e => {
  const {id, status} = e.target.dataset; if (!id) return;
  await api('/api/alerts/' + id, {json: {status, note: $('note-' + id).value}}); await load(); say(`Alert ${status.toLowerCase()}.`, 'ok');
};
$('records').onclick = async e => { const id = e.target.dataset.done; if (!id) return; await api('/api/maintenance/' + id, {json: {}}); await load(); say('Maintenance completed.', 'ok'); };
$('new').onsubmit = async e => { e.preventDefault(); await api('/api/maintenance', {json: Object.fromEntries(new FormData(e.target))}); e.target.reset(); await load(); say('Maintenance record created.', 'ok'); };
['f-level', 'f-status', 'f-machine'].forEach(i => $(i).oninput = alerts);
$('m-filter').onchange = maintenance;
$('c-prev').onclick = () => { month = new Date(month.getFullYear(), month.getMonth() - 1, 1); calendar(); };
$('c-next').onclick = () => { month = new Date(month.getFullYear(), month.getMonth() + 1, 1); calendar(); };
load();

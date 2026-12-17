'use strict';
let timer = null, step = 0, count = 0, last = '', state = 'Stopped', busy = false, pending = Promise.resolve();
const points = {time: [], temperature: [], vibration: [], voltage: []};
function show() {
  kpis('status', [['Simulation', state], ['Machine', $('machine').value], ['Current status', last || '-', last], ['Temperature °C', points.temperature.at(-1) ?? '-'], ['Vibration mm', points.vibration.at(-1) ?? '-'], ['Voltage V', points.voltage.at(-1) ?? '-'], ['Readings this run', count]]);
  $('start').disabled = state !== 'Stopped'; $('pause').disabled = state !== 'Running'; $('resume').disabled = state !== 'Paused'; $('stop').disabled = state === 'Stopped'; $('machine').disabled = state !== 'Stopped';
}
function chart() { for (const k of SENSORS) line('l-' + k, points.time, [{label: `Simulated ${k} (${UNIT[k]})`, data: points[k], borderColor: COLOR[k]}], UNIT[k]); }
async function history() {
  const [events, machines] = await Promise.all([api('/api/events?limit=100'), api('/api/machines?limit=100')]);
  table('events', [['Time', r => r.created.slice(0, 19)], ['Machine', r => r.machine], ['°C', r => r.temperature], ['mm', r => r.vibration], ['V', r => r.voltage], ['Status', r => ({html: badge(r.status)})]], events, {size: 8, empty: 'No events. Press Start.'});
  table('runs', [['Saved (UTC)', r => r.created], ['Machine', r => r.machine], ['Readings', r => r.readings], ['Last status', r => ({html: badge(r.status)})]], machines.simulations, {size: 8, empty: 'A run is saved when you press Stop.'});
}
function tick() {
  if (busy || state !== 'Running') return;
  busy = true;
  pending = read().finally(() => busy = false);
}
async function read() {
  try {
    const r = await api('/api/simulate', {json: {step: step + 1, machine: $('machine').value}});
    step++; count++; last = r.status;
    points.time.push(new Date().toLocaleTimeString());
    SENSORS.forEach(k => points[k].push(r[k]));
    if (points.time.length > 60) Object.values(points).forEach(a => a.shift());
    chart(); show(); await history();
  } catch { halt('Paused'); }
}
function halt(next) { clearInterval(timer); timer = null; state = next; show(); }
function run() { state = 'Running'; clearInterval(timer); timer = setInterval(tick, Number($('speed').value)); show(); tick(); }
const summary = () => ({readings: count, status: last, machine: $('machine').value});
$('start').onclick = () => { say(''); step = 0; count = 0; run(); };
$('pause').onclick = () => halt('Paused');
$('resume').onclick = run;
async function save() {
  await pending; // include a reading that was still on its way
  if (!count) return false;
  const body = summary(); count = step = 0;
  await api('/api/simulation', {json: body});
  return true;
}
$('stop').onclick = async () => { halt('Stopped'); if (await save()) { await history(); show(); say('Simulation stopped and saved to history.', 'ok'); } };
$('reset').onclick = async () => { halt('Stopped'); await save(); step = count = 0; last = ''; Object.values(points).forEach(a => a.length = 0); chart(); show(); await history(); say('View reset. Saved events are kept.', 'ok'); };
$('speed').onchange = () => { if (state === 'Running') run(); };
addEventListener('pagehide', () => { if (count && state !== 'Stopped') fetch('/api/simulation', {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json'}, body: JSON.stringify(summary())}); });
chart(); show(); history();

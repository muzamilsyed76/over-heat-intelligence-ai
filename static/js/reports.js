'use strict';
async function preview(button) {
  const kind = button.dataset.kind;
  $$('#kinds button').forEach(b => b.classList.toggle('on', b === button));
  $('download').hidden = true; $('preview').innerHTML = '<p class="empty">Building preview…</p>'; say('');
  const stored = sessionStorage.getItem('analysis'), query = stored ? '?analysis=' + stored : '';
  let r;
  try { r = await api(`/api/report-preview/${kind}${query}`); } catch (e) { $('preview').innerHTML = `<p class="empty">${esc(e.message)}</p>`; return; }
  $('r-title').textContent = `Over Heat Intelligence AI · ${r.title}`;
  $('download').href = `/reports/${kind}.pdf${query}`; $('download').hidden = false;
  $('preview').innerHTML = `<p class="note">Generated ${esc(r.generated)}</p>` + r.sections.map((s, i) => `<h2>${esc(s.heading)}</h2><p>${esc(s.text)}</p>${s.chart ? `<p class="note">${esc(s.chart.title)}</p><div class="chart"><canvas id="rc${i}"></canvas></div>` : ''}<div id="rt${i}"></div>`).join('');
  r.sections.forEach((s, i) => {
    if (s.chart) (s.chart.type === 'bar' ? bars(`rc${i}`, s.chart.labels, [{label: s.chart.title, data: s.chart.values, backgroundColor: '#3b82f6'}], s.chart.title) : line(`rc${i}`, s.chart.labels, [{label: s.chart.title, data: s.chart.values, borderColor: '#22d3ee'}], s.chart.title));
    if (s.columns.length) table(`rt${i}`, s.columns.map((c, n) => [c, row => row[n], n === s.columns.length - 1 ? 'wrap' : '']), s.rows, {size: 8, empty: 'No records.'});
  });
}
$$('#kinds button').forEach(b => b.onclick = () => preview(b));

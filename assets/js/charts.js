// The HTML list remains readable when scripts are off or the data is incomplete.
document.querySelectorAll('.ds-volume dl').forEach(list => {
  const rows = Array.from(list.children);
  const values = rows.map(row => {
    const amount = row.querySelector('dd');
    const text = amount && amount.textContent.replace(/[$T,]/g, '').trim();
    return text ? Number(text) : NaN;
  });
  if (rows.length < 2 || values.some(n => !Number.isFinite(n) || n < 0)) return;

  const step = Math.max(20, Math.ceil(Math.max(...values) / 50) * 10);
  const points = rows.map((row, index) => {
    const x = 100 * index / (rows.length - 1);
    const y = 100 - 100 * values[index] / (5 * step);
    row.style.left = x + '%';
    row.style.top = y + '%';
    return x + '% ' + y + '%';
  });

  const ticks = document.createElement('div');
  ticks.className = 'volume-ticks';
  ticks.setAttribute('aria-hidden', 'true');
  for (let i = 5; i >= 0; i--) {
    const tick = document.createElement('span');
    tick.textContent = String(i * step);
    ticks.appendChild(tick);
  }
  list.before(ticks);
  list.style.setProperty('--curve', points.join(', '));
  list.parentElement.classList.add('plotted');
});

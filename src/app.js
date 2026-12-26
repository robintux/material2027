document.querySelectorAll('.player').forEach(p => {
  const slides = JSON.parse(p.dataset.slides), img = p.querySelector('img'),
        range = p.querySelector('input'), count = p.querySelector('.count');
  let i = 0;
  const go = n => {
    i = Math.max(0, Math.min(slides.length - 1, n));
    img.src = slides[i]; range.value = i + 1;
    count.textContent = `${i + 1} / ${slides.length}`;
    if (slides[i + 1]) new Image().src = slides[i + 1];
  };
  p.addEventListener('click', e => {
    const a = e.target.closest('button')?.dataset.a;
    if (a === 'prev') go(i - 1);
    if (a === 'next') go(i + 1);
    if (a === 'full') document.fullscreenElement ? document.exitFullscreen() : p.requestFullscreen?.();
    if (e.target === img) go(e.offsetX < img.clientWidth / 3 ? i - 1 : i + 1);
  });
  range.addEventListener('input', () => go(range.value - 1));
  document.addEventListener('keydown', e => {
    if (e.target.matches('input[type=search], select, textarea')) return;
    if (['ArrowRight', 'PageDown'].includes(e.key)) { e.preventDefault(); go(i + 1); }
    if (['ArrowLeft', 'PageUp'].includes(e.key)) { e.preventDefault(); go(i - 1); }
  });
  document.querySelectorAll('[data-go]').forEach(a =>
    a.addEventListener('click', () => { go(a.dataset.go - 1); p.scrollIntoView(); }));
  const start = parseInt(location.hash.slice(1), 10);
  if (start) go(start - 1);
});

document.querySelectorAll('[data-copy]').forEach(b => b.addEventListener('click', async () => {
  const label = b.textContent;
  try { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = 'Copiado'; }
  catch { prompt('Copia manualmente:', b.dataset.copy); }
  setTimeout(() => (b.textContent = label), 1500);
}));

const q = document.getElementById('q');
if (q) {
  const cat = document.getElementById('cat');
  const orden = document.getElementById('orden'), grid = document.querySelector('.grid');
  // La portada llega en orden descendente; a igual fecha se conserva el orden por título.
  const cards = [...grid.children];
  const sort = () => {
    const dir = orden.value === 'asc' ? 1 : -1;
    grid.append(...[...cards].sort((a, b) => dir * a.dataset.date.localeCompare(b.dataset.date)));
  };
  orden.value = new URLSearchParams(location.search).get('orden') === 'asc' ? 'asc' : 'desc';
  orden.addEventListener('change', () => {
    sort();
    const url = new URL(location.href);
    orden.value === 'asc' ? url.searchParams.set('orden', 'asc') : url.searchParams.delete('orden');
    history.replaceState(null, '', url);
  });
  sort();
  const norm = s => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  fetch('decks.json').then(r => r.json()).then(decks => {
    const index = Object.fromEntries(decks.map(d => [d.slug, {
      cat: d.category, text: norm([d.title, d.description, d.tags.join(' '), d.text].join(' '))
    }]));
    const filter = () => document.querySelectorAll('.card').forEach(c => {
      const d = index[c.dataset.slug];
      c.hidden = !(d.text.includes(norm(q.value)) && (!cat.value || d.cat === cat.value));
    });
    q.value = new URLSearchParams(location.search).get('q') || '';
    q.addEventListener('input', filter); cat.addEventListener('change', filter); filter();
  });
}

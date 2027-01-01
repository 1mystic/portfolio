// Quotes page: wall layout, filters, search, featured quote, full-screen view, copy with credit. The quotes are in the HTML.
(function () {
  const $ = id => document.getElementById(id);
  const PAGE = 'https://atharvk.pages.dev/fresh/quotes';
  const STEP = 30;
  const wall = $('wall');
  const cards = [...wall.querySelectorAll('.q')];
  const plain = s => s.toLowerCase().replace(/[‘’]/g, "'");
  const data = new Map(cards.map(f => {
    const by = f.querySelector('.q-by'), src = f.querySelector('.q-src'), text = f.querySelector('blockquote').textContent;
    const d = { text, by: by.textContent, src: src ? src.textContent : '', from: f.dataset.from, themes: f.dataset.themes.split('|'), id: f.id,
      size: ['short', 'mid', 'long'].find(c => f.classList.contains(c)) };
    d.hay = plain([text, d.by, d.src, d.from, ...d.themes].join(' '));
    return [f, d];
  }));
  const fromChips = [...document.querySelectorAll('[data-from][aria-pressed]')];
  const themeChips = [...document.querySelectorAll('[data-theme][aria-pressed]')];
  const state = { from: '', theme: '', q: '', shown: STEP };
  let hits = cards, cols = [];

  /* ---- wall ---- */
  const columnCount = () => Math.max(1, Math.min(4, Math.floor((wall.clientWidth + 20) / 330)));
  function place(list) {
    list.forEach(f => cols.reduce((a, b) => (b.offsetHeight < a.offsetHeight ? b : a)).append(f));
  }
  function layout() {
    cols = Array.from({ length: columnCount() }, () => Object.assign(document.createElement('div'), { className: 'q-col' }));
    wall.classList.add('laid');
    wall.replaceChildren(...cols);
    place(hits.slice(0, state.shown));
    footer();
  }
  function footer() {
    const left = hits.length - state.shown;
    $('q-more').hidden = left <= 0;
    $('q-more').textContent = `Show ${Math.min(STEP, left)} more`;
    $('result-count').textContent = `Showing ${Math.min(state.shown, hits.length)} of ${hits.length}`;
  }
  function render() {
    const words = state.q.split(/\s+/);
    const fits = (d, from, theme) => (!from || d.from === from) && (!theme || d.themes.includes(theme)) && words.every(w => d.hay.includes(w));
    hits = cards.filter(f => fits(data.get(f), state.from, state.theme));
    state.shown = STEP;
    layout();
    $('q-empty').hidden = hits.length > 0;
    $('q-reset').hidden = !(state.from || state.theme || state.q);
    // Each count says how many quotes that button would show next to the other choices.
    const all = [...data.values()];
    const mark = (c, on, n) => { c.setAttribute('aria-pressed', on); c.querySelector('b').textContent = n; c.disabled = !n && !on; };
    themeChips.forEach(c => mark(c, c.dataset.theme === state.theme, all.filter(d => fits(d, state.from, c.dataset.theme)).length));
    fromChips.forEach(c => mark(c, c.dataset.from === state.from, all.filter(d => fits(d, c.dataset.from, state.theme)).length));
    const p = new URLSearchParams();
    if (state.theme) p.set('theme', state.theme);
    if (state.from) p.set('from', state.from);
    history.replaceState(null, '', location.pathname + (String(p) ? '?' + p : '') + location.hash);
  }
  $('q-more').addEventListener('click', () => {
    const next = hits.slice(state.shown, state.shown + STEP);
    state.shown += STEP;
    place(next); footer();
    next[0].querySelector('button').focus({ preventScroll: true });
  });
  let timer;
  addEventListener('resize', () => { clearTimeout(timer); timer = setTimeout(() => { if (columnCount() !== cols.length) layout(); }, 120); });
  const clearHash = () => { if (location.hash) history.replaceState(null, '', location.pathname + location.search); };
  fromChips.forEach(c => c.addEventListener('click', () => { clearHash(); state.from = state.from === c.dataset.from ? '' : c.dataset.from; render(); }));
  themeChips.forEach(c => c.addEventListener('click', () => { clearHash(); state.theme = state.theme === c.dataset.theme ? '' : c.dataset.theme; render(); }));
  $('q-search').addEventListener('input', e => { state.q = plain(e.target.value.trim()); render(); });
  $('q-reset').addEventListener('click', () => { state.from = state.theme = state.q = $('q-search').value = ''; render(); $('q-search').focus(); });

  /* ---- copy ---- */
  async function copy(d, btn) {
    const credit = [d.by, d.src].filter(Boolean).join(', ') + (d.id ? `\n${PAGE}#${d.id}` : '');
    const icon = btn.querySelector('.material-symbols-outlined'), label = btn.querySelector('span:not(.material-symbols-outlined)');
    let ok = true;
    try { await navigator.clipboard.writeText(`“${d.text}”\n${credit}`); } catch (e) { ok = false; }
    icon.textContent = ok ? 'check' : 'error';
    if (label) label.textContent = ok ? 'Copied' : 'Copy blocked by the browser';
    setTimeout(() => { icon.textContent = 'content_copy'; if (label) label.textContent = 'Copy'; }, 1600);
  }
  function caption(el, d) {
    el.textContent = d.by;
    if (d.src) el.append(Object.assign(document.createElement('span'), { textContent: d.src }));
  }

  /* ---- featured ---- */
  const pool = cards.filter(f => data.get(f).from === 'me' && data.get(f).size !== 'long');
  let featured = cards.map(f => data.get(f)).find(d => d.text === $('featured').querySelector('blockquote').textContent);
  $('q-random').addEventListener('click', () => {
    const box = $('featured'), choices = pool.map(f => data.get(f)).filter(d => d !== featured);
    featured = choices[Math.random() * choices.length | 0];
    const lead = box.querySelector('.q-lead'); if (lead) lead.remove();
    box.querySelector('blockquote').textContent = featured.text;
    caption(box.querySelector('figcaption'), featured);
    box.className = featured.size; void box.offsetWidth; box.classList.add('in');
  });
  $('q-copy-featured').addEventListener('click', e => copy(featured, e.currentTarget));

  /* ---- full screen ---- */
  const view = $('view');
  let at = 0;
  function show(i) {
    at = (i + hits.length) % hits.length;
    const d = data.get(hits[at]), fig = view.querySelector('figure');
    fig.className = d.size; fig.scrollTop = 0;
    fig.querySelector('blockquote').textContent = d.text;
    caption(fig.querySelector('figcaption'), d);
  }
  const open = f => { show(hits.indexOf(f)); view.showModal(); document.documentElement.style.overflow = 'hidden'; };
  view.addEventListener('close', () => { document.documentElement.style.overflow = ''; });
  view.addEventListener('click', e => { if (e.target === view) view.close(); });
  $('view-close').addEventListener('click', () => view.close());
  $('view-prev').addEventListener('click', () => show(at - 1));
  $('view-next').addEventListener('click', () => show(at + 1));
  $('view-copy').addEventListener('click', e => copy(data.get(hits[at]), e.currentTarget));
  view.addEventListener('keydown', e => {
    if (e.key === 'ArrowLeft') show(at - 1);
    if (e.key === 'ArrowRight') show(at + 1);
  });

  wall.addEventListener('click', e => {
    const f = e.target.closest('.q');
    if (!f) return;
    const by = e.target.closest('a.q-by'), c = e.target.closest('.q-copy');
    if (by) { e.preventDefault(); history.replaceState(null, '', by.getAttribute('href')); linked(); return; }
    if (c) { copy(data.get(f), c); return; }
    if (!String(getSelection())) open(f);
  });

  /* ---- a shared link finds its quote even when it is further down the wall ---- */
  function linked() {
    const f = location.hash && cards.find(x => x.id === decodeURIComponent(location.hash.slice(1)));
    if (!f) return;
    cards.forEach(x => x.classList.toggle('linked', x === f));
    if (!f.isConnected) {
      if (!hits.includes(f)) { state.from = state.theme = state.q = $('q-search').value = ''; render(); }
      state.shown = Math.max(state.shown, Math.ceil((hits.indexOf(f) + 1) / STEP) * STEP);
      layout();
    }
    f.scrollIntoView({ block: 'center' });
  }
  addEventListener('hashchange', linked);
  // ?theme= and ?from= make a filtered wall shareable.
  const asked = new URLSearchParams(location.search);
  if (themeChips.some(c => c.dataset.theme === asked.get('theme'))) state.theme = asked.get('theme');
  if (fromChips.some(c => c.dataset.from === asked.get('from'))) state.from = asked.get('from');
  render();
  document.querySelectorAll('.q-filters [aria-pressed="true"]').forEach(c => { c.parentElement.scrollLeft = c.offsetLeft - c.parentElement.offsetLeft - 24; });
  linked();
  if (document.fonts) document.fonts.ready.then(() => { if (state.shown === STEP) layout(); linked(); });
})();

/* score.js — la « partition » : une carte par mesure, deux lignes (MD / MG), une case par pas.
   const score = PT.Score(conteneur, modèle, { onSelect(k) });
   score.setCurrent(k, défiler) ; score.setPlayhead(pos, fluide, ms) ; score.scrollToSection(mesure) */
(function () {
  const PT = (window.PT = window.PT || {});

  PT.Score = function (root, model, opts) {
    const spb = model.spb, spBeat = model.stepsPerBeat;
    const cellEl = {};
    let h = '';
    for (const sec of model.sections) {
      const t0 = model.barTime(sec.from);
      h += `<h2 id="sec${sec.from}"><span class="blk">${PT.esc(sec.name)}</span><small>mesures ${sec.from}–${sec.to}${t0 ? ' · vidéo ' + t0 : ''}</small></h2>`;
      for (let b = sec.from; b <= sec.to; b++) {
        const t = model.barTime(b);
        h += `<div class="bar" id="bar${b}"><div class="meta"><div class="n"><small>MESURE</small>${b}</div>`
          + `<div class="ch">${PT.esc(model.chord(b))}</div>${t ? `<div class="tm">vidéo ${t}</div>` : ''}</div><div class="grid">`;
        h += '<div></div>';
        for (let s = 0; s < spb; s++) h += `<div class="hd ${s % spBeat === 0 ? 'b' : ''}">${s % spBeat === 0 ? s / spBeat + 1 : ''}</div>`;
        for (const H of ['R', 'L']) {
          h += `<div class="hand ${H}" title="${H === 'R' ? 'Main droite' : 'Main gauche'}">${H === 'R' ? 'MD' : 'MG'}</div>`;
          for (let s = 0; s < spb; s++) {
            const k = (b - 1) * spb + s;
            const ns = (model.byK.get(k) || []).filter((n) => n.h === H).sort((a, c) => c.m - a.m);
            const md = ns.length ? Math.max(...ns.map((n) => n.d)) : 0;
            h += `<div class="c lane${H} ${s % spBeat === 0 ? 'b' : ''}" data-k="${k}">`
              + ns.map((n) => `<span class="chip ${H}">${PT.noteName(n.m)}<sub>${PT.octave(n.m)}</sub></span>`).join('')
              + (md > 1 ? `<span class="dur ${H}" style="width:calc(${Math.min(md, spb - s) * 100}% - 4px)"></span>` : '')
              + '</div>';
          }
        }
        h += '</div></div>';
      }
    }
    root.style.setProperty('--spb', spb);
    root.innerHTML = h;
    root.querySelectorAll('.c').forEach((e) => { (cellEl[e.dataset.k] = cellEl[e.dataset.k] || []).push(e); });
    root.addEventListener('click', (e) => { const c = e.target.closest('.c'); if (c) opts.onSelect(+c.dataset.k); });

    const ph = document.createElement('div'); ph.className = 'ph';
    const phLeft = (x) => `calc(var(--lab) + (100% - var(--lab)) * ${x / spb})`;
    const behavior = () => (PT.reducedMotion ? 'auto' : 'smooth');
    let lastCells = [], lastBar = null;

    return {
      barEl: (b) => root.querySelector('#bar' + b),
      setCurrent(k, scroll) {
        const bar = model.barOf(k);
        lastCells.forEach((e) => e.classList.remove('cur'));
        lastCells = cellEl[k] || [];
        lastCells.forEach((e) => e.classList.add('cur'));
        if (lastBar !== bar) {
          if (lastBar) this.barEl(lastBar).classList.remove('cur');
          const be = this.barEl(bar); be.classList.add('cur'); lastBar = bar;
          if (scroll) be.scrollIntoView({ block: 'nearest', behavior: behavior() });
        }
      },
      /** Curseur vertical : placé au pas `pos`, ou glissant jusqu'au pas suivant en `ms` millisecondes. */
      setPlayhead(pos, smooth, ms) {
        const bar = model.barOf(pos), sl = pos % spb, grid = this.barEl(bar).querySelector('.grid');
        if (ph.parentNode !== grid || !smooth) { ph.style.transition = 'none'; grid.appendChild(ph); ph.style.left = phLeft(sl); }
        if (smooth) {
          void ph.offsetWidth;
          ph.style.transition = `left ${ms}ms linear`; ph.style.left = phLeft(sl + 1);
          if (sl === 0) this.barEl(bar).scrollIntoView({ block: 'nearest', behavior: behavior() });
        }
      },
      scrollToSection(fromBar) { const el = root.querySelector('#sec' + fromBar); if (el) el.scrollIntoView({ block: 'start' }); },
    };
  };
})();

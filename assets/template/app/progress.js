/* progress.js — bande de progression du morceau, découpée par section.
   const prog = PT.Progress(élément, modèle, { onSeek(k) });  prog.update(pos, fluide) */
(function () {
  const PT = (window.PT = window.PT || {});

  PT.Progress = function (el, model, opts) {
    const spb = model.spb;
    el.innerHTML = model.sections
      .map((s, i) => `<div class="sg" data-i="${i}" style="flex-grow:${s.to - s.from + 1}"><i></i><span>${PT.esc(s.name)}</span></div>`)
      .join('');
    const segs = [...el.children];
    el.addEventListener('click', (e) => {
      const g = e.target.closest('.sg'); if (!g) return;
      const s = model.sections[+g.dataset.i], r = g.getBoundingClientRect();
      opts.onSeek((s.from - 1) * spb + Math.floor(((e.clientX - r.left) / r.width) * (s.to - s.from + 1) * spb));
    });
    return {
      update(pos, smooth) {
        model.sections.forEach((s, i) => {
          const a = (s.from - 1) * spb, b = s.to * spb;
          const f = Math.max(0, Math.min(1, (pos + (smooth ? 1 : 0) - a) / (b - a)));
          segs[i].firstChild.style.width = f * 100 + '%';
          segs[i].classList.toggle('cur', pos >= a && pos < b);
          segs[i].classList.toggle('done', pos >= b);
        });
      },
    };
  };
})();

/* keyboard.js — clavier SVG. Ne connaît que des numéros MIDI et des mains ('R' / 'L').
   const kb = PT.Keyboard(svgElement, { lo, hi });  kb.show(notesAttaquées, notesTenues); */
(function () {
  const PT = (window.PT = window.PT || {});
  const WW = 22, WH = 84, BW = 13, BH = 52, TOP = 44;

  PT.Keyboard = function (svg, range) {
    const LO = range.lo, HI = range.hi;
    const keyEl = {}, keyX = {};
    let x = 0, h = '';
    for (let m = LO; m <= HI; m++) {
      if (PT.isBlack(m)) continue;
      keyX[m] = x + WW / 2;
      h += `<rect class="wk" id="k${m}" x="${x}" y="${TOP}" width="${WW}" height="${WH}" rx="3"/>`;
      if (m % 12 === 0) {
        h += `<text class="oct" x="${x + WW / 2}" y="${TOP + WH - 6}">do${PT.octave(m)}</text>`;
        if (m === 60) h += `<circle class="mid" cx="${x + WW / 2}" cy="${TOP + WH - 23}" r="3.5"/>`;
      }
      x += WW;
    }
    const W = x;
    x = 0;
    for (let m = LO; m <= HI; m++) {
      if (!PT.isBlack(m)) { x += WW; continue; }
      keyX[m] = x;
      h += `<rect class="bk" id="k${m}" x="${x - BW / 2}" y="${TOP}" width="${BW}" height="${BH}" rx="2"/>`;
    }
    h += `<rect class="felt" x="0" y="${TOP - 3}" width="${W}" height="3"/><g class="labs"></g>`;
    svg.setAttribute('viewBox', `0 0 ${W} ${TOP + WH + 2}`);
    svg.innerHTML = h;
    for (let m = LO; m <= HI; m++) keyEl[m] = svg.querySelector('#k' + m);
    const labs = svg.querySelector('.labs');

    return {
      /** on / held : tableaux de { m: midi, h: 'R' | 'L' } */
      show(on, held) {
        for (let m = LO; m <= HI; m++) keyEl[m].setAttribute('class', PT.isBlack(m) ? 'bk' : 'wk');
        held.forEach((n) => keyEl[n.m] && keyEl[n.m].classList.add(n.h + 'h'));
        on.forEach((n) => { const e = keyEl[n.m]; if (e) { e.classList.remove('Rh', 'Lh'); e.classList.add(n.h); } });
        // Étiquettes au-dessus des touches, sur deux lignes pour éviter les chevauchements.
        let out = ''; const lastX = [-99, -99];
        [...on].sort((a, b) => a.m - b.m).forEach((n) => {
          const cx = keyX[n.m]; if (cx == null) return;
          const row = cx - lastX[0] >= 40 ? 0 : 1; lastX[row] = cx;
          const y = row === 0 ? 22 : 3, t = PT.noteName(n.m), w = t.length * 6.6 + 12;
          out += `<line class="tick ${n.h}" x1="${cx}" y1="${y + 17}" x2="${cx}" y2="${TOP - 3}"/>`
            + `<rect class="pill ${n.h}" x="${cx - w / 2}" y="${y}" width="${w}" height="17" rx="8.5"/>`
            + `<text class="lab ${n.h}" x="${cx}" y="${y + 12.5}">${t}</text>`;
        });
        labs.innerHTML = out;
      },
    };
  };
})();

/* main.js — assemble les modules : modèle, lecteur, clavier, partition, progression, son, commandes. */
(function () {
  const PT = window.PT;
  const $ = (id) => document.getElementById(id);
  PT.reducedMotion = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);

  if (!window.PT_SONG) {
    $('bars').innerHTML = '<p>Aucun morceau chargé : le fichier <code>song/song.js</code> est introuvable.</p>';
    return;
  }

  const model = PT.loadSong(window.PT_SONG);
  const player = PT.Player(model);
  const keyboard = PT.Keyboard($('kb'), model.range);
  const score = PT.Score($('bars'), model, { onSelect: (k) => player.seek(k) });
  const progress = PT.Progress($('prog'), model, { onSeek: (k) => player.seek(k) });

  let hand = 'both';
  const shown = (n) => hand === 'both' || n.h === hand;

  /* ----- en-tête ----- */
  const m = model.meta;
  document.title = `${m.title} — clavier main droite / main gauche`;
  $('title').textContent = m.title;
  $('subtitle').textContent = [m.key, m.timeSig.join('/'), m.subtitle].filter(Boolean).join(' · ');

  const ICON_PLAY = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15a1 1 0 0 0 1.5.86l12.5-7.5a1 1 0 0 0 0-1.72L8.5 3.64A1 1 0 0 0 7 4.5z"/></svg>';
  const ICON_PAUSE = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="5" y="4" width="5" height="16" rx="1.5"/><rect x="14" y="4" width="5" height="16" rx="1.5"/></svg>';
  /* Nom de la position à l'intérieur du temps : r pas sur stepsPerBeat. */
  const SUB_NAMES = { '1/2': '« et »', '1/4': '2ᵉ double', '3/4': '4ᵉ double', '1/3': '2ᵉ du triolet', '2/3': '3ᵉ du triolet' };
  function subBeat(r) {
    const gcd = (a, b) => (b ? gcd(b, a % b) : a), g = gcd(r, model.stepsPerBeat), f = r / g + '/' + model.stepsPerBeat / g;
    return SUB_NAMES[f] || f + ' de temps';
  }

  function renderNow(k, on) {
    const bar = model.barOf(k), s = k % model.spb, beat = Math.floor(s / model.stepsPerBeat) + 1, r = s % model.stepsPerBeat;
    const part = r ? subBeat(r) : '';
    const list = (H) => {
      if (hand !== 'both' && hand !== H) return '<span class="none">masquée</span>';
      const a = on.filter((n) => n.h === H).sort((x, y) => x.m - y.m);
      return a.length ? a.map((n) => `<span class="big ${H}">${PT.noteName(n.m)}</span>`).join('') : '<span class="none">—</span>';
    };
    const chord = model.chord(bar);
    $('now').innerHTML = `<span class="mnum">Mesure ${bar}<small>temps ${beat}${part ? ' · ' + part : ''}</small></span>`
      + (chord ? `<span class="chord">${PT.esc(chord)}</span>` : '')
      + `<div class="hands2"><div class="hl"><span class="tag R">MAIN DROITE</span>${list('R')}</div>`
      + `<div class="hl"><span class="tag L">MAIN GAUCHE</span>${list('L')}</div></div>`;
  }

  function renderStep(k, scroll) {
    const { on, held } = model.at(k, shown);
    keyboard.show(on, held);
    renderNow(k, on);
    score.setCurrent(k, scroll);
  }

  function playStep(k) {
    const len = player.stepSeconds();
    (model.byK.get(k) || []).filter(shown).forEach((n) => PT.Audio.play(n.m, n.d * len, n.h === 'R' ? 0.9 : 0.65));
  }

  /* ----- événements du lecteur ----- */
  player.on('step', ({ k }) => { renderStep(k, true); playStep(k); });
  player.on('pos', ({ pos, smooth, ms }) => { score.setPlayhead(pos, smooth, ms); progress.update(pos, smooth); });
  player.on('state', ({ playing }) => {
    const b = $('play');
    b.innerHTML = playing ? ICON_PAUSE + '<span>Pause</span>' : ICON_PLAY + '<span>Lecture</span>';
    b.setAttribute('aria-pressed', playing);
  });

  /* ----- commandes ----- */
  $('play').innerHTML = ICON_PLAY + '<span>Lecture</span>';
  $('play').onclick = () => player.toggle();
  $('prev').onclick = () => player.prev();
  $('next').onclick = () => player.next();

  const tempo = $('tempo');
  tempo.max = m.bpm; tempo.min = Math.max(20, Math.round(m.bpm * 0.35)); tempo.value = Math.round(m.bpm * 0.6);
  const applyTempo = () => { $('tempoV').textContent = tempo.value; player.setBpm(+tempo.value); };
  tempo.oninput = applyTempo; applyTempo();

  $('loop').onchange = (e) => player.setLoop(e.target.value);
  player.setLoop($('loop').value);

  $('snd').onchange = (e) => PT.Audio.setEnabled(e.target.checked);
  PT.Audio.on('engine', (info) => {
    const label = { loading: 'chargement du piano…', samples: info.name || 'piano échantillonné', synth: 'son de synthèse', idle: '' }[info.state];
    $('engine').textContent = label; $('engine').dataset.state = info.state;
  });

  $('hands').onclick = (e) => {
    const b = e.target.closest('button'); if (!b) return;
    hand = b.dataset.h;
    document.querySelectorAll('#hands button').forEach((x) => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); });
    document.body.classList.toggle('onlyR', hand === 'R');
    document.body.classList.toggle('onlyL', hand === 'L');
    renderStep(player.step, false);
  };

  document.addEventListener('keydown', (e) => {
    const t = e.target.tagName;
    if (t === 'SELECT' || t === 'INPUT') return;
    if (e.key === 'ArrowRight') { player.next(); e.preventDefault(); }
    else if (e.key === 'ArrowLeft') { player.prev(); e.preventDefault(); }
    else if (e.key === ' ' && t !== 'BUTTON' && t !== 'SUMMARY') { player.toggle(); e.preventDefault(); }
  });

  /* Les mesures ne doivent pas se glisser sous le bandeau fixe quand la page défile. */
  function fixScroll() {
    const hd = document.querySelector('header.top');
    const h = (getComputedStyle(hd).position === 'sticky' ? hd.offsetHeight : 0) + 10;
    document.querySelectorAll('.bar,h2').forEach((e) => (e.style.scrollMarginTop = h + 'px'));
  }
  window.addEventListener('resize', fixScroll);

  /* ----- état initial : sans son, sur la mesure de départ ----- */
  const startK = ((m.startBar || 1) - 1) * model.spb;
  PT.Audio.setEnabled(false);
  player.seek(startK);
  PT.Audio.setEnabled($('snd').checked);
  fixScroll();

  PT.app = { model, player, keyboard, score, progress }; // pratique pour déboguer dans la console
})();

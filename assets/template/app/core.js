/* core.js — espace de noms PT, utilitaires de notes et modèle du morceau.
   Aucun accès au DOM ici : ce module transforme les données brutes (song/song.js) en modèle. */
(function () {
  const PT = (window.PT = window.PT || {});

  PT.NAMES = ['do', 'do♯', 'ré', 'ré♯', 'mi', 'fa', 'fa♯', 'sol', 'sol♯', 'la', 'la♯', 'si'];
  PT.noteName = (m) => PT.NAMES[m % 12];
  PT.octave = (m) => Math.floor(m / 12) - 1;
  PT.isBlack = (m) => [1, 3, 6, 8, 10].includes(m % 12);
  /** Échappe un texte venant des données avant de l'insérer dans du HTML. */
  PT.esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /** Petit bus d'événements : on(nom, fn) / emit(nom, données). */
  PT.emitter = function () {
    const handlers = {};
    return {
      on(evt, fn) { (handlers[evt] = handlers[evt] || []).push(fn); },
      emit(evt, data) { (handlers[evt] || []).forEach((fn) => fn(data)); },
    };
  };

  /**
   * Construit le modèle à partir des données brutes.
   * raw = { meta, sections:[{name,from,to}], chords:{mesure:label}, notes:[[mesure, pas, midi, durée, 'R'|'L']] }
   * Un « pas » est une subdivision de la mesure (meta.stepsPerBar, 16 par défaut).
   */
  PT.loadSong = function (raw) {
    const meta = Object.assign({ title: 'Sans titre', timeSig: [4, 4], stepsPerBar: 16, bpm: 60 }, raw.meta || {});
    const spb = meta.stepsPerBar;
    const stepsPerBeat = spb / meta.timeSig[0];
    const notes = raw.notes.map(([bar, s, m, d, h]) => ({ bar, s, m, d, h, k: (bar - 1) * spb + s }));
    const byK = new Map();
    notes.forEach((n) => { if (!byK.has(n.k)) byK.set(n.k, []); byK.get(n.k).push(n); });
    const steps = [...byK.keys()].sort((a, b) => a - b);
    const lastBar = notes.reduce((mx, n) => Math.max(mx, n.bar), 1);
    let sections = (raw.sections || []).slice();
    if (!sections.length) sections = [{ name: 'Morceau', from: 1, to: lastBar }];
    const bars = Math.max(lastBar, ...sections.map((s) => s.to));
    const chords = raw.chords || {};
    const src = meta.source || {};

    // Étendue du clavier : on élargit jusqu'à une touche blanche de chaque côté.
    let lo = notes.reduce((mn, n) => Math.min(mn, n.m), 127) - 1;
    let hi = notes.reduce((mx, n) => Math.max(mx, n.m), 0) + 1;
    while (PT.isBlack(lo)) lo--;
    while (PT.isBlack(hi)) hi++;

    const model = {
      meta, sections, chords, notes, byK, steps, spb, stepsPerBeat, bars,
      totalSteps: bars * spb,
      range: { lo, hi },
      barOf: (k) => Math.floor(k / spb) + 1,
      sectionOf: (bar) => sections.find((s) => bar >= s.from && bar <= s.to) || sections[sections.length - 1],
      chord: (bar) => chords[bar] || '',
      /** Repère dans la vidéo d'origine (m:ss), ou '' si la source n'est pas connue. */
      barTime(bar) {
        // Tempo libre : un instant par mesure (barTimes) ; tempo régulier : début + durée constante.
        let t;
        if (src.barTimes && src.barTimes[bar - 1] != null) t = src.barTimes[bar - 1];
        else if (src.bar1Start != null && src.barDuration != null) t = src.bar1Start + (bar - 1) * src.barDuration;
        else return '';
        if (t < 0) return '';
        return Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0');
      },
      /** Notes attaquées au pas k et notes encore tenues à ce pas. */
      at(k, filter) {
        const ok = filter || (() => true);
        return {
          on: (byK.get(k) || []).filter(ok),
          held: notes.filter((n) => n.k < k && k < n.k + n.d && ok(n)),
        };
      },
    };
    return model;
  };
})();

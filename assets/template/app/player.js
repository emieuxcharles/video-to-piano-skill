/* player.js — transport : position, lecture, tempo, boucle. Aucun DOM, aucun son.
   Événements émis :
     'step'  { k }                 le pas courant (un instant où des notes sont attaquées) a changé
     'pos'   { pos, smooth, ms }   la tête de lecture a bougé (à chaque subdivision pendant la lecture)
     'state' { playing }           lecture / pause */
(function () {
  const PT = (window.PT = window.PT || {});

  PT.Player = function (model) {
    const em = PT.emitter();
    const st = { cur: 0, pos: model.steps[0] || 0, playing: false, bpm: model.meta.bpm, loop: 'sec', timer: null };
    const stepMs = () => 60000 / st.bpm / model.stepsPerBeat;

    function setIndex(i) {
      st.cur = Math.max(0, Math.min(model.steps.length - 1, i));
      st.pos = model.steps[st.cur];
      em.emit('step', { k: st.pos });
      em.emit('pos', { pos: st.pos, smooth: false });
    }
    /** Plage de lecture selon le mode de boucle : [début, fin exclue, boucler ?] */
    function range() {
      const bar = model.barOf(st.pos);
      if (st.loop === 'bar') return [(bar - 1) * model.spb, bar * model.spb, true];
      if (st.loop === 'sec') { const s = model.sectionOf(bar); return [(s.from - 1) * model.spb, s.to * model.spb, true]; }
      return [0, model.totalSteps, false];
    }
    function tick() {
      const [a, b, loop] = range();
      st.pos++;
      if (st.pos >= b) { if (loop) st.pos = a; else { st.pos = b - 1; api.pause(); return; } }
      if (model.byK.has(st.pos)) { st.cur = model.steps.indexOf(st.pos); em.emit('step', { k: st.pos }); }
      em.emit('pos', { pos: st.pos, smooth: true, ms: stepMs() });
    }
    function restartTimer() { clearInterval(st.timer); st.timer = setInterval(tick, stepMs()); }

    const api = {
      on: em.on,
      get playing() { return st.playing; },
      get bpm() { return st.bpm; },
      get step() { return st.pos; },
      stepSeconds: () => stepMs() / 1000,
      next() { setIndex(st.cur + 1); },
      prev() { setIndex(st.cur - 1); },
      /** Va au pas joué le plus proche de k (dans la même mesure si possible). */
      seek(k) {
        let i = model.steps.findIndex((x) => x >= k);
        if (i < 0) i = model.steps.length - 1;
        if (model.steps[i] !== k && i > 0 && model.barOf(model.steps[i]) !== model.barOf(k)) i--;
        setIndex(i);
      },
      play() {
        if (st.playing) return;
        st.playing = true; st.pos = model.steps[st.cur];
        em.emit('state', { playing: true });
        em.emit('step', { k: st.pos });
        em.emit('pos', { pos: st.pos, smooth: true, ms: stepMs() });
        restartTimer();
      },
      pause() {
        if (!st.playing) return;
        st.playing = false; clearInterval(st.timer);
        em.emit('state', { playing: false });
        em.emit('pos', { pos: st.pos, smooth: false });
      },
      toggle() { st.playing ? api.pause() : api.play(); },
      setBpm(v) { st.bpm = v; if (st.playing) restartTimer(); },
      setLoop(mode) { st.loop = mode; },
    };
    return api;
  };
})();

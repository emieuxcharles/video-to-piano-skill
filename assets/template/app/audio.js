/* audio.js — moteur de son du piano.
   1) Échantillons réels (samples/salamander.js, un enregistrement toutes les tierces mineures,
      transposé par vitesse de lecture pour les notes intermédiaires).
   2) À défaut, synthèse additive de secours.
   Indépendant du reste : PT.Audio.play(midi, duréeEnSecondes, vélocité). */
(function () {
  const PT = (window.PT = window.PT || {});
  const em = PT.emitter();
  let ctx = null, master = null, enabled = true;
  let state = 'idle'; // idle | loading | samples | synth
  const buffers = new Map(); // midi de l'échantillon -> AudioBuffer
  let sampleKeys = [];

  function b64ToArrayBuffer(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return bytes.buffer;
  }

  function setState(s) { state = s; em.emit('engine', PT.Audio.info()); }

  function loadSamples() {
    const bank = window.PT_SAMPLES;
    if (!bank || !bank.files) { setState('synth'); return; }
    setState('loading');
    const keys = Object.keys(bank.files);
    let left = keys.length;
    const done = () => {
      if (--left > 0) return;
      sampleKeys = [...buffers.keys()].sort((a, b) => a - b);
      setState(buffers.size ? 'samples' : 'synth');
    };
    keys.forEach((k) => {
      try {
        ctx.decodeAudioData(b64ToArrayBuffer(bank.files[k]), (buf) => { buffers.set(+k, buf); sampleKeys = [...buffers.keys()]; done(); }, done);
      } catch (e) { done(); }
    });
  }

  /** Crée le contexte audio (doit être appelé depuis un geste utilisateur). */
  function unlock() {
    if (ctx) { if (ctx.state === 'suspended') ctx.resume(); return true; }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return false;
    try { ctx = new AC(); } catch (e) { return false; }
    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -14; comp.ratio.value = 3; comp.attack.value = 0.004; comp.release.value = 0.2;
    master = ctx.createGain(); master.gain.value = 0.85;
    master.connect(comp); comp.connect(ctx.destination);
    loadSamples();
    return true;
  }

  function nearestSample(m) {
    let best = null;
    for (const k of sampleKeys) if (best === null || Math.abs(k - m) < Math.abs(best - m)) best = k;
    return best;
  }

  function playSample(m, dur, vel, t) {
    const k = nearestSample(m);
    const src = ctx.createBufferSource();
    src.buffer = buffers.get(k);
    src.playbackRate.value = Math.pow(2, (m - k) / 12);
    const g = ctx.createGain();
    const hold = Math.max(dur + 0.3, 0.9); // la note continue de sonner un peu, comme avec la pédale
    g.gain.setValueAtTime(vel, t);
    g.gain.setTargetAtTime(0, t + hold, 0.22);
    src.connect(g); g.connect(master);
    src.start(t); src.stop(t + hold + 1.6);
  }

  /** Secours sans échantillons : partiels légèrement inharmoniques, les aigus s'éteignent plus vite. */
  function playSynth(m, dur, vel, t) {
    const f = 440 * Math.pow(2, (m - 69) / 12);
    const len = Math.max(dur + 0.4, 1.0) * (m > 84 ? 0.6 : 1);
    const out = ctx.createGain(); out.gain.value = vel * 0.32; out.connect(master);
    [1, 2, 3, 4, 5, 6].forEach((n) => {
      const fr = f * n * Math.sqrt(1 + 0.0004 * n * n);
      if (fr > 9000) return;
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.type = 'sine'; o.frequency.value = fr;
      const a = 1 / Math.pow(n, 1.3);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(a, t + 0.006);
      g.gain.exponentialRampToValueAtTime(0.0006, t + len / (1 + (n - 1) * 0.45));
      o.connect(g); g.connect(out); o.start(t); o.stop(t + len + 0.05);
    });
  }

  PT.Audio = {
    on: em.on,
    unlock,
    setEnabled(v) { enabled = !!v; },
    /** midi : numéro de note ; dur : durée en secondes ; vel : 0..1 */
    play(midi, dur, vel) {
      if (!enabled || !unlock()) return;
      const t = ctx.currentTime + 0.01;
      const v = vel == null ? 0.8 : vel;
      // Pendant le chargement, on utilise les échantillons dès qu'il y en a assez pour couvrir le clavier.
      if (state === 'samples' || (state === 'loading' && buffers.size > 8)) playSample(midi, dur, v, t);
      else playSynth(midi, dur, v, t);
    },
    info() {
      const bank = window.PT_SAMPLES;
      return { state, name: bank && bank.name ? bank.name : null };
    },
  };
})();

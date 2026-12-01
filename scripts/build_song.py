"""Étape 5 — notes détectées + réglages du morceau -> données lues par l'interface.

Usage : python3 build_song.py <events.json> <song.config.json> <dossier song/> [--dump]

- Cale chaque note sur une grille de pas (meta.stepsPerBar par mesure).
- Répartit les mains, dans cet ordre de priorité :
    hands.overrides  [[mesure, pas, midi, "L"|"R"], ...]   cas particuliers
    hands.byColor    {"green": "R", "blue": "L"}           quand la vidéo colore chaque main
    hands.split      numéro MIDI : en dessous = main gauche (60 = do central)
- Sans sections dans la config, découpe le morceau en blocs de 8 mesures pour que la boucle reste utile.
- Écrit song.js (chargé par la page) et song.json (mêmes données).
--dump : affiche le morceau mesure par mesure, pour repérer sections, accords et notes mal attribuées.
"""
import json, os, sys

NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def fit_step(onsets, anchor, guess):
    """Durée d'un pas (±5 % autour de guess) qui aligne le mieux les attaques sur la grille."""
    best = None
    for i in range(-250, 251):
        p = guess * (1 + i / 5000.0)
        err = sum(abs(((t - anchor) / p + 0.5) % 1 - 0.5) for t in onsets) / max(1, len(onsets))
        if best is None or err < best[0]:
            best = (err, p)
    return best[1]


def main(events_path, config_path, out_dir, dump=False):
    events = json.load(open(events_path))
    cfg = json.load(open(config_path))
    meta = dict(cfg['meta'])
    spb = meta.setdefault('stepsPerBar', 16)
    beats = meta.setdefault('timeSig', [4, 4])[0]
    grid = cfg['grid']
    anchor, anchor_bar = grid['anchorTime'], grid.get('anchorBar', 1)
    step = grid.get('step')
    if step is None:
        guess = 60.0 / grid['bpmHint'] / (spb / beats)
        step = fit_step([e[0] for e in events if e[0] >= anchor], anchor, guess)
    t0 = anchor - (anchor_bar - 1) * spb * step

    hands = cfg.get('hands', {})
    split, by_color = hands.get('split', 60), hands.get('byColor', {})
    overrides = {(b, s, m): h for b, s, m, h in hands.get('overrides', [])}
    notes, dropped = set(), 0
    for t, dur, midi, color in events:
        k = round((t - t0) / step)
        if k < 0:
            dropped += 1
            continue
        bar, s = k // spb + 1, k % spb
        hand = overrides.get((bar, s, midi)) or by_color.get(color) or ('L' if midi < split else 'R')
        notes.add((bar, s, midi, max(1, round(dur / step)), hand))
    notes = sorted(notes)
    bars = notes[-1][0]

    sections = cfg.get('sections') or [{'name': 'Mesures %d–%d' % (a, min(a + 7, bars)), 'from': a, 'to': min(a + 7, bars)}
                                       for a in range(1, bars + 1, 8)]
    meta['bpm'] = round(60.0 / (step * spb / beats))
    meta['source'] = {'video': meta.pop('video', None), 'bar1Start': round(t0, 3), 'barDuration': round(step * spb, 4)}
    song = {'meta': meta, 'sections': sections, 'chords': cfg.get('chords', {}), 'notes': notes}

    os.makedirs(out_dir, exist_ok=True)
    body = json.dumps(song, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(out_dir, 'song.json'), 'w').write(body + '\n')
    open(os.path.join(out_dir, 'song.js'), 'w').write('/* Généré par build_song.py — ne pas modifier à la main. */\nwindow.PT_SONG=' + body + ';\n')
    print('%d notes, %d mesures, tempo %d, pas %.4f s, mesure 1 à %.2f s -> %s' % (len(notes), bars, meta['bpm'], step, t0, out_dir))
    if dropped:
        print('ATTENTION : %d notes avant la mesure 1 ont été ignorées (anchorBar trop petit ?)' % dropped)
    off = sum(abs(((t - t0) / step + 0.5) % 1 - 0.5) for t, *_ in events) / len(events)
    print('écart moyen à la grille : %.2f pas (au-delà de 0,15, revoir le calage)' % off)

    if dump:
        nm = lambda m: NAMES[m % 12] + str(m // 12 - 1)
        for b in range(1, bars + 1):
            print('--- mesure %d (%.1f s)' % (b, t0 + (b - 1) * spb * step))
            for s in range(spb):
                here = [n for n in notes if n[0] == b and n[1] == s]
                if here:
                    L = ' '.join(nm(n[2]) for n in here if n[4] == 'L')
                    Rr = ' '.join('%s(%d)' % (nm(n[2]), n[3]) for n in here if n[4] == 'R')
                    print('  pas %2d | G: %-22s | D: %s' % (s, L, Rr))


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(args[0], args[1], args[2], '--dump' in sys.argv)

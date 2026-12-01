"""Étape 5 — notes détectées + réglages du morceau -> données lues par l'interface.

Usage : python3 build_song.py <events.json> <song.config.json> <dossier song/> [--dump]

Calage sur la grille (meta.stepsPerBar pas par mesure), au choix dans `grid` :
  - tempo régulier : anchorTime + anchorBar + step (ou bpmHint) ;
  - tempo libre    : downbeats = {"first": n° de la première mesure repérée, "times": [premier temps de chaque mesure,
                     ..., fin de la dernière]} ; chaque note est placée proportionnellement dans sa mesure.
  Options communes : snap (n'utiliser qu'un pas sur N), chordWindow (secondes entre deux attaques d'un même accord,
                     accord roulé compris, dans la limite de chordSpan secondes au total),
                     place ([[instant_s, mesure, pas]] : position imposée pour les attaques à cet instant).

Répartition des mains, par ordre de priorité :
    hands.overrides  [[mesure, pas, midi, "L"|"R"], ...]   cas particuliers
    hands.byColor    {"green": "R", "blue": "L"}           quand la vidéo colore chaque main
    hands.split      numéro MIDI : en dessous = main gauche (60 = do central)

Sans sections dans la config, le morceau est découpé en blocs de 8 mesures pour que la boucle reste utile.
Écrit song.js (chargé par la page) et song.json (mêmes données).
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


def make_grid(grid, events, spb, beats):
    """Renvoie (position(t) en pas depuis la mesure 1, début de chaque mesure connue, durée médiane d'une mesure)."""
    if 'downbeats' in grid:
        first, times = grid['downbeats']['first'], grid['downbeats']['times']
        if len(times) < 2 or any(b <= a for a, b in zip(times, times[1:])):
            sys.exit('grid.downbeats.times doit contenir au moins deux instants strictement croissants.')

        def position(t):
            i = 0
            while i < len(times) - 2 and t >= times[i + 1]:
                i += 1
            return (first - 1 + i) * spb + (t - times[i]) / (times[i + 1] - times[i]) * spb     # extrapole avant et après

        lens = sorted(b - a for a, b in zip(times, times[1:]))
        bar_len = lens[len(lens) // 2]
        starts = {first + i: t for i, t in enumerate(times[:-1])}
        for b in range(first - 1, 0, -1):                                                        # mesures avant la première repérée
            starts[b] = starts[b + 1] - (times[1] - times[0])
        return position, starts, bar_len

    anchor, anchor_bar = grid['anchorTime'], grid.get('anchorBar', 1)
    step = grid.get('step')
    if step is None:
        step = fit_step([e[0] for e in events if e[0] >= anchor], anchor, 60.0 / grid['bpmHint'] / (spb / beats))
    t0 = anchor - (anchor_bar - 1) * spb * step
    return (lambda t: (t - t0) / step), {1: t0}, step * spb


def main(events_path, config_path, out_dir, dump=False):
    events = sorted(json.load(open(events_path)))
    cfg = json.load(open(config_path))
    meta = dict(cfg['meta'])
    spb = meta.setdefault('stepsPerBar', 16)
    beats = meta.setdefault('timeSig', [4, 4])[0]
    grid = cfg['grid']
    position, starts, bar_len = make_grid(grid, events, spb, beats)
    snap = grid.get('snap', 1)
    window = grid.get('chordWindow', 0.06 if 'downbeats' in grid else 0)
    placed = [(t, (bar - 1) * spb + s) for t, bar, s in grid.get('place', [])]

    hands = cfg.get('hands', {})
    split, by_color = hands.get('split', 60), hands.get('byColor', {})
    overrides = {(b, s, m): h for b, s, m, h in hands.get('overrides', [])}

    # 1. Regrouper les attaques quasi simultanées (accords), puis placer chaque groupe sur la grille.
    groups = []                                                            # [instant, pas, erreur ou None, [événements]]
    span, last_onset = grid.get('chordSpan', 0.4), None
    for e in events:
        # Même accord si l'attaque suit de près la précédente du groupe (accord roulé), sans dépasser chordSpan au total.
        if groups and e[0] - last_onset <= window and e[0] - groups[-1][0] <= span:
            groups[-1][3].append(e); last_onset = e[0]
            continue
        last_onset = e[0]
        forced = [fk for ft, fk in placed if abs(ft - e[0]) < 0.05]
        x = position(e[0]) / snap
        groups.append([e[0], forced[0] if forced else int(round(x)) * snap, None if forced else abs(x - round(x)), [e]])

    # 2. Tempo libre : une mesure qui contient exactement autant d'attaques que de cases est une suite de notes
    #    régulières. On les range alors dans l'ordre, une par case : l'ordre est plus fiable que la proportion de temps
    #    quand le pianiste presse ou retient à l'intérieur de la mesure.
    if 'downbeats' in grid:
        by_bar = {}
        for g in groups:
            by_bar.setdefault(g[1] // spb, []).append(g)
        for b, gs in by_bar.items():
            if len(gs) == spb // snap and all(g[2] is not None for g in gs):
                for i, g in enumerate(gs):
                    g[1], g[2] = b * spb + i * snap, 0.0

    notes, dropped, errs = set(), 0, [g[2] for g in groups if g[2] is not None]
    far = sorted(((g[2], g[0]) for g in groups if g[2] is not None and g[2] > 0.3), reverse=True)[:8]
    for _, k, _, evs in groups:
        for t, dur, midi, color in evs:
            if k < 0:
                dropped += 1
                continue
            bar, s = k // spb + 1, k % spb
            length = max(1, int(round(position(t + dur) - position(t))))
            hand = overrides.get((bar, s, midi)) or by_color.get(color) or ('L' if midi < split else 'R')
            notes.add((bar, s, midi, length, hand))
    notes = sorted(notes)
    if not notes:
        sys.exit('Aucune note placée : vérifier le calage.')
    bars = notes[-1][0]

    sections = cfg.get('sections') or [{'name': 'Mesures %d–%d' % (a, min(a + 7, bars)), 'from': a, 'to': min(a + 7, bars)}
                                       for a in range(1, bars + 1, 8)]
    meta['bpm'] = int(round(60.0 / (bar_len / beats)))
    source = {'video': meta.pop('video', None), 'bar1Start': round(starts[1], 3), 'barDuration': round(bar_len, 4)}
    if 'downbeats' in grid:                                               # tempo libre : un repère vidéo exact par mesure
        last = max(starts)
        source['barTimes'] = [round(starts[b] if b in starts else starts[last] + (b - last) * bar_len, 2) for b in range(1, bars + 1)]
    meta['source'] = source
    song = {'meta': meta, 'sections': sections, 'chords': cfg.get('chords', {}), 'notes': notes}

    os.makedirs(out_dir, exist_ok=True)
    body = json.dumps(song, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(out_dir, 'song.json'), 'w').write(body + '\n')
    open(os.path.join(out_dir, 'song.js'), 'w').write('/* Généré par build_song.py — ne pas modifier à la main. */\nwindow.PT_SONG=' + body + ';\n')

    mode = 'tempo libre, %d mesures repérées' % (len(grid['downbeats']['times']) - 1) if 'downbeats' in grid else 'pas %.4f s' % (bar_len / spb)
    print('%d notes, %d mesures, tempo %d, %s, mesure 1 à %.2f s -> %s' % (len(notes), bars, meta['bpm'], mode, starts[1], out_dir))
    if dropped:
        print('ATTENTION : %d notes avant la mesure 1 ont été ignorées (numéro de mesure de départ trop petit ?)' % dropped)
    if errs:
        off = sum(errs) / len(errs)
        unit = 'pas' if snap == 1 else 'unité de %d pas' % snap
        print('écart moyen à la grille : %.2f %s (viser moins de 0,10 ; au-delà de 0,15, revoir le calage)' % (off, unit))
        if far:
            print('attaques les plus éloignées de la grille (à contrôler, ou à fixer avec grid.place) : '
                  + ', '.join('%.2f s (%.2f)' % (t, e) for e, t in far))

    if dump:
        nm = lambda m: NAMES[m % 12] + str(m // 12 - 1)
        for b in range(1, bars + 1):
            print('--- mesure %d%s' % (b, ' (%.1f s)' % starts[b] if b in starts else ''))
            for s in range(spb):
                here = [n for n in notes if n[0] == b and n[1] == s]
                if here:
                    L = ' '.join('%s(%d)' % (nm(n[2]), n[3]) for n in here if n[4] == 'L')
                    Rr = ' '.join('%s(%d)' % (nm(n[2]), n[3]) for n in here if n[4] == 'R')
                    print('  pas %2d | G: %-30s | D: %s' % (s, L, Rr))


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    if len(args) < 3 or '-h' in sys.argv or '--help' in sys.argv:
        sys.exit(__doc__)
    main(args[0], args[1], args[2], '--dump' in sys.argv)

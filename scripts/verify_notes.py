"""Étape 3 — contre-vérification : compare les touches allumées (events.json) aux barres qui tombent.

Usage : python3 verify_notes.py <dossier de travail> [--lowest-midi N] [--ref-frame I]

La ligne lue juste au-dessus du clavier voit passer chaque barre au moment où la note commence.
C'est une deuxième lecture indépendante de la vidéo. Les barres de deux touches voisines se touchent à l'image :
une barre est donc ignorée si une touche voisine d'un demi-ton est allumée au même instant. Conséquence :
deux notes voisines d'un demi-ton jouées ensemble ne peuvent pas être confirmées par cette méthode.
"""
import json, sys
from collections import defaultdict
from ptlib import Rows, color_name, dark_runs, keyboard_layout, name


def main(argv):
    folder = argv[0]
    lowest = int(argv[argv.index('--lowest-midi') + 1]) if '--lowest-midi' in argv else None
    ref = int(argv[argv.index('--ref-frame') + 1]) if '--ref-frame' in argv else 0
    R = Rows(folder)
    black_row = [sum(R.px(ref, 1, x)) for x in range(R.W)]
    layout, _ = keyboard_layout([c for c, _ in dark_runs(black_row)], R.W, lowest)

    bars = defaultdict(list)
    for m, (x, _) in layout.items():
        xi, on = int(round(x)), None
        for fi, t in enumerate(R.times):
            lit = color_name(R.px(fi, 0, xi), min_sat=35, min_val=60) is not None
            if lit and on is None:
                on = t
            elif not lit and on is not None:
                bars[m].append((on, t - on)); on = None
    lights = defaultdict(list)
    for t, d, m, _ in json.load(open(folder + '/events.json')):
        lights[m].append((t, d))

    # Décalage entre le passage de la barre et l'allumage de la touche.
    lags = sorted(min(c) for m in bars for tb, _ in bars[m]
                  for c in [[tl - tb for tl, _ in lights.get(m, []) if -0.15 < tl - tb < 0.8]] if c)
    lag = lags[len(lags) // 2] if lags else 0.0

    def overlaps(m, t, d, src):
        return any(tl - 0.12 < t < tl + dl + 0.12 or t - 0.12 < tl < t + d + 0.12 for tl, dl in src.get(m, []))

    missing, extra = [], []
    for m in sorted(set(bars) | set(lights)):
        L = lights.get(m, []); used = [False] * len(L)
        for tb, db in bars.get(m, []):
            cand = [i for i, (tl, _) in enumerate(L) if not used[i] and abs(tl - tb - lag) < 0.15]
            if cand:
                used[min(cand, key=lambda i: abs(L[i][0] - tb - lag))] = True
            elif db > 0.05 and not overlaps(m - 1, tb + lag, db, lights) and not overlaps(m + 1, tb + lag, db, lights):
                missing.append((tb + lag, db, m))
        shifted = {m: [(t + lag, d) for t, d in bars.get(m, [])]}
        extra += [(L[i][0], L[i][1], m) for i, u in enumerate(used) if not u and not overlaps(m, L[i][0], L[i][1], shifted)]

    print('%d barres vues, %d touches allumées, décalage %.2f s' % (sum(map(len, bars.values())), sum(map(len, lights.values())), lag))
    print('barres sans touche allumée (notes peut-être manquées) : %d' % len(missing))
    for t, d, m in sorted(missing):
        print('   %7.2f s  durée %.2f  %s' % (t, d, name(m)))
    print('touches allumées sans barre (notes peut-être en trop) : %d' % len(extra))
    for t, d, m in sorted(extra):
        print('   %7.2f s  durée %.2f  %s' % (t, d, name(m)))


if __name__ == '__main__':
    main(sys.argv[1:])

"""Étape 3 — contre-vérification : compare les touches allumées (events.json) aux barres qui tombent.

Usage : python3 verify_notes.py <dossier de travail> [--from S] [--to S] [--lowest-midi N] [--ref-frame I]
        (mêmes options que detect_notes.py)

La ligne lue juste au-dessus du clavier voit passer chaque barre au moment où la note commence.
C'est une deuxième lecture indépendante de la vidéo. Les barres de deux touches voisines se touchent à l'image :
une barre est donc ignorée si une touche voisine d'un demi-ton est allumée au même instant. Conséquence :
deux notes voisines d'un demi-ton jouées ensemble ne peuvent pas être confirmées par cette méthode.

Toutes les vidéos n'ont pas de barres (clavier dessiné sous une partition, par exemple). Le script le constate
et le dit : utiliser alors compare_passages.py ou la partition affichée comme seconde source.
"""
import json, sys
from collections import defaultdict
from ptlib import Rows, color_name, layout_from, name, usage


def main(argv):
    usage(__doc__, argv, 1)
    folder = argv[0]
    R = Rows(folder)
    layout, ref, first, last = layout_from(R, argv)

    bars = defaultdict(list)
    for m, (x, _) in layout.items():
        xi, on = int(round(x)), None
        for fi in range(first, last + 1):
            t = R.times[fi]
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

    missing, extra, held = [], [], 0
    for m in sorted(set(bars) | set(lights)):
        L = lights.get(m, []); used = [False] * len(L)
        for tb, db in bars.get(m, []):
            cand = [i for i, (tl, _) in enumerate(L) if not used[i] and abs(tl - tb - lag) < 0.15]
            if cand:
                used[min(cand, key=lambda i: abs(L[i][0] - tb - lag))] = True
            elif any(tl + 0.1 < tb + lag < tl + dl + 0.05 for tl, dl in L):
                held += 1          # suite de la barre d'une note tenue, coupée à l'image (halo, reflet) : rien de manqué
            elif db > 0.05 and not overlaps(m - 1, tb + lag, db, lights) and not overlaps(m + 1, tb + lag, db, lights):
                missing.append((tb + lag, db, m))
        shifted = {m: [(t + lag, d) for t, d in bars.get(m, [])]}
        extra += [(L[i][0], L[i][1], m) for i, u in enumerate(used) if not u and not overlaps(m, L[i][0], L[i][1], shifted)]

    n_bars, n_lights = sum(map(len, bars.values())), sum(map(len, lights.values()))
    matched = n_lights - len(extra)
    if n_lights and matched < 0.5 * n_lights:
        print('%d touches allumées, mais seulement %d retrouvées au-dessus du clavier.' % (n_lights, matched))
        print('Cette vidéo ne semble pas avoir de barres qui tombent : cette contre-vérification ne s\'applique pas.')
        print('Autres secondes sources possibles : un passage rejoué ailleurs dans la vidéo (compare_passages.py),')
        print('ou la partition affichée à l\'écran (pt_video crop pour l\'agrandir).')
        return
    print('%d barres vues, %d touches allumées, décalage %.2f s' % (n_bars, n_lights, lag))
    if held:
        print('%d morceaux de barres de notes tenues ignorés (barre coupée à l\'image pendant que la touche reste allumée)' % held)
    print('barres sans touche allumée (notes peut-être manquées) : %d' % len(missing))
    for t, d, m in sorted(missing):
        print('   %7.2f s  durée %.2f  %s' % (t, d, name(m)))
    print('touches allumées sans barre (notes peut-être en trop) : %d' % len(extra))
    for t, d, m in sorted(extra):
        print('   %7.2f s  durée %.2f  %s' % (t, d, name(m)))


if __name__ == '__main__':
    main(sys.argv[1:])

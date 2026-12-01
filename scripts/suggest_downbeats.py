"""Tempo libre — propose le premier temps de chaque mesure, à contrôler puis à copier dans grid.downbeats.

Usage : python3 suggest_downbeats.py <events.json> [--bar S] [--below MIDI] [--color NOM] [--start S]

Principe : le premier temps d'une mesure porte le plus souvent une basse. Le script retient les attaques graves,
estime la durée d'une mesure, puis avance de mesure en mesure en choisissant la basse la plus proche de l'instant
attendu ; la durée attendue suit le tempo au fil du morceau. Quand aucune basse ne convient, l'instant est extrapolé
et marqué d'un « ? ».

  --bar S      durée approximative d'une mesure en secondes (sinon estimée : la vérifier, elle peut valoir une demi-mesure
               ou deux mesures)
  --below MIDI ne considérer comme basses que les notes sous ce numéro MIDI (sinon : le tiers le plus grave)
  --color NOM  ne considérer que les notes de cette couleur (la main gauche, si la vidéo colore les mains)
  --start S    instant du premier temps de la première mesure (sinon : la première basse)

C'est une proposition. Les passages libres (introduction, cadence, point d'orgue, ralenti final) sont ceux où elle se
trompe : comparer avec la musique, corriger à la main, puis vérifier avec build_song.py --dump.
"""
import json, sys
from ptlib import name, option, usage


def main(argv):
    usage(__doc__, argv, 1)
    ev = sorted(json.load(open(argv[0])))
    color, start = option(argv, '--color', str), option(argv, '--start', float)
    pool = [e for e in ev if color is None or e[3] == color]
    if not pool:
        sys.exit('Aucune note de couleur %s.' % color)
    # Sans couleur, on se limite au tiers le plus grave ; avec une couleur (la main gauche), toutes ses notes comptent
    # et c'est la préférence pour la note la plus grave qui départage.
    below = option(argv, '--below', int) or (128 if color else sorted(e[2] for e in pool)[len(pool) // 3] + 1)
    # Attaques graves, regroupées : (instant, note la plus grave)
    bass = []
    for t, d, m, c in pool:
        if m >= below:
            continue
        if bass and t - bass[-1][0] < 0.12:
            bass[-1] = (bass[-1][0], min(bass[-1][1], m))
        else:
            bass.append((t, m))
    if len(bass) < 3:
        sys.exit('Trop peu de basses sous %s pour proposer des mesures ; essayer --below plus haut.' % name(below))

    L = option(argv, '--bar', float)
    if L is None:
        # Durée de mesure la plus probable : l'écart qui sépare le plus souvent deux basses très graves.
        lows = [t for t, m in bass if m <= sorted(m for _, m in bass)[len(bass) // 4]]
        hist = {}
        for i, a in enumerate(lows):
            for b in lows[i + 1:i + 4]:
                if 0.8 <= b - a <= 6:
                    hist[round((b - a) * 5) / 5.0] = hist.get(round((b - a) * 5) / 5.0, 0) + 1
        top = sorted(hist.items(), key=lambda kv: -kv[1])[:4]
        print('écarts les plus fréquents entre basses très graves : ' + ', '.join('%.1f s (×%d)' % kv for kv in top))
        print('la durée d\'une mesure est l\'un d\'eux ou un multiple : en cas de doute, la donner avec --bar')
        L = top[0][0] if top else 2.0
    end = max(t + d for t, d, m, c in ev)
    t = start if start is not None else bass[0][0]
    out = [(t, True)]
    while t + 0.6 * L < end:
        expect = t + L
        cands = [(abs(bt - expect) + 0.012 * L * bm, bt) for bt, bm in bass if abs(bt - expect) < 0.35 * L]   # proche de l'instant attendu, et grave
        if cands:
            nt = min(cands)[1]
            L = 0.7 * L + 0.3 * (nt - t)                                    # le tempo attendu suit le jeu
            out.append((nt, True))
        else:
            nt = expect
            out.append((nt, False))
        t = nt
    if out[-1][0] < end:                                                    # borne de fin de la dernière mesure
        out.append((round(out[-1][0] + L, 2), False))

    print('basses : notes sous %s%s ; durée de mesure de départ %.2f s' % (name(below), ' de couleur ' + color if color else '', option(argv, '--bar', float) or L))
    print('mesure  instant   durée   (? = extrapolé, aucune basse à cet endroit)')
    for i, ((a, ok), (b, _)) in enumerate(zip(out, out[1:]), 1):
        print('  %3d  %7.2f s  %5.2f s %s' % (i, a, b - a, '' if ok else '?'))
    guessed = sum(1 for _, ok in out[:-1] if not ok)
    print('%d mesures proposées, dont %d extrapolées.' % (len(out) - 1, guessed))
    print('"downbeats": {"first": 1, "times": [%s]}' % ', '.join('%.2f' % a for a, _ in out))


if __name__ == '__main__':
    main(sys.argv[1:])

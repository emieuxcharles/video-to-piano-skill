"""Étape 2 — repère les touches qui s'allument, image par image.

Usage : python3 detect_notes.py <dossier de travail> [--from S] [--to S] [--lowest-midi N] [--ref-frame I]
        (le dossier contient rows.bin et times.txt produits par `pt_video rows`)

Écrit <dossier>/events.json : [[début_s, durée_s, midi, couleur], ...]
Une touche est « allumée » quand sa couleur est saturée (les touches au repos sont grises).
--from / --to  : ne garder qu'une partie de la vidéo, en secondes (l'interprétation, sans la publicité ni le tutoriel lent).
--ref-frame    : numéro d'une image où aucune touche n'est enfoncée ; choisie automatiquement par défaut.
"""
import json, sys
from collections import Counter
from ptlib import Rows, color_name, layout_from, name, usage, NAMES


def main(argv):
    usage(__doc__, argv, 1)
    folder = argv[0]
    R = Rows(folder)
    layout, ref, first, last = layout_from(R, argv)
    keys = sorted((m, int(round(x)), 1 if kind == 'black' else 2) for m, (x, kind) in layout.items())
    print('image de référence : n° %d (%.2f s) ; clavier de %d touches, %s → %s'
          % (ref, R.times[ref], len(keys), name(keys[0][0]), name(keys[-1][0])))

    events, state = [], {}
    for fi in range(first, last + 1):
        t = R.times[fi]
        for m, x, row in keys:
            c = color_name(R.avg(fi, row, x))
            st = state.get(m)
            if c and not st:
                state[m] = (t, c)
            elif st and c != st[1]:
                events.append([st[0], t - st[0], m, st[1]])
                if c:
                    state[m] = (t, c)
                else:
                    del state[m]
    end = R.times[last]
    for m, (t, c) in state.items():
        events.append([t, end - t, m, c])
    events.sort()
    json.dump(events, open(folder + '/events.json', 'w'))

    if not events:
        sys.exit('Aucune note détectée : vérifier les lignes choisies, la plage de temps et --ref-frame.')
    print('%d notes, de %.1f s à %.1f s' % (len(events), events[0][0], events[-1][0]))
    print('étendue  :', name(min(e[2] for e in events)), '→', name(max(e[2] for e in events)))
    for color, n in Counter(e[3] for e in events).most_common():
        ms = [e[2] for e in events if e[3] == color]
        print('couleur %-7s: %4d notes, %s → %s' % (color, n, name(min(ms)), name(max(ms))))
    print('notes les plus fréquentes :', ', '.join('%s×%d' % (NAMES[pc], n) for pc, n in Counter(e[2] % 12 for e in events).most_common(7)))
    # Les longs silences séparent souvent des parties distinctes de la vidéo (interprétation, publicité, tutoriel lent).
    gaps = [(b[0] - (a[0] + a[1]), a[0] + a[1], b[0]) for a, b in zip(events, events[1:]) if b[0] - (a[0] + a[1]) > 4]
    if gaps:
        print('silences de plus de 4 s (frontières possibles entre parties de la vidéo) :')
        for g, a, b in gaps:
            print('   de %.1f s à %.1f s' % (a, b))


if __name__ == '__main__':
    main(sys.argv[1:])

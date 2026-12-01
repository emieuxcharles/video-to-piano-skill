"""Étape 1 — repère le ou les claviers dans une image de la vidéo et propose les 3 lignes de pixels à lire.

Usage : python3 calibrate.py <image.rgb> <largeur> <hauteur> [--band N] [--ymin Y] [--ymax Y]
        (image.rgb vient de `pt_video frame` ; choisir un instant où aucune touche n'est enfoncée)

Une vidéo peut montrer plusieurs claviers (un clavier dessiné ET un vrai piano filmé). Le script les liste tous ;
par défaut il retient celui dont les touches noires sont les plus régulières, ce qui favorise un clavier dessiné.
Regarder le PNG pour confirmer, et forcer le choix avec --band N ou en limitant la zone avec --ymin / --ymax.

Écrit <image>.calib.json avec rows = [au-dessus du clavier, milieu des touches noires, bas des touches blanches].
"""
import json, sys
from ptlib import dark_runs, keyboard_layout, name, usage


def opt(argv, flag, cast=int):
    return cast(argv[argv.index(flag) + 1]) if flag in argv else None


def main(argv):
    usage(__doc__, argv, 3)
    path, W, H = argv[0], int(argv[1]), int(argv[2])
    ymin, ymax, band = opt(argv, '--ymin') or 0, opt(argv, '--ymax') or H - 1, opt(argv, '--band')
    data = open(path, 'rb').read()
    if len(data) != W * H * 3:
        sys.exit('Taille du fichier incohérente avec %dx%d.' % (W, H))

    def sums(y):
        row = data[y * W * 3:(y + 1) * W * 3]
        return [row[i] + row[i + 1] + row[i + 2] for i in range(0, W * 3, 3)]

    def bright_fraction(row):
        return sum(1 for v in row if v > 450) / float(W)

    # Une ligne « de touches noires » : au moins 10 plages sombres de largeur comparable, séparées par du blanc.
    counts = [0] * H
    for y in range(ymin, ymax + 1):
        row = sums(y)
        runs = dark_runs(row)
        widths = sorted(w for _, w in runs)
        if len(runs) >= 10 and widths[-1] <= 2.2 * widths[len(widths) // 2] and bright_fraction(row) > 0.3:
            counts[y] = len(runs)
    bands, y = [], 0
    while y < H:
        if counts[y]:
            s = y
            while y < H and counts[y] == counts[s]:
                y += 1
            if y - s >= 4:
                bands.append((s, y - 1, counts[s]))
        else:
            y += 1
    if not bands:
        sys.exit('Aucun clavier trouvé : pas de bande de touches noires régulière. Regarder le PNG, choisir un autre instant '
                 '(image noire ? touches enfoncées ?) ou limiter la zone avec --ymin / --ymax.')

    cands = []
    for yb0, yb1, n_black in bands:
        y_black = (yb0 + yb1) // 2
        runs = dark_runs(sums(y_black))
        try:
            layout, ww = keyboard_layout([c for c, _ in runs], W)
        except ValueError:
            continue
        # Bas des touches blanches : la première suite continue de lignes claires sous les touches noires
        # (on s'arrête dès qu'elle finit, pour ne pas déborder sur ce qui se trouve sous le clavier).
        whites, yy = [], yb1 + 1
        while yy < H and not whites and yy <= yb1 + (yb1 - yb0) + 10:
            if bright_fraction(sums(yy)) > 0.7:
                while yy < H and bright_fraction(sums(yy)) > 0.7:
                    whites.append(yy); yy += 1
            yy += 1
        if not whites:
            continue
        y_top = yb0
        while y_top > 0 and bright_fraction(sums(y_top - 1)) > 0.3:
            y_top -= 1
        # Régularité : écart-type des largeurs de touches noires rapporté à leur moyenne (0 = dessin parfait).
        ws = [w for _, w in runs]; mean = sum(ws) / len(ws)
        jitter = (sum((w - mean) ** 2 for w in ws) / len(ws)) ** 0.5 / mean
        cands.append({'band': len(cands), 'blackRows': [yb0, yb1], 'blackKeys': n_black, 'keys': len(layout),
                      'lowest': name(min(layout)), 'highest': name(max(layout)), 'lowestMidi': min(layout),
                      'whiteKeyWidth': round(ww, 2), 'jitter': round(jitter, 3),
                      'rows': [max(0, y_top - max(4, H // 60)), y_black, whites[len(whites) // 2]]})
    if not cands:
        sys.exit('Des bandes sombres ont été vues, mais aucune ne ressemble à un clavier complet.')

    print('Claviers candidats :')
    for c in cands:
        print('  --band %d : lignes %d à %d, %d touches (%s → %s), touche blanche %.1f px, irrégularité %.3f, rows=%d,%d,%d'
              % (c['band'], c['blackRows'][0], c['blackRows'][1], c['keys'], c['lowest'], c['highest'], c['whiteKeyWidth'], c['jitter'], *c['rows']))
    chosen = cands[band] if band is not None else min(cands, key=lambda c: (c['jitter'], -c['keys']))
    out = dict(chosen, width=W, height=H)
    json.dump(out, open(path.rsplit('.', 1)[0] + '.calib.json', 'w'), indent=1)
    print('Retenu : --band %d' % chosen['band'])
    print('rows=%d,%d,%d' % tuple(chosen['rows']))
    if len(cands) > 1:
        print('Plusieurs claviers : vérifier sur le PNG que le clavier retenu est celui dont les touches se colorent.')
    if chosen['keys'] != 88:
        print('Ce clavier n\'a pas 88 touches : l\'octave est devinée. La confirmer sur l\'image (repère C4, partition affichée) '
              'et passer --lowest-midi aux étapes suivantes si elle est fausse.')


if __name__ == '__main__':
    main(sys.argv[1:])

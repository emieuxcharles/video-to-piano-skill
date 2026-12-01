"""Étape 1 — repère le clavier dans une image de la vidéo et propose les 3 lignes de pixels à lire.

Usage : python3 calibrate.py <image.rgb> <largeur> <hauteur>
        (image.rgb vient de `pt_video frame` ; choisir un instant où aucune touche n'est enfoncée)

Affiche et écrit dans <image>.calib.json :
  rows = [au-dessus du clavier, milieu des touches noires, bas des touches blanches]
"""
import json, sys
from ptlib import dark_runs, keyboard_layout, name


def main(path, W, H):
    data = open(path, 'rb').read()
    assert len(data) == W * H * 3, 'taille du fichier incohérente avec %dx%d' % (W, H)
    def sums(y):
        row = data[y * W * 3:(y + 1) * W * 3]
        return [row[i] + row[i + 1] + row[i + 2] for i in range(0, W * 3, 3)]

    # Zone des touches noires : la plus longue suite de lignes montrant le même nombre de plages sombres régulières.
    counts = []
    for y in range(H):
        row = sums(y)
        runs = dark_runs(row)
        widths = sorted(w for _, w in runs)
        bright = sum(1 for v in row if v > 450) / float(W)   # entre les touches noires, on doit voir du blanc
        regular = len(runs) >= 10 and widths[-1] <= 2.2 * widths[len(widths) // 2] and bright > 0.3
        counts.append(len(runs) if regular else 0)
    best = (0, 0, 0)                                        # (longueur, début, nombre de touches noires)
    y = 0
    while y < H:
        if counts[y]:
            s = y
            while y < H and counts[y] == counts[s]:
                y += 1
            if y - s > best[0]:
                best = (y - s, s, counts[s])
        else:
            y += 1
    length, yb0, n_black = best
    if length < 4:
        sys.exit('Clavier introuvable : aucune bande de touches noires régulière. Regarder le PNG et choisir un autre instant.')
    yb1 = yb0 + length - 1
    y_black = (yb0 + yb1) // 2

    # Zone des touches blanches seules : lignes claires sous les touches noires.
    whites = [yy for yy in range(yb1 + 1, H) if sum(1 for v in sums(yy) if v > 450) > 0.7 * W]
    if not whites:
        sys.exit('Bas des touches blanches introuvable sous la ligne %d.' % yb1)
    y_white = whites[len(whites) // 2]

    # Haut du clavier : on remonte tant que les lignes ressemblent encore au clavier.
    y_top = yb0
    while y_top > 0 and sum(1 for v in sums(y_top - 1) if v > 450) > 0.3 * W:
        y_top -= 1
    y_above = max(0, y_top - max(4, H // 60))

    layout, ww = keyboard_layout([c for c, _ in dark_runs(sums(y_black))], W)
    lo, hi = min(layout), max(layout)
    out = {'width': W, 'height': H, 'rows': [y_above, y_black, y_white], 'blackKeys': n_black,
           'keys': len(layout), 'lowest': name(lo), 'highest': name(hi), 'lowestMidi': lo, 'whiteKeyWidth': round(ww, 2)}
    json.dump(out, open(path.rsplit('.', 1)[0] + '.calib.json', 'w'), indent=1)
    print('touches noires : lignes %d à %d (%d touches noires)' % (yb0, yb1, n_black))
    print('clavier        : %d touches, de %s à %s, touche blanche = %.2f px' % (len(layout), name(lo), name(hi), ww))
    print('rows=%d,%d,%d' % tuple(out['rows']))
    if len(layout) != 88:
        print('ATTENTION : ce n\'est pas un clavier de 88 touches ; vérifier l\'octave sur le PNG et passer --lowest-midi à detect_notes.py si besoin.')


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))

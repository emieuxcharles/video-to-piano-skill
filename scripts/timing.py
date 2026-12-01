"""Étape 4 — aide à trouver le tempo et le début des mesures.

Usage : python3 timing.py <dossier de travail>/events.json [--all]
        (--all : lister toutes les attaques, utile pour relever les premiers temps d'un morceau à tempo libre)

Affiche :
  1. les durées de pas candidates (la plus petite subdivision régulière du morceau) ;
  2. les premières attaques, basses d'abord, pour repérer un premier temps net (anchorTime) et la longueur d'une mesure.
Le choix final revient à qui lit ces chiffres : voir SKILL.md, « Caler la grille ».
"""
import json, sys
from ptlib import name, usage


def frac_error(onsets, anchor, p):
    """Écart moyen à la grille, en fraction de pas, pour le meilleur décalage de départ."""
    best = 1.0
    for i in range(12):
        a0 = anchor + p * i / 12.0
        best = min(best, sum(abs(((t - a0) / p + 0.5) % 1 - 0.5) for t in onsets) / len(onsets))
    return best


def main(path):
    ev = json.load(open(path))
    onsets = sorted(set(round(e[0], 3) for e in ev))
    # On ignore le tout début (souvent libre) pour estimer la grille.
    core = [t for t in onsets if t >= onsets[min(len(onsets) - 1, len(onsets) // 10)]]
    anchor = core[0]
    grid = [(frac_error(core, anchor, i / 1000.0), i / 1000.0) for i in range(60, 700)]     # 0,06 s à 0,70 s
    minima = [(e, p) for (e0, _), (e, p), (e1, _) in zip(grid, grid[1:], grid[2:]) if e < e0 and e <= e1 and e < 0.17]
    if not minima:
        print('Aucun pas régulier trouvé : le morceau est sans doute joué à tempo libre (vrai pianiste, rubato).')
        print('Dans ce cas, ne pas chercher un pas constant : relever le premier temps de chaque mesure')
        print('dans la liste ci-dessous et les donner dans grid.downbeats (voir SKILL.md, « Tempo libre »).')
    print('Durées de pas candidates (erreur : 0 = parfaitement régulier, 0,25 = hasard)')
    print('  pas (s)   erreur   tempo selon le nombre de pas par temps :  2      3      4      6')
    for e, p in sorted(minima, key=lambda v: v[1]):
        print('  %.4f    %.3f                                        %6.1f %6.1f %6.1f %6.1f' % (p, e, 60 / (2 * p), 60 / (3 * p), 60 / (4 * p), 60 / (6 * p)))
    print('\nRetenir le pas dont l\'erreur est nettement la plus basse. À erreur quasi égale, préférer le plus grand.')
    print('Si le meilleur pas vaut un tiers d\'un autre candidat, le morceau mêle croches et triolets :')
    print('prendre le petit pas, avec 6 pas par temps (24 par mesure en 4/4).')

    low = sorted(m for _, _, m, _ in ev)[len(ev) // 3]
    print('\nPremières attaques (b = note grave, souvent le 1er temps d\'une mesure)')
    last = None
    limit = len(ev) if '--all' in sys.argv else 90
    for t, d, m, c in ev[:limit]:
        gap = '' if last is None else '+%.2f' % (t - last)
        print('  %7.2f s %6s  %-4s %s %s' % (t, gap, name(m), c, 'b' if m <= low else ''))
        last = t
    basses = [t for t, _, m, _ in ev if m <= low]
    gaps = sorted(round(b - a, 2) for a, b in zip(basses, basses[1:]) if b - a > 0.8)
    if gaps:
        print('\nÉcart médian entre deux notes graves éloignées : %.2f s (indice de la durée d\'une mesure ou demi-mesure)' % gaps[len(gaps) // 2])


if __name__ == '__main__':
    usage(__doc__, sys.argv[1:], 1)
    main(sys.argv[1])

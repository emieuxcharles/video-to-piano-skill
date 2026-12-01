"""Contre-vérification sans barres : compare deux passages de la vidéo censés contenir les mêmes notes.

Usage : python3 compare_passages.py <events.json> <début1-fin1> <début2-fin2> [autre_events.json]
        ex. python3 compare_passages.py work/events.all.json 10-45 120-210

Beaucoup de tutoriels rejouent le morceau plus lentement, ou mains séparées, après l'interprétation.
Le script compare la suite des hauteurs (regroupées en accords) des deux plages et liste les différences.
Le rythme n'est pas comparé : seul l'ordre des notes compte, ce qui tolère un passage plus lent.
Avec un second fichier, la deuxième plage est lue dans celui-ci.
"""
import difflib, json, sys
from ptlib import name, usage


def chords(events, t1, t2, window=0.09):
    out, last = [], None
    for t, d, m, c in sorted(e for e in events if t1 <= e[0] <= t2):
        if last is not None and t - last < window:
            out[-1][1].add(m)
        else:
            out.append((t, {m}))
        last = t
    return [(t, tuple(sorted(ms))) for t, ms in out]


def main(argv):
    usage(__doc__, argv, 3)
    ev1 = json.load(open(argv[0]))
    ev2 = json.load(open(argv[3])) if len(argv) > 3 else ev1
    a1, b1 = map(float, argv[1].split('-')); a2, b2 = map(float, argv[2].split('-'))
    A, B = chords(ev1, a1, b1), chords(ev2, a2, b2)
    sm = difflib.SequenceMatcher(None, [c for _, c in A], [c for _, c in B], autojunk=False)
    print('passage 1 : %d attaques ; passage 2 : %d attaques ; ressemblance %.3f' % (len(A), len(B), sm.ratio()))
    label = lambda seq: ' | '.join('%.1fs %s' % (t, '+'.join(name(m) for m in c)) for t, c in seq) or '—'
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != 'equal':
            print('  %-8s 1: %s\n           2: %s' % ({'replace': 'différent', 'delete': 'en plus 1', 'insert': 'en plus 2'}[tag], label(A[i1:i2]), label(B[j1:j2])))


if __name__ == '__main__':
    main(sys.argv[1:])

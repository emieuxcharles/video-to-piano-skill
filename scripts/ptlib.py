"""ptlib.py — fonctions communes aux scripts : lecture des lignes de pixels, géométrie du clavier, couleurs."""
import colorsys

NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
BLACK_PCS = (1, 3, 6, 8, 10)
WHITE_PCS = (0, 2, 4, 5, 7, 9, 11)


def name(midi):
    return NAMES[midi % 12] + str(midi // 12 - 1)


class Rows:
    """rows.bin + times.txt produits par `pt_video rows` : 3 lignes de pixels par image."""

    def __init__(self, folder):
        lines = open(folder + '/times.txt').read().split('\n')
        head = lines[0].lstrip('#').split()
        self.W, self.H = int(head[0]), int(head[1])
        self.ys = [int(v) for v in head[2].split(',')] if len(head) > 2 else []
        self.times = [float(l) for l in lines[1:] if l.strip()]
        self.raw = open(folder + '/rows.bin', 'rb').read()
        self.frame_size = 3 * self.W * 3

    def px(self, frame, row, x):
        o = frame * self.frame_size + row * self.W * 3 + x * 3
        return self.raw[o], self.raw[o + 1], self.raw[o + 2]

    def avg(self, frame, row, x, half=1):
        r = g = b = n = 0
        for dx in range(-half, half + 1):
            if 0 <= x + dx < self.W:
                p = self.px(frame, row, x + dx)
                r += p[0]; g += p[1]; b += p[2]; n += 1
        return r / n, g / n, b / n


def color_name(rgb, min_sat=45, min_val=70):
    """Nom de couleur d'un pixel « allumé », ou None s'il est gris (touche au repos, fond)."""
    r, g, b = rgb
    mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn < min_sat or mx < min_val:
        return None
    h = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)[0] * 360
    for limit, label in ((20, 'red'), (45, 'orange'), (70, 'yellow'), (165, 'green'), (200, 'cyan'),
                         (260, 'blue'), (300, 'purple'), (345, 'pink')):
        if h < limit:
            return label
    return 'red'


def dark_runs(pixels_sum, threshold=200, min_width=3):
    """Centres et largeurs des plages sombres d'une ligne (les touches noires)."""
    runs, x, W = [], 0, len(pixels_sum)
    while x < W:
        if pixels_sum[x] < threshold:
            s = x
            while x < W and pixels_sum[x] < threshold:
                x += 1
            if x - s >= min_width:
                runs.append(((s + x - 1) / 2.0, x - s))
        else:
            x += 1
    return runs


def keyboard_layout(black_centers, width, lowest_midi=None):
    """Associe chaque touche à une abscisse, à partir des centres des touches noires.

    Renvoie {midi: (x, 'black'|'white')}. Les touches noires vont par groupes de 2 (do♯ ré♯) et de 3
    (fa♯ sol♯ la♯) : l'alternance donne le nom des notes. L'octave est fixée par lowest_midi (numéro MIDI
    de la touche la plus à gauche) ; sinon on suppose que le milieu de l'image tombe près du mi4.
    """
    bc = sorted(black_centers)
    if len(bc) < 5:
        raise ValueError('trop peu de touches noires détectées (%d)' % len(bc))
    gaps = [b - a for a, b in zip(bc, bc[1:])]
    small = sorted(gaps)[len(gaps) // 4]                  # écart typique à l'intérieur d'un groupe
    groups, cur = [], [bc[0]]
    for g, x in zip(gaps, bc[1:]):
        if g > small * 1.35:
            groups.append(cur); cur = [x]
        else:
            cur.append(x)
    groups.append(cur)
    if len(groups) < 3:
        raise ValueError('groupes de touches noires illisibles')
    # Le 2e groupe est forcément complet : sa taille donne le type de tous les autres.
    second_is_three = len(groups[1]) == 3
    pcs = []
    for i, grp in enumerate(groups):
        three = second_is_three if i % 2 == 1 else not second_is_three
        full = [6, 8, 10] if three else [1, 3]
        if i == 0:
            pcs += full[len(full) - len(grp):]             # groupe coupé à gauche : on garde la fin
        else:
            pcs += full[:len(grp)]                         # groupe coupé à droite : on garde le début
    # Numérotation relative en demi-tons, puis position des touches blanches par régression.
    rel = [pcs[0]]
    for pc in pcs[1:]:
        rel.append(rel[-1] + ((pc - rel[-1]) % 12 or 12))

    def white_index(semitone):                             # nombre de touches blanches avant cette note
        o, pc = divmod(semitone, 12)
        return o * 7 + sum(1 for w in WHITE_PCS if w < pc)

    # Une touche noire est centrée sur la frontière entre deux blanches : x = x0 + ww * (index de la blanche de droite)
    idx = [white_index(s + 1) for s in rel]
    n = len(idx); mi = sum(idx) / n; mx = sum(bc) / n
    ww = sum((i - mi) * (x - mx) for i, x in zip(idx, bc)) / sum((i - mi) ** 2 for i in idx)
    x0 = mx - ww * mi

    keys_rel = {}
    for s, x in zip(rel, bc):
        keys_rel[s] = (x, 'black')
    s = rel[0] - 12
    while s <= rel[-1] + 12:
        if s % 12 in WHITE_PCS:
            x = x0 + ww * (white_index(s) + 0.5)
            if ww * 0.3 <= x <= width - ww * 0.3:
                keys_rel[s] = (x, 'white')
        s += 1
    lo = min(keys_rel)
    if lowest_midi is None:
        center = min(keys_rel, key=lambda k: abs(keys_rel[k][0] - width / 2.0))
        shift = round((64 - center) / 12.0) * 12
    else:
        shift = lowest_midi - lo
        if (lo + shift) % 12 != lo % 12:
            raise ValueError('lowest_midi=%d ne correspond pas à la touche la plus à gauche (%s)' % (lowest_midi, NAMES[lo % 12]))
    return {s + shift: v for s, v in keys_rel.items()}, ww


def option(argv, flag, cast=float, default=None):
    return cast(argv[argv.index(flag) + 1]) if flag in argv else default


def pick_ref_frame(R, first=0, last=None):
    """Numéro d'une image où le clavier est visible et où aucune touche n'est allumée.

    Parmi les images sans aucun pixel coloré sur les deux lignes du clavier, on retient le nombre de touches noires
    le plus souvent vu, puis la première image qui en montre autant. Compter seulement les images « au repos » écarte
    à la fois les touches enfoncées (colorées) et les images de transition. Évite de supposer que la vidéo commence
    sur un clavier au repos.
    """
    last = len(R.times) - 1 if last is None else last
    step = max(1, (last - first) // 600)
    seen = {}
    for fi in range(first, last + 1, step):
        black = [R.px(fi, 1, x) for x in range(R.W)]
        n = len(dark_runs([sum(p) for p in black]))
        lit = sum(1 for p in black if color_name(p) is not None)
        lit += sum(1 for x in range(0, R.W, 2) if color_name(R.px(fi, 2, x)) is not None)
        if n >= 5:
            seen[fi] = (n, lit)
    if not seen:
        raise ValueError('aucune image ne montre de clavier sur la ligne des touches noires')
    quiet = min(lit for _, lit in seen.values())
    rest = {fi: n for fi, (n, lit) in seen.items() if lit == quiet}
    counts = {}
    for n in rest.values():
        counts[n] = counts.get(n, 0) + 1
    target = max(counts, key=lambda n: (counts[n], n))
    return min(fi for fi, n in rest.items() if n == target)


def frame_range(R, argv):
    """Indices de la première et de la dernière image pour --from / --to (en secondes)."""
    t1, t2 = option(argv, '--from', float, R.times[0]), option(argv, '--to', float, R.times[-1])
    idx = [i for i, t in enumerate(R.times) if t1 <= t <= t2]
    if not idx:
        raise ValueError('aucune image entre %.1f s et %.1f s' % (t1, t2))
    return idx[0], idx[-1]


def layout_from(R, argv):
    """Géométrie du clavier lue sur l'image de référence (--ref-frame, ou choisie automatiquement)."""
    first, last = frame_range(R, argv)
    ref = option(argv, '--ref-frame', int)
    if ref is None:
        ref = pick_ref_frame(R, first, last)
    black_row = [sum(R.px(ref, 1, x)) for x in range(R.W)]
    layout, ww = keyboard_layout([c for c, _ in dark_runs(black_row)], R.W, option(argv, '--lowest-midi', int))
    return layout, ref, first, last


def usage(doc, argv, needed):
    """Affiche l'aide du script et s'arrête si -h / --help est demandé ou s'il manque des arguments."""
    positional = [a for a in argv if not a.startswith('-')]
    if '-h' in argv or '--help' in argv or len(positional) < needed:
        raise SystemExit(doc)

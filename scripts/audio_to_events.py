"""Voie audio — relève les notes d'un enregistrement de piano seul, à l'oreille (sans image).

Usage : python3 audio_to_events.py <fichier son ou vidéo> <dossier de travail> [--from S] [--to S] [--min-duration S]
        python3 audio_to_events.py --setup        (une seule fois, avec l'accord de l'utilisateur : voir ci-dessous)

Écrit <dossier>/events.json au même format que detect_notes.py : [[début_s, durée_s, midi, ""], ...].
La couleur est vide : le son ne dit pas quelle main joue.
Écrit aussi <dossier>/events.audio.json, avec la force de chaque note (1 à 127) en cinquième valeur.

Entrée : MP3, M4A, WAV, AIFF, ou la bande-son d'un MP4 / MOV. Le décodage passe par `afconvert` (fourni avec macOS),
à défaut par `ffmpeg`.
--from / --to     : ne garder qu'une partie de l'enregistrement, en secondes.
--min-duration S  : écarter les notes plus courtes (défaut 0,05 s : à cette durée, ce sont des fausses détections).

--setup installe le modèle de transcription dans <skill>/.venv (environ 900 Mo, rien en dehors de ce dossier) :
PyTorch, la bibliothèque piano_transcription_inference (Kong et al., ByteDance, licence MIT) et son modèle de 165 Mo
téléchargé depuis zenodo.org. Pour tout retirer : supprimer le dossier .venv.
La variable PT_AUDIO_VENV permet de placer cet environnement ailleurs.

Ce modèle est entraîné sur du piano seul. Avec du chant, d'autres instruments ou du bruit, le relevé est faux
sans que rien ne le signale : ne pas l'utiliser.
"""
import hashlib, json, os, shutil, subprocess, sys
from collections import Counter

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = os.environ.get('PT_AUDIO_VENV') or os.path.join(SKILL, '.venv')
VENV_PY = os.path.join(VENV, 'bin', 'python')
MODEL = os.path.join(VENV, 'model', 'note_pedal.pth')
MODEL_URL = 'https://zenodo.org/records/4034264/files/CRNN_note_F1=0.9677_pedal_F1=0.9186.pth?download=1'
MODEL_SHA256 = 'c3fa9730725bf4a762f1c14bc80cd5986eacda01b026f5a4a2525cd607876141'
PACKAGES = ['torch', 'piano_transcription_inference']
RATE = 16000                                    # fréquence d'échantillonnage attendue par le modèle
DECODE_RATE = 44100                             # décodage ; le passage à 16 kHz est fait par librosa (voir transcribe)
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
name = lambda m: NAMES[m % 12] + str(m // 12 - 1)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def setup():
    if sys.version_info < (3, 9):
        sys.exit('Il faut python3 en version 3.9 ou plus récente.')
    if not os.path.exists(VENV_PY):
        print('création de l\'environnement', VENV)
        subprocess.check_call([sys.executable, '-m', 'venv', VENV])
    subprocess.check_call([VENV_PY, '-m', 'pip', 'install', '-q', '--upgrade', 'pip'])
    print('installation de', ', '.join(PACKAGES), '(quelques minutes)')
    subprocess.check_call([VENV_PY, '-m', 'pip', 'install', '-q'] + PACKAGES)
    if not (os.path.exists(MODEL) and sha256(MODEL) == MODEL_SHA256):
        import urllib.request
        os.makedirs(os.path.dirname(MODEL), exist_ok=True)
        print('téléchargement du modèle (165 Mo) depuis zenodo.org')
        urllib.request.urlretrieve(MODEL_URL, MODEL + '.part')
        if sha256(MODEL + '.part') != MODEL_SHA256:
            os.remove(MODEL + '.part')
            sys.exit('Le modèle téléchargé ne correspond pas à l\'empreinte attendue : il n\'a pas été gardé.')
        os.replace(MODEL + '.part', MODEL)
    print('prêt :', VENV)


def decode(src, dst):
    """Convertit n'importe quel fichier son (ou la bande-son d'une vidéo) en WAV mono 44,1 kHz."""
    if shutil.which('afconvert'):
        cmd = ['afconvert', '-f', 'WAVE', '-d', 'LEI16@%d' % DECODE_RATE, '-c', '1', src, dst]
    elif shutil.which('ffmpeg'):
        cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '1', '-ar', str(DECODE_RATE), '-c:a', 'pcm_s16le', dst]
    else:
        sys.exit('Ni afconvert (macOS) ni ffmpeg : impossible de décoder le son.')
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode or not os.path.exists(dst):
        sys.exit('Décodage impossible (%s) : %s\nUn fichier sans piste son, ou une piste WebM / Opus, ne convient pas ; '
                 'essayer un M4A, un MP3 ou un WAV.' % (cmd[0], r.stdout.decode(errors='replace').strip()))


def transcribe(wav_path):
    """Renvoie [[début_s, durée_s, midi, vélocité], ...]. S'exécute dans l'environnement du modèle."""
    import contextlib, io, librosa, torch
    # Le passage à 16 kHz est confié à librosa, comme à l'entraînement du modèle : demandé à afconvert,
    # il a donné un tiers de fausses notes en plus lors de l'essai de référence.
    audio, _ = librosa.load(wav_path, sr=RATE, mono=True)
    print('son : %.1f s' % (len(audio) / float(RATE)))
    from piano_transcription_inference import PianoTranscription
    with contextlib.redirect_stdout(io.StringIO()):                    # la bibliothèque affiche une ligne par segment
        out = PianoTranscription(device=torch.device('cpu'), checkpoint_path=MODEL).transcribe(audio, None)
    return sorted([float(n['onset_time']), float(n['offset_time'] - n['onset_time']), int(n['midi_note']), int(n['velocity'])]
                  for n in out['est_note_events'])


def option(argv, flag, cast, default=None):
    return cast(argv[argv.index(flag) + 1]) if flag in argv else default


def main(argv):
    if '-h' in argv or '--help' in argv or not argv:
        sys.exit(__doc__)
    if '--setup' in argv:
        return setup()
    values = [flag for flag in ('--from', '--to', '--min-duration') if flag in argv]
    skip = {argv.index(f) + 1 for f in values}
    args = [a for i, a in enumerate(argv) if not a.startswith('--') and i not in skip]
    if len(args) < 2:
        sys.exit(__doc__)
    src, folder = args[0], args[1]
    if not os.path.exists(src):
        sys.exit('Fichier introuvable : ' + src)
    if not (os.path.exists(VENV_PY) and os.path.exists(MODEL)):
        sys.exit('Le modèle de transcription n\'est pas installé.\nDemander l\'accord de l\'utilisateur (environ 900 Mo dans '
                 '%s, téléchargés depuis pypi.org et zenodo.org), puis :\n    python3 "%s" --setup' % (VENV, os.path.abspath(__file__)))
    if os.path.realpath(sys.prefix) != os.path.realpath(VENV):          # se relancer dans l'environnement du modèle
        os.execv(VENV_PY, [VENV_PY, os.path.abspath(__file__)] + argv)

    os.makedirs(folder, exist_ok=True)
    wav_path = os.path.join(folder, 'audio.wav')
    decode(src, wav_path)
    notes = transcribe(wav_path)
    os.remove(wav_path)

    lo, hi = option(argv, '--from', float, 0.0), option(argv, '--to', float, float('inf'))
    shortest = option(argv, '--min-duration', float, 0.05)
    kept = [n for n in notes if lo <= n[0] <= hi and n[1] >= shortest]
    short = sum(1 for n in notes if lo <= n[0] <= hi and n[1] < shortest)
    json.dump([[round(t, 3), round(d, 3), m, v] for t, d, m, v in kept], open(os.path.join(folder, 'events.audio.json'), 'w'))
    events = [[round(t, 3), round(d, 3), m, ''] for t, d, m, v in kept]
    json.dump(events, open(os.path.join(folder, 'events.json'), 'w'))

    if not events:
        sys.exit('Aucune note détectée : vérifier que le fichier contient bien du piano, et la plage de temps.')
    print('%d notes, de %.1f s à %.1f s%s' % (len(events), events[0][0], events[-1][0],
                                             ' (%d notes de moins de %.2f s écartées)' % (short, shortest) if short else ''))
    print('étendue  :', name(min(e[2] for e in events)), '→', name(max(e[2] for e in events)))
    print('notes les plus fréquentes :', ', '.join('%s×%d' % (NAMES[pc], n) for pc, n in Counter(e[2] % 12 for e in events).most_common(7)))
    weak = sorted(n[3] for n in kept)[len(kept) // 10]
    print('force des notes : médiane %d ; un dixième des notes sous %d (les plus faibles sont les moins sûres)'
          % (sorted(n[3] for n in kept)[len(kept) // 2], weak))
    gaps = [(a[0] + a[1], b[0]) for a, b in zip(events, events[1:]) if b[0] - (a[0] + a[1]) > 4]
    if gaps:
        print('silences de plus de 4 s (frontières possibles entre parties) :')
        for a, b in gaps:
            print('   de %.1f s à %.1f s' % (a, b))
    print('Relevé à l\'oreille, par un modèle : aucune seconde source ne le confirme. Lors de l\'essai de référence '
          '(460 notes connues),\n95 % des notes ont été retrouvées et une note relevée sur dix était en trop, surtout '
          'des doublures à l\'octave inférieure\ndans le grave. Le dire à l\'utilisateur.')


if __name__ == '__main__':
    main(sys.argv[1:])

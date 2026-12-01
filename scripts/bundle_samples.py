"""Regroupe les MP3 d'une banque de sons en un seul fichier JS (base64), lisible depuis file://.

Usage : python3 pipeline/bundle_samples.py samples/salamander samples/salamander.js "Salamander Grand Piano"
Les fichiers doivent s'appeler <Note><Octave>.mp3 avec « s » pour dièse : A0.mp3, Ds1.mp3, Fs4.mp3...
"""
import base64, json, os, re, sys

SEMI = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def midi_of(name):
    m = re.fullmatch(r'([A-G])(s?)(-?\d)', name)
    if not m:
        return None
    return SEMI[m.group(1)] + (1 if m.group(2) else 0) + 12 * (int(m.group(3)) + 1)

def main(src, out, label):
    files = {}
    for fn in sorted(os.listdir(src)):
        base, ext = os.path.splitext(fn)
        midi = midi_of(base)
        if ext.lower() != '.mp3' or midi is None:
            continue
        with open(os.path.join(src, fn), 'rb') as f:
            files[str(midi)] = base64.b64encode(f.read()).decode('ascii')
    bank = {'name': label, 'format': 'mp3', 'files': files}
    with open(out, 'w') as f:
        f.write('/* Généré par pipeline/bundle_samples.py — ne pas modifier à la main. */\n')
        f.write('window.PT_SAMPLES=' + json.dumps(bank, separators=(',', ':')) + ';\n')
    print(len(files), 'échantillons ->', out, round(os.path.getsize(out) / 1e6, 2), 'Mo')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'Piano')

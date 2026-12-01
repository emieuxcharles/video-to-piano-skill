---
name: video-to-piano-skill
description: Transforme une vidéo tutoriel de piano (type Synthesia, « barres qui tombent » sur un clavier) en une page interactive pour apprendre le morceau — clavier qui montre les touches, notes séparées main droite / main gauche, mesure par mesure, lecture avec de vrais sons de piano, tempo réglable et boucle. À utiliser dès que l'utilisateur fournit une vidéo de piano (.mp4, .mov, .webm…) et veut apprendre à jouer le morceau, en extraire les notes, obtenir « la partition » ou savoir quelles touches appuyer, même s'il ne demande pas explicitement une page. Also use for "piano tutorial video to notes", "Synthesia video to sheet / keyboard view", "learn this piano song from a video".
---

# Vidéo de piano → page d'apprentissage

Une vidéo tutoriel montre un clavier dont les touches s'allument. Ce skill lit ces touches image par image, en tire les notes, puis fabrique un dossier autonome contenant une page web : clavier, mesures découpées main droite / main gauche, lecteur avec sons de piano.

Le résultat s'ouvre par double-clic sur `index.html`, sans serveur ni connexion.

## Ce qu'il faut avant de commencer

- **macOS** avec les outils en ligne de commande Xcode (`swiftc`) et `python3`. La lecture de la vidéo passe par AVFoundation, donc aucun autre outil n'est requis. Sur un autre système, voir `references/sans-macos.md` (variante ffmpeg, non testée).
- **Une vidéo du bon type** : clavier visible en bas de l'image sur toute sa largeur, touches qui se colorent quand elles sont jouées. Une vidéo filmant de vraies mains sur un vrai piano ne convient pas : le dire à l'utilisateur plutôt que de produire un relevé faux.

## Organisation du dossier produit

Créer un dossier par morceau, à l'endroit choisi par l'utilisateur :

```
<morceau>/
  index.html, app/, samples/     copiés depuis assets/template/ (ne pas les modifier)
  song/song.config.json          réglages du morceau, écrits à la main (étapes 4 à 6)
  song/song.js, song/song.json   générés par build_song.py
  work/                          fichiers intermédiaires (events.json à conserver, rows.bin jetable)
```

```bash
cp -R "<skill>/assets/template/." "<morceau>/" && mkdir -p "<morceau>/song" "<morceau>/work"
```

Dans tout ce qui suit, `<skill>` est le dossier de ce skill et les commandes se lancent depuis `<morceau>`.

## Les étapes

### 1. Regarder la vidéo et repérer le clavier

```bash
swiftc -O "<skill>/scripts/pt_video.swift" -o work/pt_video
work/pt_video info "<video>"
work/pt_video frame "<video>" 0 work/ref
```

Ouvrir `work/ref.png` avec l'outil de lecture d'images. On cherche une image où **aucune touche n'est enfoncée** et où le clavier est entièrement visible. Si l'instant 0 montre un titre ou un fondu, essayer d'autres instants. Noter aussi quelques images en cours de morceau pour voir les couleurs utilisées.

```bash
python3 "<skill>/scripts/calibrate.py" work/ref.rgb <largeur> <hauteur>
```

Le script annonce le nombre de touches, la plus grave, la plus aiguë, et une ligne `rows=a,b,c`. Vérifier que c'est plausible : un piano complet a 88 touches de A0 à C8, dont 36 noires. Si le clavier affiché est plus court (61 ou 76 touches), l'octave est devinée ; la confirmer sur l'image (repère « C4 » ou do central) et passer `--lowest-midi N` aux étapes 2 et 3.

### 2. Lire les touches allumées

```bash
work/pt_video rows "<video>" work <a,b,c>
python3 "<skill>/scripts/detect_notes.py" work
```

Si l'image de référence n'est pas la première de la vidéo, ajouter `--ref-frame <numéro d'image>` (temps × images par seconde).

Lire le résumé affiché, il dit beaucoup :

- **Les couleurs.** Deux couleurs qui se partagent le clavier (l'une dans le grave, l'autre dans l'aigu) signifient que la vidéo colore chaque main : c'est la meilleure source pour la répartition des mains (étape 5). Une couleur présente sur tout le clavier ne dit rien sur les mains.
- **Les notes les plus fréquentes** donnent la tonalité. Ne pas se fier à un texte « C major » affiché dans la vidéo : c'est souvent une étiquette par défaut.

### 3. Contre-vérifier

```bash
python3 "<skill>/scripts/verify_notes.py" work
```

Cette étape compare les touches allumées aux barres qui tombent : deux lectures indépendantes de la même vidéo. Quelques écarts isolés (une note très courte, une touche tout au bord) sont normaux. Des dizaines d'écarts signalent un mauvais repérage du clavier : revenir à l'étape 1. Garder ce résultat pour le rapport final, y compris ses limites (deux notes voisines d'un demi-ton jouées ensemble ne peuvent pas être confirmées).

### 4. Caler la grille (tempo et mesures)

C'est l'étape qui demande le plus de jugement, et celle où une erreur passe inaperçue.

```bash
python3 "<skill>/scripts/timing.py" work/events.json
```

Trois choses à déterminer :

- **Le pas** (`grid.step`) : la plus petite subdivision régulière. Prendre le candidat dont l'erreur est nettement la plus basse. Attention aux triolets : si le meilleur pas vaut un tiers d'un autre candidat, la musique mêle croches et triolets, et il faut ce petit pas avec 6 pas par temps. Choisir des doubles croches « par habitude » déplace alors les notes de mélodie sans que rien ne le signale.
- **Le nombre de pas par mesure** (`meta.stepsPerBar`) et la mesure (`meta.timeSig`) : pas × pas par temps × temps par mesure doit égaler la durée d'une mesure, qu'on lit dans l'écart entre les notes graves qui reviennent régulièrement. Exemples : 16 en 4/4 binaire, 24 en 4/4 avec triolets, 12 en 3/4 binaire, 12 en 6/8.
- **L'ancre** (`grid.anchorTime`, `grid.anchorBar`) : l'instant d'un premier temps net, en général une basse seule au début d'un motif régulier, et le numéro de cette mesure. Une introduction jouée librement précède souvent ce point : lui donner les mesures 1 à n et ancrer sur la première mesure régulière.

Écrire `song/song.config.json` (format complet dans `references/format.md`) :

```json
{
  "meta": { "title": "…", "key": "…", "subtitle": "d'après le tutoriel vidéo", "timeSig": [4, 4], "stepsPerBar": 16, "startBar": 1, "video": "<fichier>" },
  "grid": { "anchorTime": 11.915, "anchorBar": 4, "step": 0.2055 },
  "hands": { "split": 60 }
}
```

```bash
python3 "<skill>/scripts/build_song.py" work/events.json song/song.config.json song --dump
```

Contrôler deux choses dans la sortie : l'**écart moyen à la grille** (viser moins de 0,10 pas ; au-delà de 0,15 le calage est faux) et le **dump** : les basses doivent tomber sur le pas 0 des mesures, les motifs répétés doivent occuper les mêmes pas d'une mesure à l'autre. Sinon, corriger l'ancre ou le pas et relancer.

### 5. Répartir les mains

Dans `hands`, par ordre de priorité :

1. `byColor` — `{"green": "R", "blue": "L"}` — quand la vidéo colore chaque main (constat de l'étape 2).
2. `split` — numéro MIDI sous lequel une note va à la main gauche (60 = do central). Choisir la valeur qui sépare le mieux l'accompagnement de la mélodie d'après le dump.
3. `overrides` — `[[mesure, pas, midi, "L"]]` pour les notes de la zone médiane mal classées : la note du haut d'un arpège de main gauche, un accord de main gauche qui dépasse le seuil. Le critère est physique : une main couvre à peu près une octave, et une note isolée loin de la mélodie appartient à l'accompagnement.

Sans coloration par main, cette répartition est une déduction : le dire à l'utilisateur.

### 6. Sections et accords (recommandé)

À partir du dump, repérer les passages qui se répètent et nommer les sections (`sections` : nom, première et dernière mesure). Elles servent à la boucle de travail et à la barre de progression ; sans elles, le morceau est découpé en blocs de 8 mesures. Les accords par mesure (`chords`) sont facultatifs : ne les indiquer que s'ils sont clairs. Relancer `build_song.py` après chaque modification de la config.

### 7. Vérifier la page et livrer

Ouvrir `index.html` dans un navigateur et vérifier : le titre s'affiche, le clavier couvre toutes les notes, la lecture avance, la pastille indique « Salamander Grand Piano ». Certains aperçus intégrés ne chargent pas les scripts d'un fichier local ; dans ce cas servir le dossier avec `python3 -m http.server`.

Dire à l'utilisateur, sans enjoliver :

- le nombre de notes et de mesures, la tonalité, le tempo ;
- le résultat de la contre-vérification de l'étape 3 ;
- ce qui est déduit et non lu dans la vidéo : mains (sauf coloration), sections, accords ;
- ce qui n'a pas été vérifié (l'oreille : le son de la vidéo n'est pas analysé).

Si l'utilisateur veut apprendre le morceau, proposer un guide de travail adapté à son niveau (ordre des sections, passages difficiles, doigtés proposés). Ne pas simplifier la musique sans qu'il le demande.

## Limites à connaître

- Le relevé vient de l'image seule. La bande-son n'est pas écoutée.
- Chaque note est arrondie au pas le plus proche : un jeu très libre (rubato) donne des positions approximatives.
- La pédale, les nuances et les doigtés ne figurent pas dans ce type de vidéo.
- L'arrangement d'un morceau appartient à son auteur : la page produite est un outil de travail personnel, pas un contenu à republier.

## Références

- `references/format.md` — format de `song.config.json` et de `song.js`, modules de l'interface.
- `references/sans-macos.md` — produire `rows.bin` avec ffmpeg quand `swiftc` n'est pas disponible.
- `assets/template/samples/ATTRIBUTION.txt` — origine et licence des sons de piano.

---
name: video-to-piano-skill
description: Transforme une vidéo tutoriel de piano (Synthesia « barres qui tombent », ou clavier dessiné dont les touches se colorent, avec ou sans partition et vrai piano filmé), ou à défaut un enregistrement de piano seul (MP3, WAV, M4A, bande-son d'une vidéo sans clavier dessiné), en une page interactive pour apprendre le morceau — clavier qui montre les touches, notes séparées main droite / main gauche, mesure par mesure, lecture avec de vrais sons de piano, tempo réglable et boucle. À utiliser dès que l'utilisateur fournit une vidéo de piano (un fichier .mp4, .mov, .webm… ou une adresse YouTube) ou un enregistrement audio de piano seul (.mp3, .wav, .m4a) et veut apprendre à jouer le morceau, en extraire les notes, obtenir « la partition » ou savoir quelles touches appuyer, même s'il ne demande pas explicitement une page. Also use for "piano tutorial video to notes", "Synthesia video to sheet / keyboard view", "learn this piano song from a video", "piano mp3 to notes".
---

# Vidéo de piano → page d'apprentissage

Une vidéo tutoriel montre un clavier dont les touches s'allument. Ce skill lit ces touches image par image, en tire les notes, puis fabrique un dossier autonome contenant une page web : clavier, mesures découpées main droite / main gauche, lecteur avec sons de piano.

Le résultat s'ouvre par double-clic sur `index.html`, sans serveur ni connexion.

## Deux voies d'entrée

| | Voie image (étapes 0 à 3) | Voie audio (étape A) |
|---|---|---|
| Source | vidéo avec un clavier dessiné dont les touches se colorent | enregistrement de piano seul : MP3, WAV, M4A, bande-son d'une vidéo |
| Fiabilité | lecture exacte, contre-vérifiable par une seconde source | estimation par un modèle : environ 1 note sur 20 manquée, 1 sur 10 en trop |
| Mains | souvent données par la couleur | toujours déduites |
| Installation | aucune | environ 900 Mo, une fois, avec l'accord de l'utilisateur |

**Prendre la voie image chaque fois que la vidéo montre un clavier dessiné.** La voie audio sert quand il n'y en a pas : fichier son seul, vrai piano filmé, partition qui défile sans clavier. Les deux voies aboutissent au même fichier `work/events.json`, et le déroulé est commun à partir de l'étape 4.

La voie audio ne convient qu'au **piano seul**. S'il y a du chant, d'autres instruments, une voix qui commente ou un bruit de fond marqué, le modèle invente des notes sans rien signaler : le dire à l'utilisateur et ne pas produire de relevé. Écouter ou se renseigner avant (titre, description de la vidéo) ; en cas de doute, demander.

## Ce qu'il faut avant de commencer

- **macOS** avec les outils en ligne de commande Xcode (`swiftc`) et `python3`. La lecture de la vidéo passe par AVFoundation, donc aucun autre outil n'est requis pour un fichier local. Pour partir d'une adresse en ligne, il faut en plus `yt-dlp`. Sur un autre système, voir `references/sans-macos.md` (variante ffmpeg, non testée).
- **Voie image : une vidéo avec un clavier dessiné** dont les touches se colorent quand elles sont jouées, sur toute la largeur de l'image. C'est ce clavier que le skill lit. Un vrai piano filmé n'est jamais lu à l'image : sans clavier dessiné, passer par le son (voie audio) si c'est du piano seul, sinon le dire à l'utilisateur plutôt que de produire un relevé faux.
- **Voie audio : le modèle de transcription**, installé une fois dans `<skill>/.venv` (étape A). Le son est décodé par `afconvert`, fourni avec macOS ; ffmpeg n'est pas nécessaire.

Les vidéos varient beaucoup. Deux familles ont été rencontrées, et le déroulé couvre les deux :

| | Type « Synthesia » | Type « partition + clavier + vrai piano » |
|---|---|---|
| Ce qu'on voit | barres qui tombent sur un clavier en bas | partition en haut, petit clavier dessiné, mains filmées |
| Tempo | régulier (joué par un logiciel) | libre (joué par une personne) |
| Seconde source pour vérifier | les barres | un passage rejoué, la partition affichée |
| Contenu | le morceau, d'un bout à l'autre | souvent : interprétation, puis publicité, puis tutoriel lent |

## Organisation du dossier produit

Créer un dossier par morceau, à l'endroit choisi par l'utilisateur :

```
<morceau>/
  index.html, app/, samples/     copiés depuis assets/template/ (ne pas les modifier)
  song/song.config.json          réglages du morceau, écrits à la main (étapes 4 à 6)
  song/song.js, song/song.json   générés par build_song.py
  work/                          fichiers intermédiaires (garder events.json et la config ; le reste est jetable)
```

```bash
cp -R "<skill>/assets/template/." "<morceau>/" && mkdir -p "<morceau>/song" "<morceau>/work"
```

Dans tout ce qui suit, `<skill>` est le dossier de ce skill et les commandes se lancent depuis `<morceau>`. Chaque script affiche son mode d'emploi avec `-h`.

## Les étapes

### A. Voie audio : relever les notes à l'oreille (remplace les étapes 0 à 3)

**Installation, une seule fois.** Si `<skill>/.venv` n'existe pas, demander l'accord de l'utilisateur en disant ce qui sera installé : environ 900 Mo dans ce seul dossier (PyTorch, la bibliothèque `piano_transcription_inference` de ByteDance, et son modèle de 165 Mo téléchargé depuis zenodo.org), rien ailleurs sur la machine, supprimable en effaçant `.venv`. Puis :

```bash
python3 "<skill>/scripts/audio_to_events.py" --setup
```

**Récupérer le son**, si l'utilisateur donne une adresse :

```bash
sh "<skill>/scripts/fetch_audio.sh" "<url>" work
```

Le script prend la piste son seule, en M4A, et affiche le titre, la chaîne, la durée, puis le chemin du fichier. Un fichier local (MP3, WAV, M4A, AIFF, ou une vidéo MP4 / MOV avec sa bande-son) s'utilise tel quel.

**Transcrire** (environ 40 s pour 2 minutes de musique) :

```bash
python3 "<skill>/scripts/audio_to_events.py" "<fichier son>" work [--from <début_s> --to <fin_s>]
```

Le script écrit `work/events.json`, sans couleur, et `work/events.audio.json`, qui garde en plus la force de chaque note. Lire le résumé : les notes les plus fréquentes donnent la tonalité, les longs silences séparent les parties (ne garder que l'interprétation avec `--from` / `--to`).

Ce que vaut ce relevé, mesuré sur un morceau dont les 460 notes étaient connues par l'image (piano de synthèse, son propre) :

- **438 notes sur 460 retrouvées (95 %)**, 22 manquées, toutes dans le médium, de G#3 à G#4 (accompagnement, notes intérieures d'accords) ;
- **49 notes en trop sur 487 relevées (10 %)**, dont 29 sous C3, alors que le morceau n'en compte que 24 vraies à cette hauteur : le plus souvent une note fantôme à l'octave d'une note réellement jouée (32 des 49), ou une basse répétée qui n'a été jouée qu'une fois ;
- l'aigu est sûr : 131 notes sur 131 à partir de C5, une seule en trop ;
- les instants sont exacts à 8 ms près en médiane (20 ms pour 95 % des notes) ; les durées sont moins sûres (écart médian 0,3 s).

Ces chiffres valent pour un son propre. Un enregistrement réel (salle qui résonne, pédale appuyée, piano désaccordé, MP3 très compressé) n'a pas été mesuré et donnera sans doute moins bien.

La suite se fait avec ce que la voie audio n'a pas :

- **Aucune contre-vérification** (étape 3) : il n'existe pas de seconde source. Le dire tel quel. Si une partition est affichée ou fournie, s'en servir pour contrôler le dump mesure par mesure.
- **Pas de couleur** : à l'étape 5, les mains sont déduites avec `hands.split` et `hands.overrides`.
- **Nettoyer le dump** (étape 4) en connaissance de cause : une basse qui double à l'octave inférieure une note de l'accompagnement, ou qui se répète alors que le motif des autres mesures ne la répète pas, est probablement une note en trop. Ne supprimer une note de `work/events.json` que si le motif des mesures voisines le justifie, et garder le compte de ce qui a été retiré pour le rapport. Dans `work/events.audio.json`, les notes de force inférieure à 40 sont les plus douteuses, mais la force seule ne suffit pas à trier (essai : écarter les notes sous 40 enlève 12 fausses notes et 17 vraies).
- Le repère « vidéo m:ss » de la page est alors l'instant dans l'enregistrement.

Passer ensuite directement à l'étape 4.

### 0. Si l'utilisateur donne une adresse au lieu d'un fichier

```bash
sh "<skill>/scripts/fetch_video.sh" "<url>" work
```

Le script télécharge avec `yt-dlp` la piste image seule, en MP4 H.264, 720p au plus : la voie image ne lit pas le son, et cela évite d'avoir besoin de ffmpeg. Il affiche le titre, la chaîne et la durée, puis le chemin du fichier sur la dernière ligne. Le titre sert pour `meta.title`, et il dit souvent de quel type de vidéo il s'agit.

Si `yt-dlp` manque, demander à l'utilisateur avant de l'installer (`brew install yt-dlp`). Si le téléchargement échoue (vidéo privée, restriction d'âge ou de pays), le dire et demander le fichier.

### 1. Regarder la vidéo et repérer le clavier

```bash
swiftc -O "<skill>/scripts/pt_video.swift" -o work/pt_video
work/pt_video info "<video>"
work/pt_video frame "<video>" 0,10,30,60,120 work/f
```

Ouvrir les PNG produits (`work/f_10.png`…). Plusieurs instants d'un coup évitent de tomber sur un écran noir ou un titre, et montrent si la vidéo change de nature en cours de route. On cherche à savoir :

- **où est le clavier dessiné**, et s'il y en a un second (vrai piano filmé) ;
- **une image où aucune touche n'est enfoncée**, clavier entièrement visible ;
- **quelles parties compose la vidéo** : si une publicité ou un tutoriel lent suit l'interprétation, noter la plage de temps de l'interprétation complète. C'est elle qu'on relève ;
- **s'il y a une partition affichée** : elle servira à confirmer le rythme, les mains et les accords.

```bash
python3 "<skill>/scripts/calibrate.py" work/f_10.rgb <largeur> <hauteur>
```

Le script liste les claviers candidats et retient celui dont les touches noires sont les plus régulières, ce qui favorise un clavier dessiné face à un piano filmé. Confirmer sur l'image que c'est le bon ; sinon forcer avec `--band N`, ou limiter la zone avec `--ymin` / `--ymax`. Il affiche une ligne `rows=a,b,c`.

Un piano complet a 88 touches, de A0 à C8. Si le clavier affiché est plus court, l'octave est devinée : la confirmer (repère « C4 », partition affichée) et passer `--lowest-midi N` aux étapes 2 et 3 si elle est fausse.

Pour lire un détail de l'image (partition, repère d'octave, texte) :

```bash
work/pt_video crop "<video>" <temps_s> <x,y,largeur,hauteur> <zoom> work/zoom.png
```

### 2. Lire les touches allumées

```bash
work/pt_video rows "<video>" work <a,b,c> [<début_s> <fin_s>]
python3 "<skill>/scripts/detect_notes.py" work [--from <début_s> --to <fin_s>]
```

Donner la plage de temps de l'interprétation quand la vidéo contient autre chose : cela évite un fichier `rows.bin` énorme et des notes parasites. Sans plage, le résumé signale les longs silences, qui marquent souvent les frontières entre parties.

L'image de référence (clavier au repos) est choisie automatiquement ; `--ref-frame` permet de l'imposer.

Lire le résumé affiché :

- **Les couleurs.** Deux couleurs qui se partagent le clavier, l'une dans le grave et l'autre dans l'aigu, avec des nombres de notes comparables, signifient que la vidéo colore chaque main : c'est la meilleure source pour répartir les mains (étape 5). Mais une couleur peut vouloir dire autre chose : une piste, ou seulement la fondamentale de la basse. Regarder quelques images avant de conclure.
- **Les notes les plus fréquentes** donnent la tonalité. Ne pas se fier à un texte « C major » affiché dans la vidéo : c'est souvent une étiquette par défaut.

### 3. Contre-vérifier avec une seconde source

Un relevé qui n'a été lu que d'une seule façon peut être faux sans que rien ne le montre. Choisir la seconde source selon la vidéo :

**Barres qui tombent** :

```bash
python3 "<skill>/scripts/verify_notes.py" work [--from … --to …]
```

Quelques écarts isolés sont normaux (note très courte, touche au bord de l'image). Les morceaux de barres de notes tenues, coupées à l'image par un halo ou un reflet, sont écartés et simplement comptés. Des dizaines d'écarts signalent un mauvais repérage du clavier. Deux notes voisines d'un demi-ton jouées ensemble ne peuvent pas être confirmées par cette méthode. Si le script annonce que la vidéo n'a pas de barres, passer à l'une des deux autres sources.

**Passage rejoué** (tutoriel lent, mains ensemble, après l'interprétation) : relever toute la vidéo dans un second dossier de travail, puis comparer les deux plages.

```bash
python3 "<skill>/scripts/compare_passages.py" work/events.all.json <début1-fin1> <début2-fin2>
```

Seul l'ordre des notes est comparé, ce qui tolère un passage plus lent. Examiner chaque différence listée.

**Partition affichée** : comparer mesure par mesure le dump de l'étape 4 avec la partition agrandie par `pt_video crop`.

Garder le résultat, avec ses limites, pour le rapport final. S'il n'existe aucune seconde source, le dire. C'est toujours le cas par la voie audio.

### 4. Caler la grille (tempo et mesures)

C'est l'étape qui demande le plus de jugement, et celle où une erreur passe inaperçue.

```bash
python3 "<skill>/scripts/timing.py" work/events.json [--all]
```

Le script cherche un pas régulier. Deux cas :

#### Tempo régulier (des pas candidats sont listés)

- **Le pas** (`grid.step`) : la plus petite subdivision régulière. Prendre le candidat dont l'erreur est nettement la plus basse. Attention aux triolets : si le meilleur pas vaut un tiers d'un autre candidat, la musique mêle croches et triolets, et il faut ce petit pas avec 6 pas par temps. Choisir des doubles croches « par habitude » déplace alors les notes de mélodie sans que rien ne le signale.
- **Le nombre de pas par mesure** (`meta.stepsPerBar`) et la mesure (`meta.timeSig`) : pas × pas par temps × temps par mesure doit égaler la durée d'une mesure, qu'on lit dans l'écart entre les notes graves qui reviennent régulièrement. Exemples : 16 en 4/4 binaire, 24 en 4/4 avec triolets, 12 en 3/4 binaire, 12 en 6/8.
- **L'ancre** (`grid.anchorTime`, `grid.anchorBar`) : l'instant d'un premier temps net, en général une basse seule au début d'un motif régulier, et le numéro de cette mesure. Une introduction jouée librement précède souvent ce point : lui donner les mesures 1 à n et ancrer sur la première mesure régulière.

```json
"grid": { "anchorTime": 11.915, "anchorBar": 4, "step": 0.137 }
```

#### Tempo libre (« Aucun pas régulier trouvé »)

Un pianiste presse et retient : aucune grille constante ne tient. On donne alors le **premier temps de chaque mesure**, et chaque note est placée proportionnellement à l'intérieur de sa mesure.

- Partir d'une proposition, puis la corriger :

  ```bash
  python3 "<skill>/scripts/suggest_downbeats.py" work/events.json --bar <durée d'une mesure en s> [--color <couleur de la main gauche>]
  ```

  Le script suit les basses de mesure en mesure. Lui donner la durée d'une mesure avec `--bar` : sans elle il la devine, souvent d'un facteur deux. Quand le tempo varie peu, il retrouve la plupart des mesures (29 sur 32 lors d'un essai) ; sur un rubato marqué, à peine la moitié. Les lignes marquées « ? » et les passages libres (introduction, cadence, point d'orgue, ralenti) sont à reprendre à la main.
- Pour contrôler ou corriger : `timing.py --all` liste toutes les attaques. Un premier temps, c'est une basse qui revient à intervalle à peu près constant, un changement d'accord. La partition affichée, quand il y en a une, dit ce qui tombe sur le premier temps de chaque mesure.
- `times` contient un instant par mesure, plus l'instant de fin de la dernière.
- `snap` limite les positions possibles : avec 16 pas par mesure, `"snap": 2` n'utilise que les croches. Sur un jeu humain, une grille trop fine place les notes au hasard ; prendre la plus petite valeur réellement écrite dans le morceau.
- Une mesure qui contient exactement autant d'attaques que de cases est rangée dans l'ordre, une note par case.
- Les attaques très rapprochées sont regroupées en un accord, accords roulés compris (`chordWindow` : écart maximal entre deux attaques successives ; `chordSpan` : étalement total maximal).
- `place` impose la position d'une attaque quand la proportion ne suffit pas (point d'orgue, ralenti, appoggiature).

```json
"grid": { "downbeats": { "first": 2, "times": [12.50, 14.77, 16.90, 18.87] }, "snap": 2,
          "place": [[73.93, 31, 8]] }
```

#### Dans les deux cas

Écrire `song/song.config.json` (format complet dans `references/format.md`), puis :

```bash
python3 "<skill>/scripts/build_song.py" work/events.json song/song.config.json song --dump
```

Contrôler :

- l'**écart moyen à la grille** : viser moins de 0,10 ; au-delà de 0,15 le calage est à revoir ;
- la liste des **attaques les plus éloignées de la grille** : chacune est une note peut-être mal placée ;
- le **dump** : les basses tombent sur le pas 0 des mesures, les motifs répétés occupent les mêmes pas d'une mesure à l'autre.

Corriger la config et relancer jusqu'à ce que ces trois contrôles soient bons.

### 5. Répartir les mains

Dans `hands`, par ordre de priorité :

1. `byColor` — `{"green": "R", "blue": "L"}` — seulement si la vidéo colore réellement chaque main (étape 2). Sans objet par la voie audio.
2. `split` — numéro MIDI sous lequel une note va à la main gauche (60 = do central). Choisir la valeur qui sépare le mieux l'accompagnement de la mélodie d'après le dump.
3. `overrides` — `[[mesure, pas, midi, "L"]]` pour les notes de la zone médiane mal classées.

Indices à utiliser, du plus sûr au moins sûr : un passage « main gauche seule » ou « main droite seule » dans la vidéo ; la partition affichée (portée du haut, portée du bas) ; les mains filmées ; à défaut le critère physique : une main couvre à peu près une octave, et une note isolée loin de la mélodie appartient à l'accompagnement.

Dire à l'utilisateur sur quoi repose la répartition.

### 6. Sections et accords (recommandé)

À partir du dump, repérer les passages qui se répètent et nommer les sections (`sections` : nom, première et dernière mesure). Elles servent à la boucle de travail et à la barre de progression ; sans elles, le morceau est découpé en blocs de 8 mesures. Les accords par mesure (`chords`) sont facultatifs : ne les indiquer que s'ils sont clairs, ou repris de la partition affichée. Relancer `build_song.py` après chaque modification.

### 7. Vérifier la page et livrer

Ouvrir `index.html` dans un navigateur après la dernière génération et vérifier : le titre s'affiche, le clavier couvre toutes les notes, la lecture avance, la pastille indique « Salamander Grand Piano ». Certains aperçus intégrés ne chargent pas les scripts d'un fichier local ; dans ce cas servir le dossier avec `python3 -m http.server`.

Supprimer de `work/` les fichiers volumineux devenus inutiles (`rows.bin`, images), en gardant `events.json`.

Dire à l'utilisateur, sans enjoliver :

- le nombre de notes et de mesures, la tonalité, le tempo (et s'il est libre) ;
- quelle seconde source a servi à la contre-vérification, et son résultat ;
- ce qui est déduit et non lu dans la vidéo : mains, sections, accords, positions imposées ;
- ce qui n'a pas été vérifié (par la voie image, l'oreille : le son de la vidéo n'est pas analysé).

**Par la voie audio, dire en plus, en tête du rapport** : que les notes ont été relevées à l'oreille par un modèle et non lues ; qu'aucune seconde source ne les confirme ; qu'il faut s'attendre à environ une note manquée sur vingt et une note en trop sur dix, surtout dans les accords et le grave, la mélodie aiguë étant la partie la plus sûre ; que les mains sont entièrement déduites ; combien de notes ont été retirées à la main, et pourquoi. Conseiller de se fier à son oreille en comparant la lecture de la page à l'enregistrement, et de signaler ce qui sonne faux. Mettre aussi cette réserve dans `meta.subtitle` (par exemple « relevé à l'oreille, non contre-vérifié »), pour qu'elle reste visible sur la page.

Si l'utilisateur veut apprendre le morceau, proposer un guide de travail adapté à son niveau (ordre des sections, passages difficiles, doigtés proposés). Ne pas simplifier la musique sans qu'il le demande.

## Limites à connaître

- Voie image : le relevé vient de l'image seule. La bande-son n'est pas écoutée, et les deux voies ne sont pas croisées.
- Voie audio : piano seul uniquement. Le relevé est une estimation, avec des erreurs dans les accords et le grave (chiffres à l'étape A), sans couleur pour les mains ni seconde source pour vérifier. Mesurée sur un seul morceau, au son de synthèse.
- Chaque note est arrondie à la case la plus proche. À tempo libre, les repères « vidéo m:ss » sont exacts par mesure, mais la position à l'intérieur d'une mesure reste une estimation.
- Les accords arpégés, les appoggiatures et les points d'orgue demandent une décision à la main (`grid.place`).
- La pédale, les nuances et les doigtés ne figurent pas dans ce type de vidéo.
- L'arrangement d'un morceau appartient à son auteur : la page produite est un outil de travail personnel, pas un contenu à republier.

## Références

- `references/format.md` — format de `song.config.json` et de `song.js`, modules de l'interface.
- `references/sans-macos.md` — produire les fichiers avec ffmpeg quand `swiftc` n'est pas disponible.
- Modèle de la voie audio : Kong et al., « High-resolution Piano Transcription with Pedals by Regressing Onset and Offset Times » (ByteDance, 2021), bibliothèque `piano_transcription_inference`, licence MIT.
- `assets/template/samples/ATTRIBUTION.txt` — origine et licence des sons de piano.

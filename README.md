# video-to-piano-skill

Un skill pour [Claude Code](https://claude.com/claude-code) qui transforme une vidéo tutoriel de piano (type Synthesia, « barres qui tombent ») en une page interactive pour apprendre le morceau. À défaut de vidéo lisible, il peut partir d'un enregistrement de piano seul (MP3, WAV, M4A), avec un résultat moins sûr.

La page produite montre :

- un clavier où s'allument les touches à jouer, main droite et main gauche en deux couleurs ;
- le morceau mesure par mesure, une ligne par main ;
- un lecteur avec de vrais sons de piano, tempo réglable, boucle sur une mesure ou une section ;
- une barre de progression par section.

Elle s'ouvre par double-clic, sans serveur ni connexion.

## Installation

```bash
git clone https://github.com/emieuxcharles/video-to-piano-skill ~/.claude/skills/video-to-piano-skill
```

Ouvrir ensuite une nouvelle session Claude Code, donner une vidéo (fichier ou adresse YouTube) et demander par exemple : « aide-moi à apprendre ce morceau au piano ».

## Prérequis

- macOS avec `swiftc` (outils en ligne de commande Xcode) et `python3`.
- Facultatif : [yt-dlp](https://github.com/yt-dlp/yt-dlp) (`brew install yt-dlp`) pour donner une adresse YouTube au lieu d'un fichier. Vérifiez que les conditions du site et les droits sur la vidéo vous le permettent.
- Une vidéo montrant un clavier dessiné, sur toute la largeur de l'image, dont les touches se colorent quand elles sont jouées.
- Pour partir du son à la place (voie audio) : un enregistrement de piano seul, et environ 900 Mo pour le modèle de transcription, installé à la demande dans le dossier `.venv` du skill par `python3 scripts/audio_to_events.py --setup` (PyTorch et `piano_transcription_inference` depuis PyPI, modèle depuis zenodo.org). Testé avec le `python3` 3.9 de macOS sur Apple Silicon.

Une variante ffmpeg pour les autres systèmes est décrite dans `references/sans-macos.md` ; elle n'a pas été testée.

## Comment ça marche

0. `scripts/fetch_video.sh` télécharge la vidéo si on donne une adresse.
1. `scripts/pt_video.swift` lit la vidéo et garde trois lignes de pixels par image.
2. `scripts/calibrate.py` repère le clavier ; `scripts/detect_notes.py` relève les touches allumées.
3. `scripts/verify_notes.py` recoupe ce relevé avec les barres qui tombent ; `scripts/compare_passages.py` le fait avec un passage rejoué quand il n'y a pas de barres.
4. `scripts/timing.py` aide à trouver le tempo, `scripts/suggest_downbeats.py` propose les premiers temps à tempo libre ; `scripts/build_song.py` cale les notes sur les mesures, à tempo régulier ou libre, et répartit les mains.
5. L'interface de `assets/template/` est copiée dans le dossier du morceau.

Voie audio : `scripts/fetch_audio.sh` télécharge le son seul, `scripts/audio_to_events.py` le transcrit et remplace les étapes 0 à 3 ; la suite est la même.

Le déroulé complet, avec les points qui demandent du jugement, est dans [SKILL.md](SKILL.md).

## Limites

- Par l'image, le relevé vient de l'image seule ; la bande-son n'est pas analysée.
- Par le son, le relevé est une estimation : sur un morceau de 460 notes connues, 95 % des notes retrouvées et 10 % de notes en trop, surtout dans le grave. Piano seul uniquement (ni chant ni autres instruments), mains déduites, aucune contre-vérification possible. Mesuré sur un seul morceau au son de synthèse.
- La répartition des mains est une déduction quand la vidéo ne colore pas chaque main.
- Mis au point sur trois vidéos : deux de type Synthesia (tempo régulier, tempo libre), une avec partition, clavier dessiné et vrai piano filmé.
- À tempo libre, le découpage en mesures demande un relevé en partie manuel.

## Crédits

Sons de piano : Salamander Grand Piano V3 par Alexander Holm, licence CC BY 3.0 (voir `assets/template/samples/ATTRIBUTION.txt`).

Transcription audio : modèle de Qiuqiang Kong et al. (ByteDance), « High-resolution Piano Transcription with Pedals by Regressing Onset and Offset Times », bibliothèque [piano_transcription_inference](https://github.com/qiuqiangkong/piano_transcription_inference), licence MIT. Il n'est pas distribué avec ce skill.

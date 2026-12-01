# video-to-piano-skill

Un skill pour [Claude Code](https://claude.com/claude-code) qui transforme une vidéo tutoriel de piano (type Synthesia, « barres qui tombent ») en une page interactive pour apprendre le morceau.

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

Ouvrir ensuite une nouvelle session Claude Code, donner une vidéo et demander par exemple : « aide-moi à apprendre ce morceau au piano ».

## Prérequis

- macOS avec `swiftc` (outils en ligne de commande Xcode) et `python3`. Aucune autre dépendance.
- Une vidéo où le clavier est visible en bas de l'image et où les touches se colorent quand elles sont jouées.

Une variante ffmpeg pour les autres systèmes est décrite dans `references/sans-macos.md` ; elle n'a pas été testée.

## Comment ça marche

1. `scripts/pt_video.swift` lit la vidéo et garde trois lignes de pixels par image.
2. `scripts/calibrate.py` repère le clavier ; `scripts/detect_notes.py` relève les touches allumées.
3. `scripts/verify_notes.py` recoupe ce relevé avec les barres qui tombent.
4. `scripts/timing.py` aide à trouver le tempo ; `scripts/build_song.py` cale les notes sur les mesures et répartit les mains.
5. L'interface de `assets/template/` est copiée dans le dossier du morceau.

Le déroulé complet, avec les points qui demandent du jugement, est dans [SKILL.md](SKILL.md).

## Limites

- Le relevé vient de l'image seule ; la bande-son n'est pas analysée.
- La répartition des mains est une déduction quand la vidéo ne colore pas chaque main.
- Mis au point sur une seule vidéo pour l'instant.

## Crédits

Sons de piano : Salamander Grand Piano V3 par Alexander Holm, licence CC BY 3.0 (voir `assets/template/samples/ATTRIBUTION.txt`).

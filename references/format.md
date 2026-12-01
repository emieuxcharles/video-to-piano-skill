# Formats de données et modules de l'interface

## `song/song.config.json` — réglages du morceau (écrit à la main)

```json
{
  "meta": {
    "title": "Titre affiché",
    "key": "sol♯ mineur",
    "subtitle": "d'après le tutoriel vidéo",
    "timeSig": [4, 4],
    "stepsPerBar": 16,
    "startBar": 4,
    "video": "nom-du-fichier.mp4"
  },
  "grid": { "anchorTime": 11.915, "anchorBar": 4, "step": 0.2055 },
  "hands": {
    "split": 61,
    "byColor": { "green": "R", "blue": "L" },
    "overrides": [[4, 12, 64, "L"]]
  },
  "sections": [{ "name": "Couplet", "from": 4, "to": 17 }],
  "chords": { "4": "G♯m", "5": "G♯m/F♯" }
}
```

| Champ | Rôle |
|---|---|
| `meta.stepsPerBar` | Nombre de pas par mesure. Doit être un multiple du nombre de temps (`timeSig[0]`). |
| `meta.startBar` | Mesure affichée à l'ouverture (utile pour passer une introduction libre). |
| `grid.anchorTime` | Instant, en secondes, du premier temps de la mesure `anchorBar`. |
| `grid.step` | Durée d'un pas en secondes. Peut être remplacé par `bpmHint` (tempo approximatif à la noire) : le pas est alors ajusté à ±5 %. |
| `grid.downbeats` | Tempo libre, à la place de `anchorTime` / `step` : `{"first": n, "times": [...]}`. `times` donne le premier temps de chaque mesure à partir de la mesure `first`, plus la fin de la dernière. Les mesures avant `first` sont extrapolées. |
| `grid.snap` | N'utiliser qu'un pas sur N (2 avec 16 pas par mesure = croches seulement). Défaut 1. |
| `grid.chordWindow` | Écart maximal, en secondes, entre deux attaques successives d'un même accord (accord roulé compris). Défaut 0 à tempo régulier, 0,06 à tempo libre. |
| `grid.chordSpan` | Étalement total maximal d'un accord, en secondes. Défaut 0,4. |
| `grid.place` | `[[instant_s, mesure, pas]]` : position imposée pour les attaques à cet instant (±0,05 s). Le pas compte à partir de 0. |
| `hands.split` | Numéro MIDI sous lequel une note va à la main gauche (60 = do central). |
| `hands.byColor` | Main selon la couleur détectée. Noms possibles : red, orange, yellow, green, cyan, blue, purple, pink. |
| `hands.overrides` | `[mesure, pas, midi, "L" ou "R"]`. Priorité sur tout le reste. Le pas compte à partir de 0. |
| `sections`, `chords` | Facultatifs. Sans sections, découpage automatique par 8 mesures. |

## `work/events.json` — notes détectées (généré)

`[[début_s, durée_s, midi, couleur], ...]` trié par instant. Par la voie audio (`audio_to_events.py`), la couleur est une chaîne vide, et `work/events.audio.json` contient les mêmes notes avec leur force (1 à 127) à la place. C'est le relevé brut, avant tout calage : le conserver permet de refaire les étapes 4 à 6 sans relire la vidéo.

## `song/song.js` — données lues par la page (généré)

```js
window.PT_SONG = {
  meta: { title, key, subtitle, timeSig, stepsPerBar, bpm, startBar,
          source: { video, bar1Start, barDuration } },
  sections: [{ name, from, to }],
  chords: { "4": "G♯m" },
  notes: [[mesure, pas, midi, durée_en_pas, "R" | "L"], ...]
}
```

`bpm` est calculé à partir du pas (ou de la durée médiane d'une mesure à tempo libre). `source` sert à afficher le repère « vidéo m:ss » de chaque mesure ; à tempo libre il contient aussi `barTimes`, un instant par mesure.

## Interface (`assets/template/`)

Scripts classiques accrochés à l'objet global `PT`, sans modules ES ni `fetch`, pour que la page s'ouvre par double-clic.
Les modules ne s'appellent pas entre eux : `main.js` écoute le lecteur et met à jour les vues.

| Fichier | Rôle | S'utilise ainsi |
|---|---|---|
| `app/core.js` | Modèle du morceau, noms de notes, bus d'événements. Aucun DOM. | `PT.loadSong(raw)` |
| `app/player.js` | Position, lecture, tempo, boucle. Aucun DOM, aucun son. | `PT.Player(model)` ; émet `step`, `pos`, `state` |
| `app/audio.js` | Échantillons de piano, synthèse en secours. | `PT.Audio.play(midi, secondes, vélocité)` |
| `app/keyboard.js` | Clavier SVG. | `PT.Keyboard(svg, {lo, hi}).show(attaquées, tenues)` |
| `app/score.js` | Mesures en cases, curseur de lecture. | `PT.Score(el, model, {onSelect})` |
| `app/progress.js` | Bande de progression par section. | `PT.Progress(el, model, {onSeek})` |
| `app/main.js` | Assemble le tout et branche les commandes. | — |
| `app/styles.css` | Thème ; couleurs en variables en tête de fichier. | — |
| `samples/salamander.js` | 30 enregistrements de piano en base64. | `window.PT_SAMPLES` |

Pour changer de banque de sons : `python3 scripts/bundle_samples.py <dossier de MP3> <sortie.js> "<nom>"`,
avec des fichiers nommés `A0.mp3`, `Ds1.mp3` (« s » pour dièse), puis adapter la balise `<script>` dans `index.html`.

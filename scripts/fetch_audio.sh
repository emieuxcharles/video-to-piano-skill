#!/bin/sh
# fetch_audio.sh — télécharge le son seul d'une vidéo en ligne (YouTube, etc.) avec yt-dlp, pour la voie audio.
#
# Usage : sh fetch_audio.sh <url> <dossier de destination>
#
# On prend la piste son en M4A (AAC) : macOS la décode sans ffmpeg (afconvert), contrairement au WebM / Opus.
# Affiche le titre, la chaîne, la durée, puis le chemin du fichier téléchargé sur la dernière ligne.
set -e
if [ $# -lt 2 ]; then echo "usage: sh fetch_audio.sh <url> <dossier>" >&2; exit 2; fi
if ! command -v yt-dlp >/dev/null 2>&1; then
  echo "yt-dlp n'est pas installé. Avec l'accord de l'utilisateur : brew install yt-dlp" >&2; exit 3
fi
mkdir -p "$2"
yt-dlp --no-playlist --no-warnings --restrict-filenames \
  -f "ba[ext=m4a][protocol=https]/ba[ext=m4a]/b[ext=mp4]" \
  -o "$2/%(title).70s-%(id)s.%(ext)s" \
  --print "titre  : %(title)s" --print "chaîne : %(channel)s" --print "durée  : %(duration_string)s" \
  --print after_move:filepath --no-simulate "$1"

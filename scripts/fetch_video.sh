#!/bin/sh
# fetch_video.sh — télécharge l'image d'une vidéo en ligne (YouTube, etc.) avec yt-dlp.
#
# Usage : sh fetch_video.sh <url> <dossier de destination>
#
# Le skill ne lit que l'image : on prend donc la piste vidéo seule, en MP4 H.264 (lisible par macOS),
# 720p au plus. Cela évite d'avoir besoin de ffmpeg, que yt-dlp réclame seulement pour fusionner image et son.
# Affiche le titre, la chaîne, la durée, puis le chemin du fichier téléchargé sur la dernière ligne.
set -e
if [ $# -lt 2 ]; then echo "usage: sh fetch_video.sh <url> <dossier>" >&2; exit 2; fi
if ! command -v yt-dlp >/dev/null 2>&1; then
  echo "yt-dlp n'est pas installé. Avec l'accord de l'utilisateur : brew install yt-dlp" >&2; exit 3
fi
mkdir -p "$2"
yt-dlp --no-playlist --no-warnings --restrict-filenames \
  -f "bv[vcodec^=avc1][protocol=https][height<=720]/bv[vcodec^=avc1][height<=720]/b[vcodec^=avc1][height<=720]/b[ext=mp4]" \
  -o "$2/%(title).70s-%(id)s.%(ext)s" \
  --print "titre  : %(title)s" --print "chaîne : %(channel)s" --print "durée  : %(duration_string)s" \
  --print after_move:filepath --no-simulate "$1"

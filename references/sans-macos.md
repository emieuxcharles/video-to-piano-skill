# Sans macOS : produire les fichiers avec ffmpeg

**Non testé.** Le skill a été mis au point avec `pt_video.swift` (AVFoundation). Ce qui suit décrit comment obtenir
les mêmes fichiers avec ffmpeg ; vérifier chaque sortie avant de s'y fier, et prévenir l'utilisateur.

Les scripts Python attendent dans `work/` :

- `f_<temps>.rgb` : une image complète, pixels RGB bruts (3 octets par pixel, ligne par ligne).
- `rows.bin` : pour chaque image de la vidéo, trois lignes de pixels RGB bruts, dans l'ordre `a,b,c` donné par `calibrate.py`.
- `times.txt` : première ligne `# <largeur> <hauteur> a,b,c`, puis un horodatage en secondes par image.

## Image de référence

```bash
ffmpeg -ss 10 -i "<video>" -frames:v 1 work/f_10.png
ffmpeg -ss 10 -i "<video>" -frames:v 1 -f rawvideo -pix_fmt rgb24 work/f_10.rgb
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate -of csv=p=0 "<video>"
```

## Lignes de pixels

Remplacer `A`, `B`, `C` par les trois lignes :

```bash
ffmpeg -i "<video>" -filter_complex "[0:v]split=3[x][y][z];[x]crop=iw:1:0:A[a];[y]crop=iw:1:0:B[b];[z]crop=iw:1:0:C[c];[a][b][c]vstack=3" -f rawvideo -pix_fmt rgb24 work/rows.bin
```

## Horodatages

Pour une vidéo à cadence constante, l'image `i` est à `i / images_par_seconde` :

```bash
python3 -c "import os;W,H,fps=<largeur>,<hauteur>,<fps>;n=os.path.getsize('work/rows.bin')//(W*9);open('work/times.txt','w').write('# %d %d A,B,C\n'%(W,H)+''.join('%f\n'%(i/fps) for i in range(n)))"
```

Pour une cadence variable, extraire les horodatages réels avec `ffprobe -show_entries frame=pts_time`.

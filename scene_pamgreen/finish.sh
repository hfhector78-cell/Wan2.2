#!/usr/bin/env bash
# Nachbearbeitung: 3 Wan-Shots verbinden, Titelkarte aus dem Original anhängen, Ton aus dem Original.
# Aufruf: ./finish.sh [shot1.mp4 shot2.mp4 shot3.mp4] [ausgabe.mp4]
# Standard: out/shot{1,2,3}.mp4 -> out/pamgreen_golden_drop_final.mp4
set -euo pipefail
cd "$(dirname "$0")"
S1=${1:-out/shot1.mp4}; S2=${2:-out/shot2.mp4}; S3=${3:-out/shot3.mp4}
OUT=${4:-out/pamgreen_golden_drop_final.mp4}
REF=reference.mp4
TAIL_START=6.0   # Sekunde im Original, ab der die Titelkarte erscheint
XF=0.35          # Überblendung zwischen den Shots (s)
XT=0.5           # Überblendung in die Titelkarte (s)
W=1080; H=1920; FPS=30

dur() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }
D1=$(dur "$S1"); D2=$(dur "$S2"); D3=$(dur "$S3")
TAILD=$(awk -v s="$TAIL_START" -v d="$(dur $REF)" 'BEGIN{print d-s}')

# Offsets der xfade-Übergänge
O1=$(awk -v a="$D1" -v x="$XF" 'BEGIN{print a-x}')
O2=$(awk -v a="$D1" -v b="$D2" -v x="$XF" 'BEGIN{print a+b-2*x}')
O3=$(awk -v a="$D1" -v b="$D2" -v c="$D3" -v x="$XF" -v t="$XT" 'BEGIN{print a+b+c-2*x-t}')
TOTAL=$(awk -v o="$O3" -v t="$TAILD" 'BEGIN{print o+t}')

norm="scale=${W}:${H}:flags=lanczos,setsar=1,fps=${FPS},format=yuv420p"
mkdir -p "$(dirname "$OUT")"
ffmpeg -y -hide_banner -loglevel error \
  -i "$S1" -i "$S2" -i "$S3" -ss "$TAIL_START" -i "$REF" -i "$REF" \
  -filter_complex "
    [0:v]${norm}[a];[1:v]${norm}[b];[2:v]${norm}[c];[3:v]${norm}[t];
    [a][b]xfade=transition=fade:duration=${XF}:offset=${O1}[ab];
    [ab][c]xfade=transition=fade:duration=${XF}:offset=${O2}[abc];
    [abc][t]xfade=transition=fade:duration=${XT}:offset=${O3}[v];
    [4:a]aresample=44100,apad,atrim=0:${TOTAL}[a]" \
  -map "[v]" -map "[a]" -t "$TOTAL" \
  -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "Fertig: $OUT ($(dur "$OUT") s)"

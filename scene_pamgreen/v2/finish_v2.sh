#!/usr/bin/env bash
# Setzt v2 zusammen: shot1 (Wan-Clip) + shot2/shot3 (prozedural, mit SFX) + Titelkarte aus dem Original.
set -euo pipefail
cd "$(dirname "$0")"
O=out; REF=../reference.mp4; XF=0.35; XT=0.5; TAIL_START=6.0
for s in shot2 shot3; do
  ffmpeg -y -v error -i $O/${s}_silent.mp4 -i $O/${s}_sfx.wav -c:v copy -c:a aac -b:a 192k -shortest $O/$s.mp4
done
dur() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }
D1=$(dur $O/shot1.mp4); D2=$(dur $O/shot2.mp4); D3=$(dur $O/shot3.mp4)
TAILD=$(awk -v d="$(dur $REF)" -v s=$TAIL_START 'BEGIN{print d-s}')
O1=$(awk -v a=$D1 -v x=$XF 'BEGIN{print a-x}')
O2=$(awk -v a=$D1 -v b=$D2 -v x=$XF 'BEGIN{print a+b-2*x}')
O3=$(awk -v a=$D1 -v b=$D2 -v c=$D3 -v x=$XF -v t=$XT 'BEGIN{print a+b+c-2*x-t}')
norm="scale=1080:1920:flags=lanczos,setsar=1,fps=30,format=yuv420p"
an="aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo"
ffmpeg -y -hide_banner -loglevel error \
  -i $O/shot1.mp4 -i $O/shot2.mp4 -i $O/shot3.mp4 -ss $TAIL_START -i $REF \
  -filter_complex "
   [0:v]${norm}[v0];[1:v]${norm}[v1];[2:v]${norm}[v2];[3:v]${norm}[v3];
   [v0][v1]xfade=transition=fade:duration=$XF:offset=$O1[x1];
   [x1][v2]xfade=transition=fade:duration=$XF:offset=$O2[x2];
   [x2][v3]xfade=transition=fade:duration=$XT:offset=$O3[v];
   [0:a]${an}[a0];[1:a]${an}[a1];[2:a]${an}[a2];[3:a]${an}[a3];
   [a0][a1]acrossfade=d=$XF[b1];[b1][a2]acrossfade=d=$XF[b2];[b2][a3]acrossfade=d=$XT[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart $O/pamgreen_golden_drop_v2_final.mp4
echo "Fertig: $O/pamgreen_golden_drop_v2_final.mp4 ($(dur $O/pamgreen_golden_drop_v2_final.mp4) s)"

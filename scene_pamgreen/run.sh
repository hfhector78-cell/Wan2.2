#!/usr/bin/env bash
# Auf einer GPU-Maschine (>=80 GB für A14B einzeln, sonst --offload_model True --convert_model_dtype) im Wan2.2-Root ausführen.
# Vorher: pip install -r requirements.txt ; huggingface-cli download Wan-AI/Wan2.2-I2V-A14B --local-dir ./Wan2.2-I2V-A14B
set -e
CK=./Wan2.2-I2V-A14B
STYLE="flat 2D cartoon, thick black ink outlines, cel shading, warm cream paper background, limited palette of cream, olive green, mustard gold, dark brown; consistent character design, no camera shake, clean static background"
NEG="photorealistic, 3D render, extra fingers, deformed hands, face morphing, changing outfit, changing logo, text, letters, watermark, blur, flicker, camera movement, zoom"
mkdir -p out
gen() { # $1=bild $2=prompt $3=ausgabe
  python generate.py --task i2v-A14B --size 720*1280 --ckpt_dir $CK \
    --offload_model True --convert_model_dtype \
    --image "$1" --prompt "$2, $STYLE" --sample_steps 40 --base_seed 2027 \
    --save_file "$3"
}
gen scene_pamgreen/shot1_start.png "The girl with long brown hair, round glasses and a beige GKC hoodie grins, raises an eyebrow and tosses three small shiny golden seeds high from her open palm, sparkles, subtle hair sway" out/shot1.mp4
gen scene_pamgreen/shot2_start.png "Three golden seeds fall in a smooth arc into the three holes of the grey AIRONIX grow box, gold sparkles on landing, the girl watches with a proud smirk" out/shot2.mp4
gen scene_pamgreen/shot3_start.png "Three small green seedlings sprout from the Aironix box one after another, golden sparkles, the girl laughs happily and gestures toward the box" out/shot3.mp4
printf "file 'out/shot1.mp4'\nfile 'out/shot2.mp4'\nfile 'out/shot3.mp4'\n" > out/list.txt
ffmpeg -y -f concat -safe 0 -i out/list.txt -c copy out/pamgreen_golden_drop_raw.mp4

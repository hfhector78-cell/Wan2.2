#!/usr/bin/env bash
# Auf GPU-Maschine im Wan2.2-Root: bash scene_pamgreen/v2/run_v2.sh
set -euo pipefail
CK=${CK:-./Wan2.2-I2V-A14B}
STYLE="2D hand-drawn cartoon animation, thick black ink outlines, cel shading, snappy animation on twos, strong squash and stretch, anticipation and overshoot, smear frames, exaggerated expressive poses, cream paper background, static camera, consistent character design"
D=scene_pamgreen/v2; O=$D/out; mkdir -p $O
SEED=${SEED:-2027}
gen() { python generate.py --task i2v-A14B --size 720*1280 --ckpt_dir $CK --offload_model True --convert_model_dtype \
  --image "$1" --prompt "$2, $STYLE" --sample_steps 40 --base_seed $SEED --save_file "$3"; }
lastframe() { ffmpeg -y -v error -sseof -0.1 -i "$1" -frames:v 1 -update 1 "$2"; }

gen $D/hero_pose.png "Cool and smug, she juggles three golden seeds above her open palm with a lazy grin. One seed bonks off her glasses with a cartoon boing, her eyes cross for a split second, she recovers instantly, catches the seed in her hoodie pocket and raises one eyebrow at the viewer" $O/shot1.mp4
lastframe $O/shot1.mp4 $O/s1_last.png
gen $O/s1_last.png "She winds up with exaggerated anticipation and throws all three seeds backwards over her shoulder without looking, big comic arc with speed lines, plink plink plink into the three holes of the grey AIRONIX grow box on the right, she throws both fists in the air laughing with a bouncy victory hop" $O/shot2.mp4
lastframe $O/shot2.mp4 $O/s2_last.png
gen $O/s2_last.png "Two seedlings pop out of the Aironix box with a boing and golden sparkles, the third hole stays empty, she crouches, squints and taps the box, then the third seedling shoots up and bonks her on the nose, she falls back on her butt then bursts out laughing with a thumbs up" $O/shot3.mp4
./scene_pamgreen/finish.sh $O/shot1.mp4 $O/shot2.mp4 $O/shot3.mp4 $O/pamgreen_golden_drop_v2_final.mp4

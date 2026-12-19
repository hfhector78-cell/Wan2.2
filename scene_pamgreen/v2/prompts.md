# "The Golden Drop" v2 – witziger & besser animiert (Wan 2.2, 9:16)

Gleicher Sinn wie v1: PamGreen wirft 3 goldene Seeds -> Aironix-Box -> Keimlinge -> Titelkarte 01.01.2027.
Neu: Gags, Squash & Stretch, Anticipation, Overshoot, Mimik aus dem Character Sheet.

## Stil-Anker (an jeden Prompt)
2D hand-drawn cartoon animation, thick black ink outlines, cel shading, snappy animation on twos,
strong squash and stretch, anticipation and overshoot, smear frames, exaggerated expressive poses,
cream paper background, static camera, consistent character design

## Negativ (nur für ComfyUI; generate.py hat keinen Negativ-Prompt-Parameter)
photorealistic, 3D render, slow motion, stiff, floating, morphing face, changing outfit, changing logo,
extra fingers, text, letters, watermark, flicker, camera movement, zoom

## Shot 1 – "Der Angeber" (Startbild: hero_pose.png, 5 s)
Cool and smug, she juggles three golden seeds above her open palm with a lazy grin. One seed bonks off
her glasses with a cartoon boing, her eyes cross for a split second, she recovers instantly and catches
the seed in her hoodie pocket, then raises one eyebrow at the viewer as if nothing happened.

## Shot 2 – "Dreipunktewurf" (Startbild: letztes Bild von Shot 1, 5 s)
She winds up with exaggerated anticipation and throws all three seeds backwards over her shoulder
without looking. The seeds fly in a big comic arc with speed lines and plink, plink, plink into the three
holes of the grey AIRONIX grow box on the right. She throws both fists in the air, mouth wide open, laughing,
with a bouncy squash-and-stretch victory hop.

## Shot 3 – "Der Nachzügler" (Startbild: letztes Bild von Shot 2, 5 s)
Two seedlings pop out of the Aironix box with a bouncy boing, golden sparkles. The third hole stays empty.
She crouches, squints, taps the box. Then the third seedling shoots up and bonks her on the nose with a
cartoon boing; she falls back on her butt, then bursts out laughing, thumbs up.

## Titelkarte
Nicht von Wan. Original-Karte aus ../reference.mp4 (ab 6 s) via ../finish.sh (Überblendung).

## Ton-Ideen (in Post, nicht Wan)
Boing bei Seed-Bonk, Plink x3, Cartoon-Jingle/Pop-Whoosh, kurzes Lachen vor Titelkarte.

## Tipps für bessere Animation
- Pro Shot 3-4 Seeds testen (--base_seed), besten nehmen.
- Wan A14B rendert 16 fps -> in finish.sh auf 30 fps; optional RIFE-Interpolation für flüssigere Bewegung.
- Letztes Bild jedes Shots als Startbild des nächsten (run_v2.sh macht das automatisch), damit die Figur konsistent bleibt.

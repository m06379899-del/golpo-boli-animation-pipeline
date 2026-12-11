# Golpo Boli — Code-Rendered Animation Pipeline

The production pipeline behind **Golpo Boli**, a Bangla science animation
channel. Every episode is a 60–100 second vertical (1080×1920) explainer
video rendered entirely with code — no AI video generation, no stock footage.

## How an episode is made

1. **Script** — a short Bangla script, split into scenes
   (`episode-example/voice-text/`).
2. **Voice** — narration is generated per scene, then silence detection
   (FFmpeg, -35 dB) finds the exact speech segments so captions can be timed
   to the actual voice, not approximated.
3. **Captions** — `build_captions.py` distributes Bengali-script caption
   lines over the detected speech segments with absolute timestamps
   (`episode-example/captions.json`).
4. **Animation** — `anim.py` draws every frame with Pillow at 1080×1920,
   24 fps. Visual beats change every 2–3.5 seconds so no scene sits still.
   Bengali text is shaped with raqm + Noto Sans Bengali.
5. **Finish** — `finish.py` muxes frames + voice with FFmpeg (libx264),
   producing the final MP4 for YouTube Shorts / Facebook / Instagram Reels.

## Stack

Python · Pillow · FFmpeg · Bengali text shaping (raqm)

## Links

- Channel site: https://m06379899-del.github.io/golpo-boli-website/
- YouTube: https://www.youtube.com/@golpoboli-u2x

Built by Mahfuz Ahmed, Bangladesh.

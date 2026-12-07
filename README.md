# Astral Age: One Minute of Star Magic

[![make.fun](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/maelaozera/astral-age-sprint-20261207/rank.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/maelaozera/astral-age-sprint-20261207/reward.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

Pilot video vertikal (40 detik) untuk serial fantasi 80s New Age space magic:
seorang hooded traveller orisinal di bawah langit nebula, geometri chrome,
sigil bercahaya, dan gerhana penutup — semuanya dibuat 100% prosedural oleh
program `make_video.py` (PIL + numpy + ffmpeg), tanpa aset pinjaman.
Audio synth pad orisinal dibuat dengan numpy.

## File

- `video.mp4` — video vertikal 720x1280, 24 fps, 40 detik (H.264 + AAC)
- `keyframes.jpg` — sheet 8 stills dari video (dibuat dengan perintah dari RULES)
- `make_video.py` — program pembuat video (jalankan: `python3 make_video.py`)
- `main.py` — entrypoint make.fun: menyalin `keyframes.jpg` ke `/output/entry.png`

## Cara membuat ulang video

```sh
python3 make_video.py   # menulis video.mp4
```

# Apophis long - chunk table for dispatch, all 15 scenes

Master 4,312 frames at 24 fps. Scene boundaries from the locked grid, with the 166-frame tail inside S15 as decided.
Chunks are 15 frames. Chunk i of a scene (i counted from 0) renders the scene's frames `15*i+1` to `min(15*i+15, F)`, where F is that scene's frame count.

| scene | lines | first | last | frames | chunks | last chunk | pipeline |
|---|---|---:|---:|---:|---:|---|---|
| **S1** | L1 | 0 | 477 | 477 | 32 | 12 frames, partial | CG |
| **S2** | L2 | 477 | 732 | 255 | 17 | full 15 | CG |
| **S3** | L3+L4 | 732 | 1187 | 455 | 31 | 5 frames, partial | CG |
| **S4** | L5a | 1187 | 1368 | 181 | 12 | last chunk 16 frames (166-181), approved | CG |
| **S5** | L5b | 1368 | 1592 | 224 | 15 | 14 frames, partial | CG |
| **S6** | L6 | 1592 | 2004 | 412 | 28 | 7 frames, partial | CG |
| **S7** | L7 | 2004 | 2220 | 216 | 15 | 6 frames, partial | CG |
| **S8** | L8 | 2220 | 2466 | 246 | 17 | 6 frames, partial | CG |
| **S9** | L9 | 2466 | 2707 | 241 | 0 | - | archive, ffmpeg, no runner |
| **S10** | L10 | 2707 | 2927 | 220 | 15 | 10 frames, partial | CG |
| **S11** | L11 | 2927 | 3141 | 214 | 0 | - | archive, ffmpeg, no runner |
| **S12** | L12 | 3141 | 3377 | 236 | 16 | 11 frames, partial | CG |
| **S13** | L13 | 3377 | 3618 | 241 | 0 | - | archive, ffmpeg, no runner |
| **S14** | L14 | 3618 | 3820 | 202 | 14 | 7 frames, partial | CG |
| **S15** | L15 | 3820 | 4312 | 492 | 33 | 12 frames, partial | CG |

CG totals: **3616 frames**, **245 chunks** (S4 last chunk merged, approved 10:32).

## Pasteable for the workflow

Scene choice list must cover all of these; the workflow today offers S1 to S6 only.

```
case "$SCENE" in
  S1) N=32; F=477 ;;
  S2) N=17; F=255 ;;
  S3) N=31; F=455 ;;
  S4) N=12; F=181 ;;  # chunk 11 runs 16 frames, 166-181
  S5) N=15; F=224 ;;
  S6) N=28; F=412 ;;
  S7) N=15; F=216 ;;
  S8) N=17; F=246 ;;
  S10) N=15; F=220 ;;
  S12) N=16; F=236 ;;
  S14) N=14; F=202 ;;
  S15) N=33; F=492 ;;
  *) echo "unknown scene: $SCENE"; exit 1 ;;
esac
```

`N` is the chunk count and `F` the scene's frame count. The render step must clamp the last chunk to F; the current file computes `total=N*15`, which over-runs every scene whose frame count is not a multiple of 15.

## Partial last chunks

- S1: chunk 31 is 12 frames (frames 466-477 of the scene)
- S2: none, 255 frames divides exactly into 17 chunks
- S3: chunk 30 is 5 frames (frames 451-455 of the scene)
- S4: chunk 11 is 16 frames (frames 166-181), merged on purpose; no one-frame job
- S5: chunk 14 is 14 frames (frames 211-224 of the scene)
- S6: chunk 27 is 7 frames (frames 406-412 of the scene)
- S7: chunk 14 is 6 frames (frames 211-216 of the scene)
- S8: chunk 16 is 6 frames (frames 241-246 of the scene)
- S10: chunk 14 is 10 frames (frames 211-220 of the scene)
- S12: chunk 15 is 11 frames (frames 226-236 of the scene)
- S14: chunk 13 is 7 frames (frames 196-202 of the scene)
- S15: chunk 32 is 12 frames (frames 481-492 of the scene)

## The one open question in this table

S15 is counted at 492 frames (3820-4312), with the whole tail rendered. If the tail is instead a frozen last frame, S15 drops to 326 frames and (superseded: the tail is rendered, decided 10:32). The table above is the rendered-tail reading.


## Archive scenes stored (S9, S11, S13)

Accepted ffmpeg scenes are stored as release assets, tag `apophis-archive-scenes-v1`
(https://github.com/omegalampo7-ops/space-render/releases/tag/apophis-archive-scenes-v1).
All three: 1920x1080, 24 fps, H.264, no audio.

| scene | lines | frames | asset | md5 |
|---|---|---:|---|---|
| S9 | L9 | 241 | apo_s9-9731e984.mp4 | b7636564b21cd8a173c20afdd3d7dcff |
| S11 | L11 | 214 | apo_s11-cfd9167f.mp4 | 4dcdbb937b3896fe4bc815b1abfca44e |
| S13 | L13 | 241 | apo_s13-0f64b806.mp4 | 60095cb7da890d96a2506309ca765e38 |

Frame counts verified with ffprobe (count_frames) and match the locked 4,312-frame grid.

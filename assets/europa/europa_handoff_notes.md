# Europa long v1 — handoff state, Dec 4 2026 03:41 EET

## Assets (all in /downloads, also attached to Main)
- europa_scene_v1.py — Blender scene script, 13 shots, same CLI signature as apophis_scene.py:
  blender -b -P europa_scene_v1.py -- SHOT F0 F1 SAMPLES OUTPREFIX W H EUROPA_JPG [EARTH_JPG]
- europa_voice_v1.wav — 17-line narration, Piper clartts, -16 LUFS, 135.0 s
- europa_voice_timing_v1.json — starts/total for the 17 lines (line 9 was re-rendered Dec 4 with the size beat)
- europa.jpg — NASA Europa lineae map, 1440x720 (public domain, science.nasa.gov 3d-resources)
- earth.jpg — Earth day map used in S7 and S11 (NASA)

## Shot map (24 fps, 3,239 frames, 135.0 s)
S1 359 (lines 1-2) establishing · S2 286 (3-4) Galilean moons · S3 162 (5) surface glide
S4 204 (6) Galileo spacecraft · S5 224 (7) induced field lines · S6 265 (8) cross-section
S7 264 (9) depth comparison · S8 223 (10) tidal flex · S9 209 (11) ingredients
S10 246 (12) Clipper spacecraft · S11 242 (13) trajectory · S12 289 (14-15) closest pass
S13 266 (16-17) mission purpose + channel line

## Status per shot (Dec 4, 03:41)
Accepted by Main: S1 S2 S3 S5 S8 S9 S10 S12 S13, S4, S10.
S6 — needs a third band that reads: rock must be separable from ocean at a glance; cut deeper quadrant, drop ice transmission.
S7 — remove the grey floor plane (Main's top concern), faint tick line only, wider framing, Earth globe sized for scale.
S11 — Main decided to CUT the shot and carry line 13 over Europa + Jupiter instead (buys back 242 frames).

## Rules that apply
No held frames anywhere. رسم توضيحي chip on illustrative shots. Numbers on chips must match the voice.
No tashkeel, no %, no Latin except NASA/JPL. RTL digit words need RLM.
SSS cloud layer and Black Marble night lights are NOT used in this long.

## Not done
CI wiring for the 13 shots (needs the store agent), full contact sheet for Main's look, concat/mux.

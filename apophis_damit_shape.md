# Apophis shape model from DAMIT (tumbler id 6)

Retrieved 2026-12-04 from DAMIT, the asteroid model database at the Astronomical Institute of the Charles University, https://damit.cuni.cz/projects/damit/tumblers/view/6

## Which model

Asteroid (99942) Apophis has two tumbler entries in DAMIT. This is the second one listed on the asteroid page, the newer of the two:

- lambda 246.8 deg, beta -87.2 deg
- P_phi 27.3743 h, P_psi 262.168 h
- t0 = JD_0 2456300.555, phi_0 133 deg, psi_0 21 deg, theta_0 19.9 deg
- I1 0.607, I2 0.9724
- calibrated size D = 0.417 +/- 0.014 km
- nonconvex: No. The published model is convex.
- model version 2026-06-02

The other entry is lambda 250, beta -75, P_phi 27.38 h, P_psi 263 h, from Pravec et al. (2014).

References DAMIT lists for this model:

- Durech et al. 2026, "The spin state of asteroid Apophis and a prediction of its change during the 2029 close encounter with Earth", Astronomy and Astrophysics 709, A278
- Broz et al. 2026, "Apophis source population and Earth encounter frequency of Apophis-like bodies", Astronomy and Astrophysics 708, A162

## Both Apophis entries in DAMIT, side by side

The asteroid has exactly two tumblers and no convex models in the models table. The related endpoint lists only these two, ids 3 and 6.

| tumbler id | spin parameters | reference | vertices | faces | extents | axis ratios | calibrated size |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3 | lambda 250, beta -75, P_phi 27.38 h, P_psi 263 h, t0 2456284.7 | Pravec et al. 2014 | 1,014 | 2,024 | 1.8942 x 1.3174 x 1.1381 | 1.00 : 0.70 : 0.60 | none. The record says calibrated size 0 (No), so the file's units are arbitrary and its size must not be quoted |
| 6 | lambda 246.8, beta -87.2, P_phi 27.3743 h, P_psi 262.168 h, t0 2456300.555 | Broz et al. 2026, Durech et al. 2026 | 882 | 1,760 | 0.5468 x 0.4316 x 0.3573 km | 1.00 : 0.79 : 0.65 | D = 0.417 +/- 0.014 km, and the mesh reproduces it |

Both entries put the long axis on the first component.

A third file turned up on Dec 4 in the production agent's work: 1,006 vertices, extents 7.319 x 8.833 x 14.543, axis ratios 1.99 : 1.21 : 1.00, long axis on the third component. It matches neither entry above, in vertex count, in ratios, or in axis order. It is not either Apophis tumbler and must not be used as this asteroid's shape. The URL it came from settles which object it is; the vertex count alone already rules out both Apophis models.

## Files

- apophis_damit_tumbler6.obj - the model as a Wavefront OBJ, v and f lines, 1-based indices. 882 vertices, 1760 triangular faces, closed manifold, coordinates in km. Converted here from DAMIT's text format, nothing else changed.
- apophis_damit_tumbler6_shape.txt - the file as downloaded, byte for byte, sha256 43988e263f7dbea72a5a78d4702a07c13f01b280717fa882ed9bd887e053f796. DAMIT serves it under the name shape.obj, but it is their own text format: a header line "882 1760", then 882 vertex lines, then 1760 face lines.

## Measured geometry of this model

- extent 0.5468 x 0.4316 x 0.3573 km, ratios 1.00 : 0.79 : 0.65
- max radius 0.2920 km, mean radius 0.2483 km
- mesh volume 0.037967 km^3, so a volume-equivalent diameter of 0.4170 km, which matches DAMIT's calibrated D
- Euler characteristic 2, so the surface is closed

## Two differences from apophis_body_state.md, and how they were settled

Both were settled on Dec 4. The decision is at the end of this section.

1. Size. The state note scales the body to a volume-equivalent diameter of 0.34 km, from Brozovic et al. 2018. This model's calibrated diameter is 0.417 +/- 0.014 km, about 23 per cent larger.
2. Shape. The state note builds a bifurcated body from two ellipsoids in contact, with axis ratios 1.60 : 1.11 : 1.00. This model is convex and measures 1.00 : 0.79 : 0.65, so it is rounder and not bifurcated. Both cannot be right.

Decision, Dec 4:

- Scale to a volume-equivalent diameter of 0.34 km, from the radar measurement, not to this model's calibrated 0.417 km. The mesh is used for shape only and is scaled uniformly to D = 0.34 km before rendering.
- Keep the convex shape as published. Do not sculpt a neck, and do not rebuild the body as two lobes in contact.
- Consequence, so nobody has to recompute it: at D = 0.34 km the extents become 0.446 x 0.352 x 0.291 km, which is 0.8154 times the measured 0.5468 x 0.4316 x 0.3573 km.

## How it was fetched, if anyone has to repeat it

The asteroid page builds its model links with script. The two lists come from:

- /projects/damit/asteroid_models/related?showAsteroidColumn=0&showStoredFileColumn=1&asteroidId=2509 - no models
- /projects/damit/tumblers/related?showAsteroidColumn=0&showStoredFileColumn=1&asteroidId=2509 - the two tumblers

The link labelled shape.obj on the tumbler page, /projects/damit/generated_files/open/Tumbler/6/shape.obj, answers HTTP 200 with an empty body. The stored copy at /projects/damit/stored_files/open/130626/shape.obj returns the model, and that is what the two files here come from.

## Licence

DAMIT content is CC BY 4.0 unless stated otherwise. Attribution: Durech and Sidorin, DAMIT, Astronomical Institute of the Charles University, plus the two papers above.

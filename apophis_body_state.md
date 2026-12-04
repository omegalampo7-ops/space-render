# Apophis body rebuild - state after run of Dec 4, 05:16 EET

Scripts, both standalone harnesses (build body, material, three cameras, render portrait frames):
- apophis_rock_v5.py - height-field version, abandoned, kept for the record
- apophis_body_bool_v1.py - boolean construction, current
- apophis_damit_tumbler6.obj - published convex shape model from DAMIT, tumbler id 6. Provenance, the decision, and the side-by-side comparison with tumbler id 3 are in apophis_damit_shape.md. Neither script uses it yet.

## Shape source (published, not imagined)
- Brozovic et al. 2018, Icarus 300, 115-128, "Goldstone and Arecibo radar observations of (99942) Apophis in 2012-2013" (https://echo.jpl.nasa.gov/asteroids/brozovic.etal.apophis.2018.pdf):
  - long axis lower bound 450 m from the radar visible extent (Sec. 3.1, Table 3)
  - volume-equivalent diameter D = 0.34 +/- 0.04 km (chi-square minimum over 16 scales)
  - Pravec et al. 2014 convex model adopted: elongated ovoid with wide and tapered ends, a/b = 1.44
  - radar suggests the body is at least somewhat bifurcated; Model B (two ellipsoids in contact) fits better than the convex hull
  - radar albedo 0.25 +/- 0.11, optical pV 0.35 +/- 0.10
- 2021 close approach: Goldstone DSS-14 transmit / Green Bank receive bistatic delay-Doppler images, 2021 March 8-10, 37.5 m x 0.1 Hz (https://echo.jpl.nasa.gov/asteroids/Apophis/apophis.2021.goldstone.planning.html). No published 3D vertex model from 2021 was found.
- 2020-2021 apparition convex model refinement: A&A 2022 (aa43442-22), Ia:Ib:Ic = 0.64:0.97:1, "elongated prolate ellipsoid", SAM rotation 264.178 h, precession 27.38547 h.

Derived proportions used: 450 x 312 x 281 m (ratios 1.60 : 1.11 : 1.00), scaled so the volume-equivalent diameter is 0.34 scene units.

## Approach: height field abandoned, boolean subtraction instead
The body was first built as a displaced ico-sphere driven by a radial height field (apophis_rock_v5.py). That approach is abandoned. It produced curled ridge artifacts where displaced faces folded, and it could not survive the taper: the tapered end grew thin flaps that stuck out of the silhouette. The current version builds the body as a two-ellipsoid union and cuts craters by boolean subtraction (apophis_body_bool_v1.py), so the taper comes from the ellipsoid semi-axes instead of a clamped height field, and the craters get a true rim without folded faces.

Still wrong in the boolean version and next to fix: the crater scale, and the flat shading.

## Full scene: apophis_v5_sizecheck.py, aliased as apophis_scene.py

Two files, one scene. apophis_v5_sizecheck.py is the working copy: edit that one. apophis_scene.py on this branch is a byte-identical alias, so the existing render workflow, which calls apophis_scene.py by name, renders this scene with no workflow change. Do not edit the alias directly; copy the working file over it again after any change. The apophis_scene.py on main is still the old scene and is a different file.

The whole scene rather than a body harness. Shots S1-S6, the published DAMIT tumbler 6 mesh subdivided with Catmull-Clark at level 2, rescaled after subdivision, dark Sq material, earthshine fill at zero, view exposure -0.08, fixed compositor. It takes the render workflow's arguments: SHOT START END SAMPLES OUTPREFIX WIDTH HEIGHT, then earth.jpg, clouds.jpg and night2k.jpg.

Verified: the rim fix and the clipping fix.
Not verified: the body crease question.

Two things to know before running it:

- The mesh is imported relative to the script's own directory as apophis_damit_tumbler6.obj, so a clean checkout of this branch runs without editing a path. The original pointed at an absolute /downloads path that only existed on one machine.
- The rescale now uses the mesh volume, not a box proxy. The old line divided 0.34 by the cube root of the product of the three extents, which for the published mesh gives 0.4385 km against a true volume-equivalent 0.4170 km. That made the rendered body 4.9 per cent small: the old scale was 0.77539, which put the body at 0.3233 km volume-equivalent instead of 0.34. The scale is now 0.34 divided by the mesh volume-equivalent diameter, computed as a signed tetrahedron sum over the triangles, which is 0.81535 on the published mesh. The script prints the box proxy, the mesh volume, the mesh diameter and the scale it used on every run, so the number on screen can be checked against the paper from the log.

## Five checks (Main, Dec 4 05:14)
1. Silhouette not a circle - PASS. Best-fit circle to the outline: max deviation 22-33% of the fitted radius across three views (S1 angle 25%, side 33%, above 22%). A sphere measures under 1%.
2. Crater geometry (lit rim, shadowed rim, visible floor) - PARTIAL. Floors now read after adding a dim neutral fill (white, 30 W area at 3 m size, camera-left); before that every floor was pure black. Still failing at the tapered end where displaced faces fold and read as flaps.
3. Tiling / repetition - PARTIAL. Procedural bump layers removed entirely; albedo is one low-frequency variation (scale 1.5, ramp 0.082-0.104). Mottling is visible but no repeated blotch was found. Needs a full check at scene distance with the Earth in frame.
4. Albedo - BORDERLINE. Base colour 0.082-0.104 linear, roughness 0.95. Body mean 54, p90 114, max 143 on the side view (the previous "concrete" version measured mean 92, p90 142).
5. Bites not reading as holes - FAIL. Two large craters at the +x end read as holes; the silhouette there also has thin flaps sticking out.

## Iteration after Main's 05:16 message
- Albedo: base colour 0.150-0.230 linear, roughness 0.95, plus a 60 W neutral white area fill camera-left. Lit-hemisphere mean 106 (S1 angle), 119 (side), 111 (above); p90 131-153. In Main's 90-110 target band on two views, slightly over on the side.
- Craters: depth cut to 0.14-0.20 of the angular radius, flat floor inside 0.62a, rim height 0.14d. They read as bowls now, not rings.
- Verified the black regions are surface, not holes: in r10_s1 every near-black pixel inside the body has alpha 255, so it is pure shadow, not background. The bright-ring/black-centre crater is a lighting problem; a very dim neutral ambient (world strength 0.01-0.02 grey) lifts floors without a directional rim.
- Still failing: thin flaps at the +x limb (displaced faces folding at the tapered end).

## Next fixes, in order
1. Kill the fold artifacts at the tapered end: clamp the radial height field so no vertex falls below 0.72 R, and drop the crater whose centre sits within 0.25 rad of the +x pole.
2. Rebuild the two largest craters with a shallower depth (0.28a) and a wider floor (flat inside 0.62a) so they cannot read as holes.
3. Re-render at the S1 camera with the Earth in frame and re-run the tiling check at scene distance.

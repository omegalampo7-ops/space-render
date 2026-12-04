# Render toolchain notes

Ocean workflows use FFmpeg N-129473-g979c397ce7 from the dated 2026-12-03 release, verified by SHA-256 in each workflow. Do not replace this with latest or master-latest. Always use the pinned copy rather than whichever FFmpeg a runner image happens to include.

On 2026-12-04, the moving fallback URL resolved to a new build that no longer accepted the old vsync option. Rendering and MP4 encoding succeeded, but still extraction failed and prevented artifact upload and release publication. The modern equivalent is fps_mode passthrough; single-still extraction also explicitly sets frames:v 1.

Before changing the pin, test both MP4 encoding and still extraction. Running jobs keep their original workflow snapshot; a workflow fix only affects new dispatches.

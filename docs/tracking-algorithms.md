# Tracking algorithms

## Association

For each frame, every active track is scored against every detection:

1. **Label gate** — with `label_aware=True`, different labels never match.
2. **IoU score** — if `IoU(last_box, detection_box) >= iou_threshold`, the
   pair scores `1 + IoU` (minus a tiny distance tie-breaker).
3. **Centroid gate** — otherwise, if the distance between the
   Kalman-predicted centroid and the detection centroid is within
   `max_distance`, the pair scores by closeness. This keeps identities
   through fast motion where boxes no longer overlap.

Pairs are assigned greedily, highest score first, each track and detection
used at most once. Greedy assignment is deterministic and O(T·D log T·D);
for the scene sizes this platform targets it matches optimal assignment in
the overwhelming majority of frames while staying dependency-free.

## Motion prediction (Kalman-style)

Each track carries a constant-velocity predictor over its centroid with
state `[x, y, vx, vy]` and diagonal covariance. `predict(dt)` extrapolates
the centroid for gating; `update(measurement)` blends the observed centroid
and the implied velocity with gains derived from the covariance and the
measurement noise. It is intentionally a compact, explainable variant
rather than a full matrix implementation.

## Track lifecycle

```
            min_hits reached
  tentative ───────────────► confirmed ──miss──► lost
      │                          ▲                  │
      │ miss > max_age           └──── match ───────┘
      ▼                          miss > max_age
   deleted ◄──────────────────────┘
```

- **Tentative** tracks are unproven; downstream consumers should usually
  wait for confirmation.
- **Lost** tracks keep their identity for `max_age` frames so brief
  occlusions do not fragment trajectories.
- **Deleted** tracks remain in `all_tracks()` for reporting/analytics.

## Non-maximum suppression

Detections are sorted by confidence; each kept box suppresses remaining
same-label boxes whose IoU with it exceeds `nms_threshold`. This removes
duplicate detector outputs before association.

## Zones and counting lines

- Rectangular zones use box containment; polygonal zones use ray casting.
- Zone membership is evaluated on the track centroid, optionally filtered
  by label. Enter/exit transitions emit events and accumulate dwell time.
- A counting line records the sign of the cross product of the line vector
  with the centroid offset; a sign change between consecutive frames is a
  crossing, with direction from the new sign.

## Analytics definitions

- **Speed** — centroid displacement per second between consecutive
  detections (pixels/second in image space).
- **Straightness** — displacement ÷ path length, in [0, 1].
- **Heatmap** — detection centroids binned into a `cols × rows` grid over
  the frame; hotspots are the highest-count cells.
- **Dwell** — per zone, total seconds between enter and exit events;
  per track, last minus first detection timestamp.

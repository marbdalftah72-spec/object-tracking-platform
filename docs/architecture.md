# Architecture

The platform is a layered pipeline. Each layer depends only on layers below
it, so subsystems can be used independently (e.g. the tracker without zones,
or analytics over tracks loaded from disk).

```
            ┌──────────────────────────────────────────────┐
  API/CLI   │ api.TrackingPlatform        cli.main()       │
            ├──────────────────────────────────────────────┤
  Services  │ tracker   zones   analytics   reporting      │
            │ trajectory  events  persistence  simulation  │
            ├──────────────────────────────────────────────┤
  Core      │ detection (filter/NMS)   kalman (prediction) │
            │ validation               config              │
            ├──────────────────────────────────────────────┤
  Domain    │ models (Point/Box/Detection/Track/Frame)     │
            │ geometry                                     │
            └──────────────────────────────────────────────┘
```

## Data flow per frame

1. **Ingest** — `TrackingPlatform.process_frame` accepts a `Frame`, a list of
   `Detection` objects, or raw dicts (`process_dicts`, validated first).
2. **Filter** — `DetectionFilter` drops low-confidence / disallowed-label /
   out-of-area detections and applies label-aware NMS.
3. **Associate** — `ObjectTracker.update` scores every (track, detection)
   pair by IoU (primary) and Kalman-predicted centroid distance (gate),
   then greedily assigns best-first. Unmatched detections spawn tentative
   tracks; unmatched tracks accrue misses and eventually expire.
4. **Zones** — each updated track centroid is tested against zones and
   counting lines; enter/exit/crossing events are published.
5. **Events** — every lifecycle and zone transition goes through the shared
   `EventBus`, which keeps a queryable history and notifies subscribers.
6. **Query/report** — analytics, trajectories, heatmaps and reports are
   computed on demand from the track store; nothing is pre-aggregated, so
   results always reflect current state.

## Design decisions

- **Stdlib only.** Association uses a deterministic greedy assignment
  instead of an external solver; results are reproducible across runs and
  machines, which matters for tests and audits.
- **Determinism.** No wall-clock dependence in the core pipeline:
  timestamps come from the input frames. The simulator is seeded.
- **Explicit lifecycle.** Tracks move `tentative → confirmed → lost →
  deleted`; only confirmed tracks should drive downstream decisions.
- **Events as the integration seam.** External systems subscribe to the bus
  rather than polling tracker internals.

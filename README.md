# Object Tracking Platform

A runnable multi-object tracking platform in **pure Python
(standard library only)** — no third-party dependencies, no network, no GPU.
Feed it detections frame by frame (from any detector, a JSON file, or the
built-in synthetic scene generator) and it maintains persistent object
identities, trajectories, zones, counting lines, events, analytics,
heatmaps, and reports.

## Features

- **Multi-object tracker** — greedy IoU + centroid-distance association,
  label-aware matching, tentative/confirmed/lost/deleted track lifecycle,
  `max_age` / `min_hits` tuning, strict/lenient/realtime presets.
- **Kalman-style motion prediction** — constant-velocity centroid predictor
  used to gate associations through brief occlusions and fast motion.
- **Detection post-processing** — confidence/label/area filtering and
  label-aware non-maximum suppression (NMS), with drop statistics.
- **Zones & counting lines** — rectangular and polygonal zones with
  enter/exit events, live occupancy, per-track dwell time, and directional
  line-crossing counts.
- **Trajectory analysis** — distance, displacement, speed statistics,
  headings, direction changes, straightness, stationarity, smoothing.
- **Analytics** — counts and label share, speed/dwell/confidence
  statistics, occupancy heatmap grid with hotspot extraction.
- **Events** — publish/subscribe event bus with typed events
  (`track_created`, `track_confirmed`, `zone_enter`, `line_cross`, …),
  history, and filtered queries.
- **Validation** — strict validation of detections, boxes, labels and raw
  JSON dicts with field-level error reporting.
- **Persistence & reporting** — JSON snapshots, JSONL detection streams,
  CSV export, and text/Markdown/JSON reports.
- **CLI + API facade** — `TrackingPlatform` for embedding, and a
  `python -m object_tracking` CLI (`demo`, `track`, `validate`, `version`).
- **Synthetic scene generator** — deterministic moving-object scenes for
  demos, benchmarks, and tests.

## Quick start

```bash
cd project46-object-tracking-platform
PYTHONPATH=src python3 -m object_tracking demo --frames 60
PYTHONPATH=src python3 -m object_tracking demo --frames 60 --format markdown
PYTHONPATH=src python3 -m object_tracking version
```

Track detections from a JSON file (see `docs/usage.md` for the format):

```bash
PYTHONPATH=src python3 -m object_tracking validate --input frames.json
PYTHONPATH=src python3 -m object_tracking track --input frames.json \
    --report report.md --format markdown --output snapshot.json --csv tracks.csv
```

## Python API

```python
from object_tracking import TrackingPlatform
from object_tracking.simulation import generate_frames

platform = TrackingPlatform()
platform.add_zone("entrance", 0, 0, 480, 1080)
platform.add_polygon_zone("yard", [(600, 200), (1200, 200), (1200, 800), (600, 800)])
platform.add_counting_line("midline", 960, 0, 960, 1080)
platform.on_event(lambda e: print(e.type, e.track_id))

platform.process_frames(generate_frames(60))
print(platform.summary()["analytics"]["counts_by_label"])
print(platform.report("markdown"))
platform.save_snapshot("snapshot.json")
platform.export_csv("tracks.csv")
```

Or feed your own detections as dicts:

```python
platform.process_dicts([
    {"frame_id": 0, "timestamp": 0.0, "label": "person", "confidence": 0.94,
     "bbox": {"x": 100, "y": 200, "width": 50, "height": 110}},
])
```

## Project layout

```
src/object_tracking/
  models.py       Point, BoundingBox, Detection, Track, Frame
  geometry.py     distances, IoU, polygons, headings, smoothing
  config.py       TrackerConfig / FilterConfig / PlatformConfig + presets
  validation.py   input validation and label sanitisation
  kalman.py       constant-velocity motion predictor
  detection.py    filtering + non-maximum suppression
  tracker.py      multi-object association and track lifecycle
  trajectory.py   per-track motion analysis
  zones.py        zones, counting lines, occupancy, dwell
  events.py       typed events and the event bus
  analytics.py    aggregate statistics and heatmaps
  persistence.py  JSON / JSONL / CSV save and load
  reporting.py    text / Markdown / JSON reports
  simulation.py   deterministic synthetic scenes
  api.py          TrackingPlatform facade
  cli.py          command-line interface
tests/            unittest suite (50+ tests)
docs/             architecture, API reference, usage, algorithms
examples/         runnable example script
```

## Running tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Documentation

- [Architecture](docs/architecture.md)
- [API reference](docs/api.md)
- [Usage guide](docs/usage.md)
- [Tracking algorithms](docs/tracking-algorithms.md)

## Author

Ammar Abdel Fattah (عمار عبد الفتاح) — AI Engineer

## License

MIT — see [LICENSE](LICENSE).


---

## 🖼️ Project Snapshot

![Object Tracking Platform cover](https://capsule-render.vercel.app/api?type=waving&color=0:11998e,100:38ef7d&height=160&section=header&text=Object%20Tracking%20Platform&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Object Tracking Platform repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=object-tracking-platform&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)

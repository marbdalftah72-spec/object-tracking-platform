# Usage guide

## CLI

```bash
PYTHONPATH=src python3 -m object_tracking demo --frames 60
PYTHONPATH=src python3 -m object_tracking demo --frames 120 --format json \
    --output snapshot.json --csv tracks.csv
PYTHONPATH=src python3 -m object_tracking track --input frames.json \
    --report report.md --format markdown
PYTHONPATH=src python3 -m object_tracking validate --input frames.json
PYTHONPATH=src python3 -m object_tracking version
```

Tuning flags (demo/track): `--iou` (association IoU threshold),
`--max-age` (frames before a lost track is deleted), `--min-hits`
(detections before a track is confirmed).

## Input format (`frames.json`)

```json
{
  "frames": [
    {
      "frame_id": 0,
      "timestamp": 0.0,
      "width": 1920,
      "height": 1080,
      "detections": [
        {"frame_id": 0, "timestamp": 0.0, "label": "person",
         "confidence": 0.94,
         "bbox": {"x": 100, "y": 200, "width": 50, "height": 110}}
      ]
    }
  ]
}
```

Coordinates are pixels in image space (origin top-left, y down). Timestamps
are seconds and should increase monotonically. `validate` reports every
malformed detection with its frame/index and the offending field.

## Tuning guidance

- **Fast objects / low frame rate:** lower `--iou` (e.g. 0.1) and rely on
  the centroid gate, or use `TrackerConfig.lenient()`.
- **Crowded scenes:** raise `--iou` (0.5) and `--min-hits` to suppress
  spurious tracks; keep `label_aware=True`.
- **Occlusions:** raise `--max-age` so identities survive brief disappearances.
- **Noisy detector:** raise `FilterConfig.min_confidence` and `min_hits`.

## Outputs

- **Snapshot JSON** — summary + all tracks (with full detection history) +
  event history; reloadable via `persistence.load_snapshot` /
  `load_tracks`.
- **Track CSV** — one row per detection:
  `track_id,label,frame_id,timestamp,x,y,width,height,confidence`.
- **Reports** — text for terminals, Markdown for documents, JSON for
  downstream tooling.

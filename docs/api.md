# API reference

## `TrackingPlatform` (`object_tracking.api`)

| Method | Description |
|---|---|
| `TrackingPlatform(config=None)` | Create with optional `PlatformConfig`. |
| `add_zone(name, x, y, w, h, labels=None)` | Rectangular zone. |
| `add_polygon_zone(name, coords, labels=None)` | Polygon zone from `(x, y)` pairs. |
| `add_counting_line(name, x1, y1, x2, y2)` | Directional crossing counter. |
| `on_event(handler, event_type=None)` | Subscribe to events (all, or one type). |
| `process_frame(frame)` | Filter + track + zones for one `Frame`. |
| `process_frames(frames)` | Process a sequence; returns active tracks. |
| `process_detections(dets, timestamp=None, frame_id=None)` | Process `Detection` list. |
| `process_dicts(items, ...)` | Validate + process raw detection dicts. |
| `tracks(confirmed_only=False)` | Active tracks. |
| `all_tracks()` / `get_track(id)` | Every track ever created / one track. |
| `track_trajectory(id)` | Trajectory summary dict or `None`. |
| `events(**filters)` | Query event history (`event_type`, `track_id`, `zone`, `since`, `until`). |
| `analytics()` / `heatmap()` / `zone_summary()` / `summary()` | Aggregate views. |
| `report(fmt="text")` | `"text"`, `"markdown"` or `"json"` report string. |
| `save_tracks(path)` / `export_csv(path)` / `save_snapshot(path)` | Persistence. |
| `reset()` | Clear all state, keep configuration. |

## Core types (`object_tracking.models`)

- `Point(x, y)` — distance, midpoint, translate.
- `BoundingBox(x, y, width, height)` — `center`, `area`, `iou(other)`,
  `contains_point`, `expand`, `scale`, `clamp`, `from_corners`, `from_center`.
- `Detection(frame_id, timestamp, bbox, label, confidence=1.0)`.
- `Track(track_id, label)` — `hits`, `misses`, `state`, `mean_confidence()`.
- `Frame(frame_id, timestamp, width=1920, height=1080, detections=[])`.
- `TrackState` — `TENTATIVE`, `CONFIRMED`, `LOST`, `DELETED`.

## Configuration (`object_tracking.config`)

- `TrackerConfig(iou_threshold=0.3, max_age=30, min_hits=3,
  max_distance=200, use_kalman=True, label_aware=True)` with presets
  `strict()`, `lenient()`, `realtime()`.
- `FilterConfig(min_confidence=0.25, allowed_labels=[], blocked_labels=[],
  min_area=0, max_area=inf, nms_threshold=0.5)`.
- `PlatformConfig(tracker, filter, frame_width, frame_height,
  heatmap_cols, heatmap_rows)`; all configs support `to_dict`/`from_dict`.

## Subsystems

- `tracker.ObjectTracker` — `update(detections, timestamp)`, `active_tracks()`,
  `summary()`, `reset()`.
- `detection.DetectionFilter`, `non_max_suppression(dets, iou_threshold)`.
- `kalman.Kalman2D` — `predict(dt)`, `update(point)`, `predict_ahead(steps)`.
- `zones.Zone`, `zones.CountingLine`, `zones.ZoneManager`.
- `events.EventBus` — `subscribe`, `publish`, `emit`, `query`, `counts_by_type`.
- `trajectory.TrajectoryAnalyzer` — distance/speed/straightness/summary.
- `analytics` — `counts_by_label`, `heatmap`, `speed_statistics`,
  `analytics_summary`, …
- `persistence` — `save_tracks`/`load_tracks`, JSONL streams, CSV export.
- `reporting` — `build_report`, `report_text/markdown/json`, `write_report`.
- `validation` — `validate_detection`, `validate_detection_dict`,
  `validate_label`, `sanitize_label`, `ValidationError`.
- `simulation` — `generate_frames(n)`, `circular_scene(n)`, `MovingObject`.

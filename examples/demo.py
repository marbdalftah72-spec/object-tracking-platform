"""Runnable example: track the synthetic scene with zones and events.

Run from the project root:
    PYTHONPATH=src python3 examples/demo.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from object_tracking import TrackingPlatform, EventType
from object_tracking.simulation import generate_frames


def main():
    platform = TrackingPlatform()
    platform.add_zone("entrance", 0, 0, 480, 1080)
    platform.add_zone("center", 720, 340, 480, 400)
    platform.add_counting_line("midline", 960, 0, 960, 1080)
    platform.on_event(
        lambda e: print(f"[{e.timestamp:5.1f}s] {e.type} track={e.track_id} zone={e.zone}"),
        EventType.ZONE_ENTER,
    )

    platform.process_frames(generate_frames(60))

    print()
    print(platform.report("text"))
    print("Zone summary:", platform.zone_summary())
    print("Events by type:", platform.bus.counts_by_type())


if __name__ == "__main__":
    main()

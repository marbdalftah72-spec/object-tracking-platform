"""Object Tracking Platform — multi-object tracking, zones and analytics.

Pure Python standard library. Quick start::

    from object_tracking import TrackingPlatform
    from object_tracking.simulation import generate_frames
    platform = TrackingPlatform()
    platform.add_zone("entrance", 0, 0, 480, 1080)
    platform.process_frames(generate_frames(60))
    print(platform.report())
"""
from .models import Point, BoundingBox, Detection, Track, TrackState, Frame
from .config import TrackerConfig, FilterConfig, PlatformConfig
from .tracker import ObjectTracker
from .api import TrackingPlatform
from .events import Event, EventBus, EventType
from .zones import Zone, CountingLine, ZoneManager
from .validation import ValidationError

__version__="1.0.0"
__all__=["Point","BoundingBox","Detection","Track","TrackState","Frame",
         "TrackerConfig","FilterConfig","PlatformConfig","ObjectTracker",
         "TrackingPlatform","Event","EventBus","EventType","Zone",
         "CountingLine","ZoneManager","ValidationError","__version__"]

"""High-level facade: TrackingPlatform wires every subsystem together.

This is the API-like interface intended for embedding: feed frames or raw
detection dicts, query tracks/zones/events/analytics, export reports.
"""
from __future__ import annotations
from .analytics import analytics_summary, heatmap
from .config import PlatformConfig
from .detection import DetectionFilter
from .events import EventBus, EventType
from .models import Detection, Frame
from .persistence import save_tracks, export_tracks_csv, save_snapshot
from .reporting import build_report, report_text, report_markdown, report_json
from .tracker import ObjectTracker
from .trajectory import TrajectoryAnalyzer
from .validation import validate_detection, validate_detection_dict
from .zones import Zone, CountingLine, ZoneManager
from .models import Point

class TrackingPlatform:
    def __init__(self,config:PlatformConfig|None=None):
        self.config=config or PlatformConfig()
        self.bus=EventBus()
        self.tracker=ObjectTracker(self.config.tracker,self.bus)
        self.filter=DetectionFilter(self.config.filter)
        self.zones=ZoneManager(self.bus)
        self.frames_processed=0
    # configuration --------------------------------------------------------
    def add_zone(self,name,x,y,w,h,labels=None):
        return self.zones.add_zone(Zone.rectangle(name,x,y,w,h,labels))
    def add_polygon_zone(self,name,coords,labels=None):
        return self.zones.add_zone(Zone.from_polygon(name,coords,labels))
    def add_counting_line(self,name,x1,y1,x2,y2):
        return self.zones.add_line(CountingLine(name,Point(x1,y1),Point(x2,y2)))
    def on_event(self,handler,event_type=None):
        return self.bus.subscribe(handler,event_type)
    # ingestion ------------------------------------------------------------
    def process_frame(self,frame:Frame):
        kept=self.filter.apply(frame.detections)
        for d in kept: validate_detection(d,self.config.frame_width,self.config.frame_height)
        active=self.tracker.update(kept,frame.timestamp)
        for t in active:
            if t.last_center and t.updated_at==frame.timestamp:
                self.zones.update_track(t.track_id,t.label,t.last_center,frame.timestamp)
        self.frames_processed+=1
        return active
    def process_detections(self,detections,timestamp=None,frame_id=None):
        fid=self.frames_processed if frame_id is None else frame_id
        ts=float(fid) if timestamp is None else timestamp
        frame=Frame(fid,ts,self.config.frame_width,self.config.frame_height,list(detections))
        return self.process_frame(frame)
    def process_dicts(self,items,timestamp=None,frame_id=None):
        detections=[]
        for item in items:
            validate_detection_dict(item); detections.append(Detection.from_dict(item))
        return self.process_detections(detections,timestamp,frame_id)
    def process_frames(self,frames):
        result=[]
        for f in frames: result=self.process_frame(f)
        return result
    # queries --------------------------------------------------------------
    def tracks(self,confirmed_only=False):
        return self.tracker.active_tracks(confirmed_only)
    def all_tracks(self): return self.tracker.all_tracks()
    def get_track(self,track_id): return self.tracker.get(track_id)
    def track_trajectory(self,track_id):
        t=self.tracker.get(track_id)
        return TrajectoryAnalyzer(t).summary() if t else None
    def events(self,**kw): return self.bus.query(**kw)
    def analytics(self):
        return analytics_summary(self.all_tracks(),self.config.frame_width,
                                 self.config.frame_height,self.config.heatmap_cols,
                                 self.config.heatmap_rows)
    def heatmap(self):
        return heatmap(self.all_tracks(),self.config.frame_width,self.config.frame_height,
                       self.config.heatmap_cols,self.config.heatmap_rows)
    def zone_summary(self): return self.zones.summary()
    def summary(self):
        return {"frames_processed":self.frames_processed,
                "tracker":self.tracker.summary(),
                "filter":dict(self.filter.stats),
                "zones":self.zones.summary(),
                "events_by_type":self.bus.counts_by_type(),
                "analytics":self.analytics()}
    # reporting / persistence ---------------------------------------------
    def report(self,fmt="text"):
        rep=build_report(self.all_tracks(),self.bus.history,self.zones.summary(),
                         self.config.frame_width,self.config.frame_height)
        return {"text":report_text,"markdown":report_markdown,"md":report_markdown,
                "json":report_json}[fmt](rep)
    def save_tracks(self,path): return save_tracks(self.all_tracks(),path)
    def export_csv(self,path): return export_tracks_csv(self.all_tracks(),path)
    def save_snapshot(self,path):
        return save_snapshot({"summary":self.summary(),
                              "tracks":[t.to_dict() for t in self.all_tracks()],
                              "events":[e.to_dict() for e in self.bus.history]},path)
    def reset(self):
        self.__init__(self.config)

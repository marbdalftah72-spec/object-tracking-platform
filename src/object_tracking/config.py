"""Configuration for tracking, filtering, zones and reporting."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict

@dataclass
class TrackerConfig:
    iou_threshold: float = 0.3
    max_age: int = 30            # frames a track may miss before deletion
    min_hits: int = 3            # hits before confirmation
    max_distance: float = 200.0  # centroid gate when IoU is zero
    use_kalman: bool = True
    label_aware: bool = True     # only match same label
    def __post_init__(self): self.validate()
    def validate(self):
        if not 0<=self.iou_threshold<=1: raise ValueError("iou_threshold must be in [0,1]")
        if self.max_age<0: raise ValueError("max_age must be >= 0")
        if self.min_hits<1: raise ValueError("min_hits must be >= 1")
        if self.max_distance<=0: raise ValueError("max_distance must be positive")
        return True
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls,d):
        known={k:v for k,v in dict(d).items() if k in cls.__dataclass_fields__}
        return cls(**known)
    @classmethod
    def strict(cls): return cls(iou_threshold=0.5,max_age=10,min_hits=5,max_distance=100)
    @classmethod
    def lenient(cls): return cls(iou_threshold=0.1,max_age=60,min_hits=1,max_distance=400)
    @classmethod
    def realtime(cls): return cls(iou_threshold=0.3,max_age=15,min_hits=2,max_distance=150)

@dataclass
class FilterConfig:
    min_confidence: float = 0.25
    allowed_labels: list[str] = field(default_factory=list)  # empty = all
    blocked_labels: list[str] = field(default_factory=list)
    min_area: float = 0.0
    max_area: float = float("inf")
    nms_threshold: float = 0.5
    def __post_init__(self):
        if not 0<=self.min_confidence<=1: raise ValueError("min_confidence in [0,1]")
        if not 0<=self.nms_threshold<=1: raise ValueError("nms_threshold in [0,1]")
        if self.min_area<0 or self.max_area<self.min_area: raise ValueError("invalid area range")
    def to_dict(self):
        d=asdict(self); d["max_area"]=None if self.max_area==float("inf") else self.max_area; return d
    @classmethod
    def from_dict(cls,d):
        d=dict(d)
        if d.get("max_area") is None: d["max_area"]=float("inf")
        return cls(**{k:v for k,v in d.items() if k in cls.__dataclass_fields__})

@dataclass
class PlatformConfig:
    tracker: TrackerConfig = field(default_factory=TrackerConfig)
    filter: FilterConfig = field(default_factory=FilterConfig)
    frame_width: int = 1920
    frame_height: int = 1080
    heatmap_cols: int = 16
    heatmap_rows: int = 9
    def __post_init__(self):
        if self.frame_width<=0 or self.frame_height<=0: raise ValueError("frame size positive")
        if self.heatmap_cols<1 or self.heatmap_rows<1: raise ValueError("heatmap grid >= 1")
    def to_dict(self):
        return {"tracker":self.tracker.to_dict(),"filter":self.filter.to_dict(),
                "frame_width":self.frame_width,"frame_height":self.frame_height,
                "heatmap_cols":self.heatmap_cols,"heatmap_rows":self.heatmap_rows}
    @classmethod
    def from_dict(cls,d):
        return cls(TrackerConfig.from_dict(d.get("tracker",{})),
                   FilterConfig.from_dict(d.get("filter",{})),
                   int(d.get("frame_width",1920)),int(d.get("frame_height",1080)),
                   int(d.get("heatmap_cols",16)),int(d.get("heatmap_rows",9)))

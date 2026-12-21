"""Core domain models for the Object Tracking Platform."""
from __future__ import annotations
import math, uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any

class TrackState(str, Enum):
    TENTATIVE="tentative"; CONFIRMED="confirmed"; LOST="lost"; DELETED="deleted"
    def __str__(self): return self.value

@dataclass(frozen=True)
class Point:
    x: float; y: float
    def distance_to(self, other:"Point")->float: return math.hypot(self.x-other.x,self.y-other.y)
    def midpoint(self, other:"Point")->"Point": return Point((self.x+other.x)/2,(self.y+other.y)/2)
    def translate(self, dx:float, dy:float)->"Point": return Point(self.x+dx,self.y+dy)
    def to_dict(self): return {"x":self.x,"y":self.y}
    @classmethod
    def from_dict(cls,d): return cls(float(d["x"]),float(d["y"]))

@dataclass(frozen=True)
class BoundingBox:
    """Axis-aligned box: top-left (x,y), width, height. Coordinates are floats."""
    x: float; y: float; width: float; height: float
    def __post_init__(self):
        if self.width<=0 or self.height<=0: raise ValueError("width and height must be positive")
        for v in (self.x,self.y,self.width,self.height):
            if not math.isfinite(v): raise ValueError("coordinates must be finite")
    @property
    def x2(self): return self.x+self.width
    @property
    def y2(self): return self.y+self.height
    @property
    def area(self): return self.width*self.height
    @property
    def center(self): return Point(self.x+self.width/2,self.y+self.height/2)
    @property
    def aspect_ratio(self): return self.width/self.height
    @property
    def diagonal(self): return math.hypot(self.width,self.height)
    def corners(self): return [Point(self.x,self.y),Point(self.x2,self.y),Point(self.x2,self.y2),Point(self.x,self.y2)]
    def contains_point(self,p:Point,inclusive=True):
        if inclusive: return self.x<=p.x<=self.x2 and self.y<=p.y<=self.y2
        return self.x<p.x<self.x2 and self.y<p.y<self.y2
    def contains_box(self,o:"BoundingBox"): return self.x<=o.x and self.y<=o.y and self.x2>=o.x2 and self.y2>=o.y2
    def intersection_area(self,o:"BoundingBox"):
        w=max(0.0,min(self.x2,o.x2)-max(self.x,o.x)); h=max(0.0,min(self.y2,o.y2)-max(self.y,o.y)); return w*h
    def union_area(self,o): return self.area+o.area-self.intersection_area(o)
    def iou(self,o):
        u=self.union_area(o); return self.intersection_area(o)/u if u else 0.0
    def overlaps(self,o): return self.intersection_area(o)>0
    def expand(self,margin:float):
        if margin<0: raise ValueError("margin must be >= 0")
        return BoundingBox(self.x-margin,self.y-margin,self.width+2*margin,self.height+2*margin)
    def translate(self,dx,dy): return BoundingBox(self.x+dx,self.y+dy,self.width,self.height)
    def scale(self,factor:float):
        if factor<=0: raise ValueError("factor must be positive")
        c=self.center; w,h=self.width*factor,self.height*factor
        return BoundingBox(c.x-w/2,c.y-h/2,w,h)
    def clamp(self,frame_w,frame_h):
        x=max(0.0,min(self.x,frame_w-1)); y=max(0.0,min(self.y,frame_h-1))
        w=max(1.0,min(self.width,frame_w-x)); h=max(1.0,min(self.height,frame_h-y))
        return BoundingBox(x,y,w,h)
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls,d): return cls(float(d["x"]),float(d["y"]),float(d["width"]),float(d["height"]))
    @classmethod
    def from_corners(cls,x1,y1,x2,y2):
        if x2<=x1 or y2<=y1: raise ValueError("x2/y2 must exceed x1/y1")
        return cls(x1,y1,x2-x1,y2-y1)
    @classmethod
    def from_center(cls,cx,cy,w,h): return cls(cx-w/2,cy-h/2,w,h)

@dataclass
class Detection:
    frame_id:int; timestamp:float; bbox:BoundingBox; label:str; confidence:float=1.0
    detection_id:str=field(default_factory=lambda: uuid.uuid4().hex[:12])
    metadata:dict[str,Any]=field(default_factory=dict)
    def __post_init__(self):
        if self.frame_id<0: raise ValueError("frame_id must be >= 0")
        if not (0.0<=self.confidence<=1.0): raise ValueError("confidence must be in [0,1]")
        if not self.label or not str(self.label).strip(): raise ValueError("label must be non-empty")
        self.label=str(self.label).strip()
    @property
    def center(self): return self.bbox.center
    def to_dict(self):
        return {"detection_id":self.detection_id,"frame_id":self.frame_id,"timestamp":self.timestamp,
                "bbox":self.bbox.to_dict(),"label":self.label,"confidence":self.confidence,"metadata":dict(self.metadata)}
    @classmethod
    def from_dict(cls,d):
        return cls(int(d["frame_id"]),float(d["timestamp"]),BoundingBox.from_dict(d["bbox"]),d["label"],
                   float(d.get("confidence",1.0)),d.get("detection_id") or uuid.uuid4().hex[:12],dict(d.get("metadata",{})))

@dataclass
class Track:
    track_id:int; label:str; detections:list[Detection]=field(default_factory=list)
    state:TrackState=TrackState.TENTATIVE; hits:int=0; misses:int=0
    created_at:float=0.0; updated_at:float=0.0
    def add(self,det:Detection):
        self.detections.append(det); self.hits+=1; self.misses=0; self.updated_at=det.timestamp
        if not self.detections[:-1]: self.created_at=det.timestamp
    @property
    def last_detection(self): return self.detections[-1] if self.detections else None
    @property
    def last_bbox(self): return self.last_detection.bbox if self.last_detection else None
    @property
    def last_center(self): return self.last_detection.center if self.last_detection else None
    @property
    def age(self): return self.updated_at-self.created_at if self.detections else 0.0
    @property
    def is_confirmed(self): return self.state==TrackState.CONFIRMED
    @property
    def is_active(self): return self.state in (TrackState.TENTATIVE,TrackState.CONFIRMED)
    def centers(self): return [d.center for d in self.detections]
    def mean_confidence(self):
        return sum(d.confidence for d in self.detections)/len(self.detections) if self.detections else 0.0
    def to_dict(self):
        return {"track_id":self.track_id,"label":self.label,"state":self.state.value,"hits":self.hits,
                "misses":self.misses,"created_at":self.created_at,"updated_at":self.updated_at,
                "detections":[d.to_dict() for d in self.detections]}
    @classmethod
    def from_dict(cls,d):
        t=cls(int(d["track_id"]),d["label"],[Detection.from_dict(x) for x in d.get("detections",[])],
              TrackState(d.get("state","tentative")),int(d.get("hits",0)),int(d.get("misses",0)),
              float(d.get("created_at",0)),float(d.get("updated_at",0))); return t

@dataclass
class Frame:
    frame_id:int; timestamp:float; width:int=1920; height:int=1080
    detections:list[Detection]=field(default_factory=list)
    def __post_init__(self):
        if self.width<=0 or self.height<=0: raise ValueError("frame dimensions must be positive")
    def add(self,det): self.detections.append(det); return det
    def labels(self): return sorted({d.label for d in self.detections})
    def to_dict(self):
        return {"frame_id":self.frame_id,"timestamp":self.timestamp,"width":self.width,"height":self.height,
                "detections":[d.to_dict() for d in self.detections]}
    @classmethod
    def from_dict(cls,d):
        return cls(int(d["frame_id"]),float(d["timestamp"]),int(d.get("width",1920)),int(d.get("height",1080)),
                   [Detection.from_dict(x) for x in d.get("detections",[])])

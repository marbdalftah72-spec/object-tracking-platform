"""Zones (rectangles/polygons), line crossing, occupancy and dwell."""
from __future__ import annotations
from dataclasses import dataclass, field
from .events import EventBus, EventType
from .geometry import point_in_polygon, polygon_area
from .models import Point, BoundingBox

@dataclass
class Zone:
    name:str; polygon:list[Point]=field(default_factory=list)
    rect:BoundingBox|None=None; labels:list[str]=field(default_factory=list)
    def __post_init__(self):
        if not self.name.strip(): raise ValueError("zone name required")
        if self.rect is None and len(self.polygon)<3:
            raise ValueError("zone needs a rect or a polygon with >= 3 points")
    @classmethod
    def rectangle(cls,name,x,y,w,h,labels=None):
        return cls(name,rect=BoundingBox(x,y,w,h),labels=labels or [])
    @classmethod
    def from_polygon(cls,name,coords,labels=None):
        return cls(name,polygon=[Point(float(a),float(b)) for a,b in coords],labels=labels or [])
    def contains(self,point:Point,label=None)->bool:
        if self.labels and label is not None and label not in self.labels: return False
        if self.rect is not None: return self.rect.contains_point(point)
        return point_in_polygon(point,self.polygon)
    @property
    def area(self):
        return self.rect.area if self.rect else polygon_area(self.polygon)
    def to_dict(self):
        return {"name":self.name,"labels":list(self.labels),
                "rect":self.rect.to_dict() if self.rect else None,
                "polygon":[p.to_dict() for p in self.polygon]}

@dataclass
class CountingLine:
    name:str; start:Point; end:Point
    def side(self,p:Point)->float:
        return (self.end.x-self.start.x)*(p.y-self.start.y)-(self.end.y-self.start.y)*(p.x-self.start.x)
    def crossed(self,prev:Point,curr:Point)->str|None:
        a,b=self.side(prev),self.side(curr)
        if a==0 or b==0 or (a>0)==(b>0): return None
        return "forward" if b>0 else "backward"

class ZoneManager:
    def __init__(self,event_bus:EventBus|None=None):
        self.zones:dict[str,Zone]={}; self.lines:dict[str,CountingLine]={}
        self.bus=event_bus or EventBus()
        self._inside:dict[tuple[int,str],float]={}   # (track,zone)->enter ts
        self._last_pos:dict[int,Point]={}
        self.occupancy:dict[str,set[int]]={}
        self.dwell:dict[tuple[int,str],float]={}
        self.line_counts:dict[str,dict[str,int]]={}
    def add_zone(self,zone:Zone):
        self.zones[zone.name]=zone; self.occupancy.setdefault(zone.name,set()); return zone
    def add_line(self,line:CountingLine):
        self.lines[line.name]=line
        self.line_counts[line.name]={"forward":0,"backward":0,"total":0}; return line
    def remove_zone(self,name): return self.zones.pop(name,None)
    def update_track(self,track_id,label,point:Point,timestamp:float):
        events=[]
        for zone in self.zones.values():
            key=(track_id,zone.name); inside=zone.contains(point,label)
            if inside and key not in self._inside:
                self._inside[key]=timestamp; self.occupancy[zone.name].add(track_id)
                events.append(self.bus.emit(EventType.ZONE_ENTER,timestamp,track_id=track_id,label=label,zone=zone.name))
            elif not inside and key in self._inside:
                entered=self._inside.pop(key)
                self.dwell[key]=self.dwell.get(key,0.0)+max(0.0,timestamp-entered)
                self.occupancy[zone.name].discard(track_id)
                events.append(self.bus.emit(EventType.ZONE_EXIT,timestamp,track_id=track_id,label=label,zone=zone.name,
                                            data={"dwell":timestamp-entered}))
        prev=self._last_pos.get(track_id)
        if prev is not None:
            for line in self.lines.values():
                direction=line.crossed(prev,point)
                if direction:
                    self.line_counts[line.name][direction]+=1
                    self.line_counts[line.name]["total"]+=1
                    events.append(self.bus.emit(EventType.LINE_CROSS,timestamp,track_id=track_id,
                                                label=label,zone=line.name,data={"direction":direction}))
        self._last_pos[track_id]=point
        return events
    def current_occupancy(self):
        return {name:len(ids) for name,ids in self.occupancy.items()}
    def total_dwell(self,zone=None):
        return sum(v for (tid,z),v in self.dwell.items() if zone is None or z==zone)
    def summary(self):
        return {"zones":list(self.zones),"occupancy":self.current_occupancy(),
                "line_counts":{k:dict(v) for k,v in self.line_counts.items()},
                "total_dwell":round(self.total_dwell(),3)}

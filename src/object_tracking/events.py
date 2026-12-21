"""Event types and a small publish/subscribe event bus."""
from __future__ import annotations
import time, uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable

class EventType(str,Enum):
    TRACK_CREATED="track_created"; TRACK_CONFIRMED="track_confirmed"
    TRACK_LOST="track_lost"; TRACK_DELETED="track_deleted"
    ZONE_ENTER="zone_enter"; ZONE_EXIT="zone_exit"
    LINE_CROSS="line_cross"; SPEED_ALERT="speed_alert"
    FRAME_PROCESSED="frame_processed"
    def __str__(self): return self.value

@dataclass
class Event:
    type:EventType; timestamp:float; track_id:int|None=None; label:str|None=None
    zone:str|None=None; data:dict[str,Any]=field(default_factory=dict)
    event_id:str=field(default_factory=lambda: uuid.uuid4().hex[:12])
    def to_dict(self):
        return {"event_id":self.event_id,"type":self.type.value,"timestamp":self.timestamp,
                "track_id":self.track_id,"label":self.label,"zone":self.zone,"data":dict(self.data)}
    @classmethod
    def from_dict(cls,d):
        return cls(EventType(d["type"]),float(d["timestamp"]),d.get("track_id"),d.get("label"),
                   d.get("zone"),dict(d.get("data",{})),d.get("event_id") or uuid.uuid4().hex[:12])

class EventBus:
    def __init__(self,max_history=10000):
        self._subs:dict[EventType|None,list[Callable]]={}
        self.history:list[Event]=[]; self.max_history=max_history
    def subscribe(self,handler,event_type:EventType|None=None):
        self._subs.setdefault(event_type,[]).append(handler); return handler
    def unsubscribe(self,handler,event_type=None):
        lst=self._subs.get(event_type,[])
        if handler in lst: lst.remove(handler); return True
        return False
    def publish(self,event:Event)->Event:
        self.history.append(event)
        if len(self.history)>self.max_history: self.history=self.history[-self.max_history:]
        for h in list(self._subs.get(event.type,[]))+list(self._subs.get(None,[])):
            h(event)
        return event
    def emit(self,event_type,timestamp=None,**kw):
        return self.publish(Event(event_type,time.time() if timestamp is None else timestamp,**kw))
    def query(self,event_type=None,track_id=None,zone=None,since=None,until=None):
        out=[]
        for e in self.history:
            if event_type and e.type!=event_type: continue
            if track_id is not None and e.track_id!=track_id: continue
            if zone and e.zone!=zone: continue
            if since is not None and e.timestamp<since: continue
            if until is not None and e.timestamp>until: continue
            out.append(e)
        return out
    def counts_by_type(self):
        counts={}
        for e in self.history: counts[e.type.value]=counts.get(e.type.value,0)+1
        return counts
    def clear(self): self.history.clear()

"""Multi-object tracker: greedy IoU + centroid association with Kalman gating.

Association is a deterministic greedy assignment over a cost matrix that
combines IoU (primary) and centroid distance (fallback gate), which keeps
behaviour reproducible without third-party solvers.
"""
from __future__ import annotations
from .config import TrackerConfig
from .events import EventBus, EventType
from .geometry import euclidean
from .kalman import Kalman2D
from .models import Detection, Track, TrackState

class ObjectTracker:
    def __init__(self,config:TrackerConfig|None=None,event_bus:EventBus|None=None):
        self.config=config or TrackerConfig()
        self.bus=event_bus or EventBus()
        self.tracks:dict[int,Track]={}
        self._kalman:dict[int,Kalman2D]={}
        self._next_id=1; self.frame_count=0
        self.stats={"created":0,"confirmed":0,"deleted":0,"matches":0}
    # -- internals ---------------------------------------------------------
    def _new_track(self,det):
        t=Track(self._next_id,det.label,created_at=det.timestamp,updated_at=det.timestamp)
        self._next_id+=1; t.add(det); self.tracks[t.track_id]=t
        if self.config.use_kalman: self._kalman[t.track_id]=Kalman2D(det.center)
        self.stats["created"]+=1
        self.bus.emit(EventType.TRACK_CREATED,det.timestamp,track_id=t.track_id,label=t.label)
        self._maybe_confirm(t,det.timestamp)
        return t
    def _maybe_confirm(self,track,ts):
        if track.state==TrackState.TENTATIVE and track.hits>=self.config.min_hits:
            track.state=TrackState.CONFIRMED; self.stats["confirmed"]+=1
            self.bus.emit(EventType.TRACK_CONFIRMED,ts,track_id=track.track_id,label=track.label)
    def _predicted_center(self,track):
        k=self._kalman.get(track.track_id)
        return k.predict_ahead(1) if k else track.last_center
    def _cost(self,track,det):
        """Return (score, ok). Higher score = better match."""
        if self.config.label_aware and track.label!=det.label: return (0.0,False)
        iou=track.last_bbox.iou(det.bbox) if track.last_bbox else 0.0
        dist=euclidean(self._predicted_center(track),det.center)
        if iou>=self.config.iou_threshold:
            return (1.0+iou-dist/10000.0,True)
        if dist<=self.config.max_distance:
            return (1.0-dist/(self.config.max_distance+1.0),True)
        return (0.0,False)
    # -- public API --------------------------------------------------------
    def update(self,detections,timestamp=None):
        """Process one frame of detections; return active tracks."""
        self.frame_count+=1
        ts=timestamp if timestamp is not None else (detections[0].timestamp if detections else float(self.frame_count))
        active=[t for t in self.tracks.values() if t.state!=TrackState.DELETED]
        pairs=[]
        for t in active:
            for di,det in enumerate(detections):
                score,ok=self._cost(t,det)
                if ok: pairs.append((score,t.track_id,di))
        pairs.sort(reverse=True)
        matched_tracks=set(); matched_dets=set()
        for score,tid,di in pairs:
            if tid in matched_tracks or di in matched_dets: continue
            matched_tracks.add(tid); matched_dets.add(di)
            track=self.tracks[tid]; det=detections[di]
            prev_ts=track.updated_at
            track.add(det); self.stats["matches"]+=1
            if track.state==TrackState.LOST: track.state=TrackState.CONFIRMED
            k=self._kalman.get(tid)
            if k: k.predict(max(0.0,det.timestamp-prev_ts) or 1.0); k.update(det.center)
            self._maybe_confirm(track,det.timestamp)
        for di,det in enumerate(detections):
            if di not in matched_dets: self._new_track(det)
        for t in list(self.tracks.values()):
            if t.track_id in matched_tracks or t.state==TrackState.DELETED: continue
            # freshly created this frame have hits>=1 and updated_at==ts; skip them
            if t.updated_at>=ts and t.hits>=1 and self.frame_count>0 and t.misses==0 and t.created_at==ts:
                continue
            t.misses+=1
            if t.misses>self.config.max_age:
                t.state=TrackState.DELETED; self.stats["deleted"]+=1
                self.bus.emit(EventType.TRACK_DELETED,ts,track_id=t.track_id,label=t.label)
            elif t.state==TrackState.CONFIRMED:
                t.state=TrackState.LOST
                self.bus.emit(EventType.TRACK_LOST,ts,track_id=t.track_id,label=t.label)
        self.bus.emit(EventType.FRAME_PROCESSED,ts,data={"detections":len(detections),
                      "active":len(self.active_tracks())})
        return self.active_tracks()
    def active_tracks(self,confirmed_only=False):
        out=[t for t in self.tracks.values() if t.is_active]
        if confirmed_only: out=[t for t in out if t.is_confirmed]
        return sorted(out,key=lambda t:t.track_id)
    def all_tracks(self): return sorted(self.tracks.values(),key=lambda t:t.track_id)
    def get(self,track_id): return self.tracks.get(track_id)
    def remove(self,track_id):
        t=self.tracks.pop(track_id,None); self._kalman.pop(track_id,None); return t
    def reset(self):
        self.tracks.clear(); self._kalman.clear(); self._next_id=1; self.frame_count=0
        self.stats={"created":0,"confirmed":0,"deleted":0,"matches":0}
    def summary(self):
        return {"frames":self.frame_count,"tracks_total":len(self.tracks),
                "active":len(self.active_tracks()),"confirmed":len(self.active_tracks(True)),
                **self.stats}

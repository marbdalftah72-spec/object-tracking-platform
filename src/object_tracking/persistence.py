"""Persistence: JSON snapshots, JSONL detection streams, CSV export."""
from __future__ import annotations
import csv, json, os
from .models import Track, Detection, Frame
from .events import Event

def _ensure_parent(path):
    parent=os.path.dirname(os.path.abspath(path)); os.makedirs(parent,exist_ok=True)

def save_tracks(tracks,path):
    _ensure_parent(path)
    payload={"version":1,"tracks":[t.to_dict() for t in tracks]}
    with open(path,"w",encoding="utf-8") as f: json.dump(payload,f,indent=2)
    return path
def load_tracks(path):
    with open(path,encoding="utf-8") as f: payload=json.load(f)
    return [Track.from_dict(d) for d in payload.get("tracks",[])]
def save_events(events,path):
    _ensure_parent(path)
    with open(path,"w",encoding="utf-8") as f:
        json.dump({"version":1,"events":[e.to_dict() for e in events]},f,indent=2)
    return path
def load_events(path):
    with open(path,encoding="utf-8") as f: payload=json.load(f)
    return [Event.from_dict(d) for d in payload.get("events",[])]
def save_snapshot(snapshot,path):
    _ensure_parent(path)
    with open(path,"w",encoding="utf-8") as f: json.dump(snapshot,f,indent=2,default=str)
    return path
def load_snapshot(path):
    with open(path,encoding="utf-8") as f: return json.load(f)
def write_detections_jsonl(detections,path):
    _ensure_parent(path)
    with open(path,"w",encoding="utf-8") as f:
        for d in detections: f.write(json.dumps(d.to_dict())+"\n")
    return path
def read_detections_jsonl(path):
    out=[]
    with open(path,encoding="utf-8") as f:
        for line in f:
            line=line.strip()
            if line: out.append(Detection.from_dict(json.loads(line)))
    return out
def export_tracks_csv(tracks,path):
    _ensure_parent(path); rows=0
    with open(path,"w",newline="",encoding="utf-8") as f:
        w=csv.writer(f)
        w.writerow(["track_id","label","frame_id","timestamp","x","y","width","height","confidence"])
        for t in tracks:
            for d in t.detections:
                w.writerow([t.track_id,t.label,d.frame_id,d.timestamp,
                            d.bbox.x,d.bbox.y,d.bbox.width,d.bbox.height,d.confidence]); rows+=1
    return rows
def export_summary_csv(summary,path):
    _ensure_parent(path)
    with open(path,"w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["key","value"])
        for k in sorted(summary): w.writerow([k,summary[k]])
    return path
def load_frames_json(path):
    with open(path,encoding="utf-8") as f: payload=json.load(f)
    frames=payload.get("frames",payload if isinstance(payload,list) else [])
    return [Frame.from_dict(d) for d in frames]

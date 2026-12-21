"""Input validation and sanitisation. Raises ValidationError with details."""
from __future__ import annotations
import math, re
from .models import Detection, BoundingBox, Frame

class ValidationError(ValueError):
    def __init__(self,message,field=None):
        super().__init__(message); self.field=field; self.message=message
    def to_dict(self): return {"error":self.message,"field":self.field}

_LABEL_RE=re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _\-./]*$")

def validate_label(label):
    if not isinstance(label,str) or not label.strip():
        raise ValidationError("label must be a non-empty string","label")
    if len(label)>64: raise ValidationError("label too long (max 64)","label")
    if not _LABEL_RE.match(label.strip()):
        raise ValidationError("label contains unsupported characters","label")
    return label.strip()

def sanitize_label(label):
    s=re.sub(r"[^A-Za-z0-9 _\-./]","",str(label)).strip()
    return s[:64] or "unknown"

def validate_bbox(bbox,frame_w=None,frame_h=None,allow_outside=True):
    if not isinstance(bbox,BoundingBox): raise ValidationError("bbox must be BoundingBox","bbox")
    if bbox.width<=0 or bbox.height<=0: raise ValidationError("bbox size must be positive","bbox")
    if not allow_outside and frame_w and frame_h:
        if bbox.x<0 or bbox.y<0 or bbox.x2>frame_w or bbox.y2>frame_h:
            raise ValidationError("bbox outside frame","bbox")
    return True

def validate_detection(det,frame_w=None,frame_h=None):
    if not isinstance(det,Detection): raise ValidationError("expected Detection","detection")
    validate_label(det.label); validate_bbox(det.bbox,frame_w,frame_h)
    if not math.isfinite(det.timestamp) or det.timestamp<0:
        raise ValidationError("timestamp must be finite and >= 0","timestamp")
    if det.frame_id<0: raise ValidationError("frame_id must be >= 0","frame_id")
    if not 0<=det.confidence<=1: raise ValidationError("confidence in [0,1]","confidence")
    return True

def validate_frame(frame):
    if not isinstance(frame,Frame): raise ValidationError("expected Frame","frame")
    for d in frame.detections: validate_detection(d,frame.width,frame.height)
    return True

def validate_detection_dict(d):
    """Validate a raw dict (e.g. from JSON) before constructing objects."""
    if not isinstance(d,dict): raise ValidationError("detection must be an object")
    for k in ("frame_id","timestamp","bbox","label"):
        if k not in d: raise ValidationError(f"missing field: {k}",k)
    bbox=d["bbox"]
    if not isinstance(bbox,dict): raise ValidationError("bbox must be an object","bbox")
    for k in ("x","y","width","height"):
        if k not in bbox: raise ValidationError(f"missing bbox field: {k}",f"bbox.{k}")
        if not isinstance(bbox[k],(int,float)) or not math.isfinite(bbox[k]):
            raise ValidationError(f"bbox.{k} must be a finite number",f"bbox.{k}")
    if bbox["width"]<=0 or bbox["height"]<=0:
        raise ValidationError("bbox width/height must be positive","bbox")
    validate_label(d["label"])
    conf=d.get("confidence",1.0)
    if not isinstance(conf,(int,float)) or not 0<=conf<=1:
        raise ValidationError("confidence in [0,1]","confidence")
    return True

def collect_errors(items,validator):
    errors=[]
    for i,item in enumerate(items):
        try: validator(item)
        except ValidationError as e: errors.append({"index":i,**e.to_dict()})
    return errors

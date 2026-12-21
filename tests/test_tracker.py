import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from object_tracking.models import BoundingBox, Detection, TrackState
from object_tracking.config import TrackerConfig, FilterConfig, PlatformConfig
from object_tracking.tracker import ObjectTracker
from object_tracking.detection import DetectionFilter, non_max_suppression, group_by_label, top_k
from object_tracking.events import EventBus, EventType
from object_tracking.validation import (ValidationError, validate_label, sanitize_label,
                                        validate_detection_dict, collect_errors)

def det(fid,x,y,label="person",conf=0.95):
    return Detection(fid,fid/10.0,BoundingBox(x,y,50,50),label,conf)

class TestTracker(unittest.TestCase):
    def test_creates_and_confirms(self):
        tr=ObjectTracker(TrackerConfig(min_hits=3))
        for i in range(4): active=tr.update([det(i,100+i*5,100)])
        self.assertEqual(len(active),1); self.assertTrue(active[0].is_confirmed)
        self.assertEqual(active[0].hits,4)
    def test_two_objects_stay_separate(self):
        tr=ObjectTracker(TrackerConfig(min_hits=1))
        for i in range(10):
            active=tr.update([det(i,100+i*5,100),det(i,900-i*5,600,"vehicle")])
        self.assertEqual(len(active),2)
        self.assertEqual({t.label for t in active},{"person","vehicle"})
    def test_label_aware_no_cross_match(self):
        tr=ObjectTracker(TrackerConfig(min_hits=1,label_aware=True))
        tr.update([det(0,100,100,"person")])
        tr.update([det(1,102,100,"vehicle")])
        self.assertEqual(len(tr.all_tracks()),2)
    def test_track_deleted_after_max_age(self):
        tr=ObjectTracker(TrackerConfig(min_hits=1,max_age=2))
        tr.update([det(0,100,100)])
        for i in range(1,6): tr.update([],timestamp=i/10.0)
        self.assertEqual(tr.all_tracks()[0].state,TrackState.DELETED)
    def test_events_emitted(self):
        bus=EventBus(); tr=ObjectTracker(TrackerConfig(min_hits=2),bus)
        for i in range(3): tr.update([det(i,100+i*5,100)])
        types=bus.counts_by_type()
        self.assertEqual(types.get("track_created"),1)
        self.assertEqual(types.get("track_confirmed"),1)
    def test_reset(self):
        tr=ObjectTracker(); tr.update([det(0,0,0)]); tr.reset()
        self.assertEqual(tr.all_tracks(),[]); self.assertEqual(tr.frame_count,0)
    def test_summary(self):
        tr=ObjectTracker(TrackerConfig(min_hits=1)); tr.update([det(0,0,0)])
        s=tr.summary(); self.assertEqual(s["created"],1); self.assertEqual(s["active"],1)
    def test_far_detection_new_track(self):
        tr=ObjectTracker(TrackerConfig(min_hits=1,max_distance=50))
        tr.update([det(0,0,0)]); tr.update([det(1,1500,900)])
        self.assertEqual(len(tr.all_tracks()),2)

class TestDetectionFilter(unittest.TestCase):
    def test_nms_suppresses_overlap(self):
        dets=[det(0,0,0,conf=0.9),det(0,2,2,conf=0.8),det(0,500,500,conf=0.7)]
        kept=non_max_suppression(dets,0.5)
        self.assertEqual(len(kept),2); self.assertEqual(kept[0].confidence,0.9)
    def test_nms_label_aware(self):
        dets=[det(0,0,0,"person",0.9),det(0,0,0,"vehicle",0.8)]
        self.assertEqual(len(non_max_suppression(dets,0.5,label_aware=True)),2)
        self.assertEqual(len(non_max_suppression(dets,0.5,label_aware=False)),1)
    def test_filter_confidence_and_label(self):
        f=DetectionFilter(FilterConfig(min_confidence=0.5,allowed_labels=["person"]))
        kept=f.apply([det(0,0,0,"person",0.9),det(0,300,0,"person",0.2),
                      det(0,600,0,"vehicle",0.9)],apply_nms=False)
        self.assertEqual(len(kept),1); self.assertEqual(f.stats["dropped_confidence"],1)
        self.assertEqual(f.stats["dropped_label"],1)
    def test_group_and_topk(self):
        dets=[det(0,0,0,"person",0.9),det(0,100,0,"vehicle",0.8),det(0,200,0,"person",0.7)]
        self.assertEqual(len(group_by_label(dets)["person"]),2)
        self.assertEqual(top_k(dets,2)[0].confidence,0.9)

class TestConfigValidation(unittest.TestCase):
    def test_config_presets(self):
        self.assertLess(TrackerConfig.strict().max_age,TrackerConfig.lenient().max_age)
    def test_config_roundtrip(self):
        c=PlatformConfig.from_dict(PlatformConfig().to_dict())
        self.assertEqual(c.frame_width,1920)
    def test_config_invalid(self):
        with self.assertRaises(ValueError): TrackerConfig(iou_threshold=2)
        with self.assertRaises(ValueError): FilterConfig(min_confidence=-1)
    def test_validate_label(self):
        self.assertEqual(validate_label(" person "),"person")
        with self.assertRaises(ValidationError): validate_label("")
        with self.assertRaises(ValidationError): validate_label("bad<label>")
    def test_sanitize_label(self):
        self.assertEqual(sanitize_label("per<son>"),"person")
        self.assertEqual(sanitize_label("!!!"),"unknown")
    def test_validate_detection_dict(self):
        good={"frame_id":0,"timestamp":0.0,"label":"person","confidence":0.9,
              "bbox":{"x":0,"y":0,"width":10,"height":10}}
        self.assertTrue(validate_detection_dict(good))
        bad=dict(good); bad["bbox"]={"x":0,"y":0,"width":-1,"height":10}
        with self.assertRaises(ValidationError): validate_detection_dict(bad)
        with self.assertRaises(ValidationError): validate_detection_dict({"frame_id":0})
    def test_collect_errors(self):
        errs=collect_errors(["person","", "vehicle"],validate_label)
        self.assertEqual(len(errs),1); self.assertEqual(errs[0]["index"],1)

if __name__=="__main__": unittest.main()

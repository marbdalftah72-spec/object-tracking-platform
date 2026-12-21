import sys, os, unittest, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from object_tracking.models import Point, BoundingBox, Detection, Track, Frame, TrackState
from object_tracking import geometry as g
from object_tracking.kalman import Kalman2D

class TestModels(unittest.TestCase):
    def test_point_distance(self): self.assertAlmostEqual(Point(0,0).distance_to(Point(3,4)),5)
    def test_point_midpoint(self): self.assertEqual(Point(0,0).midpoint(Point(2,4)),Point(1,2))
    def test_bbox_center_area(self):
        b=BoundingBox(10,20,40,60); self.assertEqual(b.center,Point(30,50)); self.assertEqual(b.area,2400)
    def test_bbox_invalid_size(self):
        with self.assertRaises(ValueError): BoundingBox(0,0,0,10)
    def test_bbox_iou_identical(self): self.assertEqual(BoundingBox(0,0,10,10).iou(BoundingBox(0,0,10,10)),1.0)
    def test_bbox_iou_disjoint(self): self.assertEqual(BoundingBox(0,0,10,10).iou(BoundingBox(20,20,10,10)),0.0)
    def test_bbox_iou_half(self):
        self.assertAlmostEqual(BoundingBox(0,0,10,10).iou(BoundingBox(5,0,10,10)),50/150)
    def test_bbox_contains_point(self):
        b=BoundingBox(0,0,10,10); self.assertTrue(b.contains_point(Point(5,5)))
        self.assertFalse(b.contains_point(Point(15,5)))
    def test_bbox_from_corners(self):
        b=BoundingBox.from_corners(10,10,30,50); self.assertEqual((b.width,b.height),(20,40))
    def test_bbox_expand_scale_clamp(self):
        b=BoundingBox(10,10,20,20)
        self.assertEqual(b.expand(5).width,30); self.assertEqual(b.scale(2).width,40)
        self.assertEqual(BoundingBox(-5,-5,20,20).clamp(100,100).x,0)
    def test_detection_validation(self):
        with self.assertRaises(ValueError):
            Detection(0,0.0,BoundingBox(0,0,10,10),"person",1.5)
        with self.assertRaises(ValueError):
            Detection(0,0.0,BoundingBox(0,0,10,10),"  ",0.9)
    def test_detection_roundtrip(self):
        d=Detection(3,1.5,BoundingBox(1,2,3,4),"vehicle",0.8)
        d2=Detection.from_dict(d.to_dict())
        self.assertEqual(d2.label,"vehicle"); self.assertEqual(d2.bbox,d.bbox)
    def test_track_lifecycle_fields(self):
        t=Track(1,"person"); t.add(Detection(0,0.0,BoundingBox(0,0,10,10),"person",0.9))
        t.add(Detection(1,1.0,BoundingBox(5,0,10,10),"person",0.7))
        self.assertEqual(t.hits,2); self.assertAlmostEqual(t.mean_confidence(),0.8)
        self.assertEqual(t.age,1.0)
    def test_frame_labels(self):
        f=Frame(0,0.0); f.add(Detection(0,0,BoundingBox(0,0,10,10),"person"))
        f.add(Detection(0,0,BoundingBox(20,0,10,10),"vehicle"))
        self.assertEqual(f.labels(),["person","vehicle"])

class TestGeometry(unittest.TestCase):
    def test_distances(self):
        a,b=Point(0,0),Point(3,4)
        self.assertEqual(g.euclidean(a,b),5); self.assertEqual(g.manhattan(a,b),7)
        self.assertEqual(g.chebyshev(a,b),4)
    def test_centroid(self): self.assertEqual(g.centroid([Point(0,0),Point(2,2)]),Point(1,1))
    def test_velocity_speed(self):
        self.assertEqual(g.velocity(Point(0,0),Point(10,0),2),(5.0,0.0))
        self.assertEqual(g.speed(Point(0,0),Point(3,4),1),5.0)
    def test_heading(self):
        self.assertAlmostEqual(g.heading_degrees(Point(0,0),Point(1,0)),0)
        self.assertAlmostEqual(g.heading_degrees(Point(0,0),Point(0,1)),90)
    def test_point_in_polygon(self):
        sq=[Point(0,0),Point(10,0),Point(10,10),Point(0,10)]
        self.assertTrue(g.point_in_polygon(Point(5,5),sq))
        self.assertFalse(g.point_in_polygon(Point(20,5),sq))
        self.assertEqual(g.polygon_area(sq),100)
    def test_path_and_displacement(self):
        pts=[Point(0,0),Point(3,4),Point(6,8)]
        self.assertEqual(g.path_length(pts),10); self.assertEqual(g.displacement(pts),10)
    def test_smooth_and_interpolate(self):
        self.assertEqual(g.interpolate(Point(0,0),Point(10,10),0.5),Point(5,5))
        self.assertEqual(len(g.smooth_points([Point(i,i) for i in range(5)],3)),5)
    def test_angle_between(self):
        self.assertAlmostEqual(g.angle_between((1,0),(0,1)),90)
        self.assertAlmostEqual(g.angle_between((1,0),(1,0)),0)

class TestKalman(unittest.TestCase):
    def test_predict_static(self):
        k=Kalman2D(Point(10,10)); self.assertEqual(k.predict(1),Point(10,10))
    def test_update_moves_toward_measurement(self):
        k=Kalman2D(Point(0,0)); k.update(Point(10,0))
        self.assertGreater(k.position.x,0); self.assertLess(k.position.x,10)
    def test_learns_velocity(self):
        k=Kalman2D(Point(0,0))
        for i in range(1,15): k.predict(1); k.update(Point(i*5,0))
        self.assertGreater(k.velocity[0],2)
        self.assertGreater(k.predict_ahead(2).x,k.position.x)
    def test_reset(self):
        k=Kalman2D(Point(0,0)); k.update(Point(50,50)); k.reset(Point(1,1))
        self.assertEqual(k.position,Point(1,1)); self.assertEqual(k.velocity,(0.0,0.0))

if __name__=="__main__": unittest.main()

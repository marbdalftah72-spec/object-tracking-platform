import sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from object_tracking.models import Point, BoundingBox, Detection, Track
from object_tracking.zones import Zone, CountingLine, ZoneManager
from object_tracking.events import EventBus, EventType
from object_tracking.trajectory import TrajectoryAnalyzer
from object_tracking import analytics as an

def make_track(tid=1,label="person",pts=((0,0),(10,0),(20,0),(30,0))):
    t=Track(tid,label)
    for i,(x,y) in enumerate(pts):
        t.add(Detection(i,float(i),BoundingBox(x,y,10,10),label,0.9))
    return t

class TestZones(unittest.TestCase):
    def test_rect_zone_contains(self):
        z=Zone.rectangle("a",0,0,100,100)
        self.assertTrue(z.contains(Point(50,50))); self.assertFalse(z.contains(Point(150,50)))
        self.assertEqual(z.area,10000)
    def test_polygon_zone(self):
        z=Zone.from_polygon("tri",[(0,0),(100,0),(0,100)])
        self.assertTrue(z.contains(Point(10,10))); self.assertFalse(z.contains(Point(90,90)))
    def test_zone_label_filter(self):
        z=Zone.rectangle("a",0,0,100,100,labels=["person"])
        self.assertTrue(z.contains(Point(5,5),"person"))
        self.assertFalse(z.contains(Point(5,5),"vehicle"))
    def test_enter_exit_and_dwell(self):
        bus=EventBus(); zm=ZoneManager(bus)
        zm.add_zone(Zone.rectangle("a",0,0,100,100))
        zm.update_track(1,"person",Point(50,50),0.0)
        self.assertEqual(zm.current_occupancy()["a"],1)
        zm.update_track(1,"person",Point(500,50),5.0)
        self.assertEqual(zm.current_occupancy()["a"],0)
        self.assertAlmostEqual(zm.total_dwell("a"),5.0)
        self.assertEqual(bus.counts_by_type().get("zone_enter"),1)
        self.assertEqual(bus.counts_by_type().get("zone_exit"),1)
    def test_counting_line(self):
        line=CountingLine("mid",Point(100,0),Point(100,100))
        self.assertIsNotNone(line.crossed(Point(50,50),Point(150,50)))
        self.assertIsNone(line.crossed(Point(50,50),Point(60,50)))
    def test_line_counts_via_manager(self):
        zm=ZoneManager(); zm.add_line(CountingLine("mid",Point(100,0),Point(100,100)))
        zm.update_track(1,"person",Point(50,50),0.0)
        zm.update_track(1,"person",Point(150,50),1.0)
        self.assertEqual(zm.line_counts["mid"]["total"],1)

class TestTrajectoryAnalytics(unittest.TestCase):
    def test_straight_trajectory(self):
        a=TrajectoryAnalyzer(make_track())
        self.assertAlmostEqual(a.total_distance(),30)
        self.assertAlmostEqual(a.mean_speed(),10)
        self.assertAlmostEqual(a.straightness(),1.0)
        self.assertEqual(a.direction_changes(),0)
    def test_turning_trajectory(self):
        a=TrajectoryAnalyzer(make_track(pts=((0,0),(10,0),(10,10),(10,20))))
        self.assertGreaterEqual(a.direction_changes(45),1)
        self.assertLess(a.straightness(),1.0)
    def test_stationary(self):
        a=TrajectoryAnalyzer(make_track(pts=((5,5),(6,5),(5,6))))
        self.assertTrue(a.is_stationary(5))
    def test_counts_and_share(self):
        tracks=[make_track(1,"person"),make_track(2,"person"),make_track(3,"vehicle")]
        self.assertEqual(an.counts_by_label(tracks),{"person":2,"vehicle":1})
        self.assertAlmostEqual(an.label_share(tracks)["person"],2/3,places=3)
    def test_heatmap(self):
        grid=an.heatmap([make_track()],100,100,cols=2,rows=2)
        self.assertEqual(sum(sum(r) for r in grid),4)
        self.assertTrue(an.heatmap_hotspots(grid))
    def test_speed_and_confidence_stats(self):
        tracks=[make_track()]
        self.assertAlmostEqual(an.speed_statistics(tracks)["mean"],10)
        self.assertAlmostEqual(an.confidence_statistics(tracks)["mean"],0.9)
        self.assertEqual(an.dwell_statistics(tracks)["max"],3.0)
    def test_analytics_summary_keys(self):
        s=an.analytics_summary([make_track()])
        for k in ("tracks","counts_by_label","speed","dwell","confidence","heatmap_hotspots"):
            self.assertIn(k,s)
    def test_empty_analytics(self):
        s=an.analytics_summary([])
        self.assertEqual(s["tracks"],0); self.assertEqual(s["speed"]["count"],0)

class TestEvents(unittest.TestCase):
    def test_bus_subscribe_query(self):
        bus=EventBus(); seen=[]
        bus.subscribe(seen.append,EventType.ZONE_ENTER)
        bus.emit(EventType.ZONE_ENTER,1.0,track_id=7,zone="a")
        bus.emit(EventType.ZONE_EXIT,2.0,track_id=7,zone="a")
        self.assertEqual(len(seen),1)
        self.assertEqual(len(bus.query(track_id=7)),2)
        self.assertEqual(len(bus.query(since=1.5)),1)
    def test_event_roundtrip(self):
        bus=EventBus(); e=bus.emit(EventType.TRACK_CREATED,1.0,track_id=3,label="person")
        from object_tracking.events import Event
        e2=Event.from_dict(e.to_dict()); self.assertEqual(e2.track_id,3)

if __name__=="__main__": unittest.main()

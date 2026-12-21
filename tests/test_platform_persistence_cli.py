import sys, os, unittest, tempfile, json, io, contextlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from object_tracking import TrackingPlatform, __version__
from object_tracking.simulation import generate_frames, circular_scene
from object_tracking import persistence as ps
from object_tracking.reporting import build_report, report_text, report_markdown, report_json
from object_tracking.cli import main as cli_main

class TestPlatform(unittest.TestCase):
    def test_demo_scene_tracks_four_objects(self):
        p=TrackingPlatform(); p.process_frames(generate_frames(40))
        self.assertEqual(len(p.all_tracks()),4)
        self.assertEqual(p.frames_processed,40)
        self.assertEqual(len(p.tracks(confirmed_only=True)),4)
    def test_zone_and_line_integration(self):
        p=TrackingPlatform()
        p.add_zone("left",0,0,960,1080); p.add_counting_line("mid",960,0,960,1080)
        p.process_frames(generate_frames(60))
        self.assertIn("left",p.zone_summary()["zones"])
        self.assertGreaterEqual(p.zone_summary()["line_counts"]["mid"]["total"],0)
        self.assertGreater(len(p.events()),0)
    def test_process_dicts(self):
        p=TrackingPlatform()
        items=[{"frame_id":0,"timestamp":0.0,"label":"person","confidence":0.9,
                "bbox":{"x":10,"y":10,"width":50,"height":50}}]
        active=p.process_dicts(items)
        self.assertEqual(len(active),1)
    def test_circular_scene_single_track(self):
        p=TrackingPlatform(); p.process_frames(circular_scene(30))
        self.assertEqual(len(p.all_tracks()),1)
        traj=p.track_trajectory(1)
        self.assertGreater(traj["distance"],100)
    def test_summary_and_report_formats(self):
        p=TrackingPlatform(); p.process_frames(generate_frames(20))
        s=p.summary(); self.assertEqual(s["frames_processed"],20)
        self.assertIn("Object Tracking Report",p.report("text"))
        self.assertIn("| Track |",p.report("markdown"))
        self.assertIn("analytics",json.loads(p.report("json")))
    def test_heatmap_shape(self):
        p=TrackingPlatform(); p.process_frames(generate_frames(10))
        grid=p.heatmap(); self.assertEqual(len(grid),9); self.assertEqual(len(grid[0]),16)
    def test_reset(self):
        p=TrackingPlatform(); p.process_frames(generate_frames(5)); p.reset()
        self.assertEqual(p.frames_processed,0); self.assertEqual(p.all_tracks(),[])

class TestPersistenceReporting(unittest.TestCase):
    def setUp(self):
        self.p=TrackingPlatform(); self.p.process_frames(generate_frames(15))
        self.tmp=tempfile.mkdtemp()
    def test_save_load_tracks(self):
        path=os.path.join(self.tmp,"tracks.json")
        self.p.save_tracks(path); loaded=ps.load_tracks(path)
        self.assertEqual(len(loaded),len(self.p.all_tracks()))
        self.assertEqual(loaded[0].label,self.p.all_tracks()[0].label)
    def test_csv_export_rows(self):
        path=os.path.join(self.tmp,"tracks.csv")
        rows=self.p.export_csv(path)
        self.assertEqual(rows,15*4)
        with open(path) as f: self.assertIn("track_id",f.readline())
    def test_snapshot_and_events(self):
        snap=os.path.join(self.tmp,"snap.json"); self.p.save_snapshot(snap)
        data=ps.load_snapshot(snap); self.assertIn("summary",data)
        ev=os.path.join(self.tmp,"events.json")
        ps.save_events(self.p.bus.history,ev)
        self.assertEqual(len(ps.load_events(ev)),len(self.p.bus.history))
    def test_jsonl_roundtrip(self):
        dets=[d for t in self.p.all_tracks() for d in t.detections]
        path=os.path.join(self.tmp,"dets.jsonl")
        ps.write_detections_jsonl(dets,path)
        self.assertEqual(len(ps.read_detections_jsonl(path)),len(dets))
    def test_report_builders(self):
        rep=build_report(self.p.all_tracks(),self.p.bus.history)
        self.assertIn("Tracks: 4",report_text(rep))
        self.assertIn("# Object Tracking Report",report_markdown(rep))
        self.assertIn("trajectories",json.loads(report_json(rep)))

class TestCLI(unittest.TestCase):
    def run_cli(self,argv):
        buf=io.StringIO()
        with contextlib.redirect_stdout(buf): code=cli_main(argv)
        return code,buf.getvalue()
    def test_version(self):
        code,out=self.run_cli(["version"])
        self.assertEqual(code,0); self.assertIn(__version__,out)
    def test_demo_text(self):
        code,out=self.run_cli(["demo","--frames","20"])
        self.assertEqual(code,0); self.assertIn("Object Tracking Report",out)
    def test_demo_json(self):
        code,out=self.run_cli(["demo","--frames","10","--format","json"])
        self.assertEqual(code,0); self.assertIn("analytics",json.loads(out))
    def test_validate_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=os.path.join(tmp,"frames.json")
            frames=[f.to_dict() for f in generate_frames(3)]
            with open(path,"w") as f: json.dump({"frames":frames},f)
            code,out=self.run_cli(["validate","--input",path])
            self.assertEqual(code,0); self.assertTrue(json.loads(out)["valid"])
            code,out=self.run_cli(["track","--input",path])
            self.assertEqual(code,0); self.assertIn("Tracks:",out)
    def test_validate_detects_bad_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=os.path.join(tmp,"bad.json")
            bad={"frames":[{"frame_id":0,"timestamp":0,"detections":[
                {"frame_id":0,"timestamp":0,"label":"person",
                 "bbox":{"x":0,"y":0,"width":-5,"height":10}}]}]}
            with open(path,"w") as f: json.dump(bad,f)
            code,out=self.run_cli(["validate","--input",path])
            self.assertEqual(code,1); self.assertFalse(json.loads(out)["valid"])

if __name__=="__main__": unittest.main()

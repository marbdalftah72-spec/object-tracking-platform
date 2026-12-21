"""Command-line interface.

Examples:
  python -m object_tracking demo --frames 60
  python -m object_tracking demo --frames 60 --format markdown
  python -m object_tracking track --input frames.json --report out.md
  python -m object_tracking validate --input frames.json
  python -m object_tracking version
"""
from __future__ import annotations
import argparse, json, sys
from . import __version__
from .api import TrackingPlatform
from .config import PlatformConfig, TrackerConfig
from .persistence import load_frames_json
from .simulation import generate_frames
from .validation import ValidationError, validate_detection_dict

def _platform(args):
    cfg=PlatformConfig(tracker=TrackerConfig(iou_threshold=args.iou,max_age=args.max_age,
                                             min_hits=args.min_hits))
    p=TrackingPlatform(cfg)
    p.add_zone("entrance",0,0,480,1080)
    p.add_zone("center",720,340,480,400)
    p.add_counting_line("midline",960,0,960,1080)
    return p

def cmd_demo(args):
    p=_platform(args)
    p.process_frames(generate_frames(args.frames))
    if args.output: p.save_snapshot(args.output)
    if args.csv: p.export_csv(args.csv)
    print(p.report(args.format),end="")
    return 0

def cmd_track(args):
    p=_platform(args)
    frames=load_frames_json(args.input)
    p.process_frames(frames)
    text=p.report(args.format)
    if args.report:
        with open(args.report,"w",encoding="utf-8") as f: f.write(text)
        print(f"Wrote report to {args.report} ({len(frames)} frames, "
              f"{len(p.all_tracks())} tracks)")
    else:
        print(text,end="")
    if args.output: p.save_snapshot(args.output)
    if args.csv: p.export_csv(args.csv)
    return 0

def cmd_validate(args):
    with open(args.input,encoding="utf-8") as f: payload=json.load(f)
    frames=payload.get("frames",payload if isinstance(payload,list) else [])
    errors=[]; total=0
    for fi,frame in enumerate(frames):
        for di,det in enumerate(frame.get("detections",[])):
            total+=1
            try: validate_detection_dict(det)
            except ValidationError as e:
                errors.append({"frame":fi,"detection":di,**e.to_dict()})
    print(json.dumps({"detections":total,"errors":errors,"valid":not errors},indent=2))
    return 0 if not errors else 1

def cmd_version(args):
    print(f"object-tracking-platform {__version__}")
    return 0

def build_parser():
    parser=argparse.ArgumentParser(prog="object-tracking",
        description="Object Tracking Platform: multi-object tracking, zones, analytics.")
    sub=parser.add_subparsers(dest="command",required=True)
    def common(sp):
        sp.add_argument("--iou",type=float,default=0.3)
        sp.add_argument("--max-age",type=int,default=30)
        sp.add_argument("--min-hits",type=int,default=3)
        sp.add_argument("--format",choices=["text","markdown","json"],default="text")
        sp.add_argument("--output",help="write JSON snapshot to this path")
        sp.add_argument("--csv",help="write track CSV to this path")
    demo=sub.add_parser("demo",help="run the built-in synthetic scene")
    demo.add_argument("--frames",type=int,default=60); common(demo); demo.set_defaults(func=cmd_demo)
    track=sub.add_parser("track",help="track detections from a frames JSON file")
    track.add_argument("--input",required=True); track.add_argument("--report")
    common(track); track.set_defaults(func=cmd_track)
    val=sub.add_parser("validate",help="validate a frames JSON file")
    val.add_argument("--input",required=True); val.set_defaults(func=cmd_validate)
    ver=sub.add_parser("version",help="print version"); ver.set_defaults(func=cmd_version)
    return parser

def main(argv=None):
    args=build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (OSError,ValueError,KeyError) as exc:
        print(f"error: {exc}",file=sys.stderr); return 2

if __name__=="__main__":
    raise SystemExit(main())

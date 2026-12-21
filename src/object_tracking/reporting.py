"""Human-readable reporting in text, Markdown and JSON forms."""
from __future__ import annotations
import json
from .analytics import analytics_summary
from .trajectory import analyze_tracks

def build_report(tracks,events=None,zone_summary=None,frame_w=1920,frame_h=1080):
    return {"analytics":analytics_summary(tracks,frame_w,frame_h),
            "trajectories":analyze_tracks(tracks),
            "events_by_type":_event_counts(events or []),
            "zones":zone_summary or {}}
def _event_counts(events):
    counts={}
    for e in events:
        key=e.type.value if hasattr(e,"type") else str(e.get("type"))
        counts[key]=counts.get(key,0)+1
    return counts
def report_json(report,indent=2): return json.dumps(report,indent=indent,default=str)
def report_text(report):
    a=report["analytics"]; lines=[]
    lines.append("Object Tracking Report"); lines.append("="*24)
    lines.append(f"Tracks: {a['tracks']}")
    lines.append(f"Counts by label: {a['counts_by_label']}")
    lines.append(f"Mean track length: {a['mean_track_length']}")
    lines.append(f"Speed mean/max: {a['speed']['mean']} / {a['speed']['max']}")
    lines.append(f"Confidence mean: {a['confidence']['mean']}")
    lines.append(f"Events: {report.get('events_by_type',{})}")
    if report.get("zones"): lines.append(f"Zones: {report['zones']}")
    lines.append(""); lines.append("Trajectories:")
    for t in report["trajectories"]:
        lines.append(f"  #{t['track_id']} {t['label']}: {t['points']} pts, "
                     f"distance={t['distance']}, mean_speed={t['mean_speed']}, "
                     f"duration={t['duration']}s")
    return "\n".join(lines)+"\n"
def report_markdown(report):
    a=report["analytics"]; lines=["# Object Tracking Report","",
        f"- **Tracks:** {a['tracks']}",
        f"- **Counts by label:** {a['counts_by_label']}",
        f"- **Mean track length:** {a['mean_track_length']}",
        f"- **Speed (mean/max):** {a['speed']['mean']} / {a['speed']['max']}",
        f"- **Events:** {report.get('events_by_type',{})}","",
        "| Track | Label | Points | Distance | Mean speed | Duration |",
        "|---|---|---|---|---|---|"]
    for t in report["trajectories"]:
        lines.append(f"| {t['track_id']} | {t['label']} | {t['points']} | "
                     f"{t['distance']} | {t['mean_speed']} | {t['duration']} |")
    return "\n".join(lines)+"\n"
def write_report(report,path,fmt="text"):
    renderers={"text":report_text,"markdown":report_markdown,"md":report_markdown,"json":report_json}
    if fmt not in renderers: raise ValueError(f"unknown format: {fmt}")
    with open(path,"w",encoding="utf-8") as f: f.write(renderers[fmt](report))
    return path

#!/usr/bin/env python3
"""One-command iteration runner: render clay turnarounds + compare + archive.

Example (run from the blender-model repository root):

    "F:/jayhooncse/character-production/_scrapped-2026-12-24/blender-model/pixal3d_work/facefit-venv/Scripts/python.exe" \\
        reconstruction/qa/run_iteration.py --char jay

Outputs a new numbered folder under:
    reconstruction/qa/runs/<char>/iter_<NN>/
        renders/                 {char}_{view}_clay.png (+ optional _wire.png) + render_meta.json
        compare/                 per-view side-by-side / overlay / edges / silhouette (+ landmarks) sheets
        logs/render.log          full Blender log
        logs/compare.log         full compare.py log
        metrics.json             machine-readable metrics
        contact_sheet.png        5-column summary sheet (reference | clay | overlay | edges | silhouette)
        iteration.json           provenance: commands, blend, frame, summary, timings

The script only uses the standard library itself, so it can be launched with any
Python; it calls Blender for rendering and the image Python (cv2/numpy/scipy)
for compare.py.  Blender and image-Python paths can be overridden with
--blender / --image-python or env QA_BLENDER / QA_IMAGE_PYTHON.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

QA_DIR = Path(__file__).resolve().parent
ROOT = QA_DIR.parents[1]                      # .../blender-model
DEFAULT_BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
DEFAULT_IMAGE_PYTHON = (r"F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model"
                        r"\pixal3d_work\facefit-venv\Scripts\python.exe")
DEFAULT_RENDER_VIEWS = "front,threequarter,side,side_left,side_right,back"
DEFAULT_COMPARE_VIEWS = "front,threequarter,side,back"


def parse_args(argv):
    p = argparse.ArgumentParser(description="Render + evaluate one head iteration.")
    p.add_argument("--char", required=True, help="Character name (jay / sunghoon / ...).")
    p.add_argument("--blend", default=None,
                   help="Head .blend [default: reconstruction/facefit/<char>/state_fitted.blend].")
    p.add_argument("--iter", dest="iter_no", type=int, default=None,
                   help="Iteration number [default: next free number under runs/<char>/].")
    p.add_argument("--force", action="store_true", help="Replace an existing iter_<NN> directory.")
    p.add_argument("--out-root", default=None, help="Override runs root [default: reconstruction/qa/runs].")
    p.add_argument("--views", default=None,
                   help=f"Render views [default config or {DEFAULT_RENDER_VIEWS}].")
    p.add_argument("--compare-views", default=None,
                   help=f"Reference views to compare [default config or {DEFAULT_COMPARE_VIEWS}].")
    p.add_argument("--resolution", type=int, default=1024, help="Render resolution [default: 1024].")
    p.add_argument("--samples", type=int, default=32, help="Cycles samples [default: 32].")
    p.add_argument("--wireframe", action="store_true", help="Also render wireframe passes.")
    p.add_argument("--device", choices=["auto", "cpu", "gpu"], default="auto", help="Cycles device [default: auto].")
    p.add_argument("--engine", choices=["auto", "cycles", "eevee"], default="auto", help="Render engine [default: auto/cycles].")
    p.add_argument("--center", nargs=3, type=float, metavar=("X", "Y", "Z"), default=None,
                   help="Explicit head centre in metres (locks framing). Omit for auto framing.")
    p.add_argument("--ortho-scale", type=float, default=None,
                   help="Explicit orthographic square side in metres (locks framing). Omit for auto framing.")
    p.add_argument("--margin", type=float, default=None, help="Auto-frame margin fraction per side [default 0.07].")
    p.add_argument("--side-orientation", choices=["left", "right", "auto"], default=None,
                   help="Profile/three-quarter side [default: config or automatic].")
    p.add_argument("--threequarter-angle", type=float, default=None, help="Three-quarter yaw degrees [default: config or 35].")
    p.add_argument("--no-body-clip", action="store_true", help="Pass through to render_views.py.")
    p.add_argument("--include", action="append", default=[], help="Pass through to render_views.py (repeatable).")
    p.add_argument("--exclude", action="append", default=[], help="Pass through to render_views.py (repeatable).")
    p.add_argument("--exclude-regex", default=None, help="Pass through to render_views.py.")
    p.add_argument("--landmarks", default=None,
                   help="Landmark JSON [default: landmarks/<char>.json, if present].")
    p.add_argument("--refs", default=None, help="Reference views root [default: references/views].")
    p.add_argument("--work-size", type=int, default=None, help="Compare canvas size [default: 768].")
    p.add_argument("--edge-tol", type=float, default=None, help="Compare edge tolerance px [default: 2].")
    p.add_argument("--blender", default=os.environ.get("QA_BLENDER", DEFAULT_BLENDER), help="Blender executable.")
    p.add_argument("--image-python", default=os.environ.get("QA_IMAGE_PYTHON", DEFAULT_IMAGE_PYTHON),
                   help="Python with cv2/numpy/scipy for compare.py.")
    p.add_argument("--dry-run", action="store_true", help="Print commands and paths without executing.")
    p.add_argument("--quiet", action="store_true", help="Do not echo subprocess logs to stdout.")
    return p.parse_args(argv)


def load_config():
    cfg_path = QA_DIR / "qa_config.json"
    if cfg_path.exists():
        try:
            return json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[run_iteration] warning: could not parse {cfg_path}: {exc}", file=sys.stderr)
    return {}


def next_iteration_number(runs_char_dir):
    nums = []
    if runs_char_dir.exists():
        for p in runs_char_dir.iterdir():
            m = re.fullmatch(r"iter_(\d+)", p.name)
            if p.is_dir() and m:
                nums.append(int(m.group(1)))
    return (max(nums) + 1) if nums else 1


def run_logged(cmd, log_path, quiet=False):
    log_path.parent.mkdir(parents=True, exist_ok=True)
    printable = " ".join(f'"{c}"' if (" " in str(c) and not str(c).startswith("-")) else str(c) for c in cmd)
    with open(log_path, "w", encoding="utf-8", errors="replace") as lf:
        lf.write(f"$ {printable}\n\n")
        lf.flush()
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace", bufsize=1)
        for line in proc.stdout:
            lf.write(line)
            lf.flush()
            if not quiet:
                sys.stdout.write(line)
                sys.stdout.flush()
        rc = proc.wait()
        lf.write(f"\n[exit code {rc}]\n")
    return rc


def main(argv):
    args = parse_args(argv)
    t0 = time.time()
    cfg = load_config()
    char = args.char.strip()
    char_cfg = (cfg.get("characters") or {}).get(char, {}) or {}

    blend = Path(args.blend).expanduser().resolve() if args.blend else (ROOT / "reconstruction" / "facefit" / char / "state_fitted.blend")
    if not blend.exists():
        raise SystemExit(f"run_iteration.py: blend not found: {blend}\n"
                         f"Pass --blend PATH or run FaceFit first so {blend} exists.")

    runs_root = Path(args.out_root).expanduser().resolve() if args.out_root else (QA_DIR / "runs")
    runs_char = runs_root / char
    iter_no = args.iter_no if args.iter_no is not None else next_iteration_number(runs_char)
    if iter_no < 1:
        raise SystemExit("--iter must be >= 1")
    iter_dir = runs_char / f"iter_{iter_no:02d}"
    # Validate destination now; create/remove it only after the dry-run check.
    if iter_dir.exists() and iter_dir.resolve().parent != runs_char.resolve():
        raise SystemExit("refusing to touch a directory outside runs/<char>")
    if iter_dir.exists() and not args.force and not args.dry_run:
        raise SystemExit(f"run_iteration.py: {iter_dir} already exists. Use --iter N for another number or --force to replace it.")
    renders_dir = iter_dir / "renders"
    compare_dir = iter_dir / "compare"
    logs_dir = iter_dir / "logs"

    views = args.views or cfg.get("views") or DEFAULT_RENDER_VIEWS
    compare_views = args.compare_views or cfg.get("compare_views") or DEFAULT_COMPARE_VIEWS
    resolution = args.resolution if args.resolution is not None else int(cfg.get("resolution", 1024))
    samples = args.samples if args.samples is not None else int(cfg.get("samples", 32))
    wireframe = bool(args.wireframe or cfg.get("wireframe", False))
    side_orientation = args.side_orientation or char_cfg.get("side_orientation") or "auto"
    tq_angle = args.threequarter_angle if args.threequarter_angle is not None else char_cfg.get("threequarter_angle_deg")
    margin = args.margin if args.margin is not None else char_cfg.get("margin")
    center = args.center if args.center is not None else char_cfg.get("center")
    ortho_scale = args.ortho_scale if args.ortho_scale is not None else char_cfg.get("ortho_scale_m")

    blender = str(Path(args.blender))
    if not Path(blender).exists():
        # Allow a bare command name on PATH as a fallback.
        if shutil.which(args.blender):
            blender = shutil.which(args.blender)
        else:
            raise SystemExit(f"run_iteration.py: Blender executable not found: {blender}")
    image_python = str(Path(args.image_python))
    if not Path(image_python).exists():
        if shutil.which(args.image_python):
            image_python = shutil.which(args.image_python)
        else:
            print(f"[run_iteration] warning: configured image Python not found ({image_python}); using {sys.executable}", file=sys.stderr)
            image_python = sys.executable

    render_script = QA_DIR / "render_views.py"
    compare_script = QA_DIR / "compare.py"

    # ---- Build render command ----
    render_cmd = [blender, "-b", str(blend), "--python-exit-code", "1", "-P", str(render_script), "--",
                  "--char", char, "--out", str(renders_dir), "--views", views,
                  "--resolution", str(resolution), "--samples", str(samples),
                  "--engine", args.engine, "--device", args.device,
                  "--side-orientation", str(side_orientation)]
    if wireframe:
        render_cmd.append("--wireframe")
    if center is not None:
        render_cmd += ["--center", *[str(x) for x in center]]
    if ortho_scale is not None:
        render_cmd += ["--ortho-scale", str(ortho_scale)]
    if margin is not None:
        render_cmd += ["--margin", str(margin)]
    if tq_angle is not None:
        render_cmd += ["--threequarter-angle", str(tq_angle)]
    if args.no_body_clip:
        render_cmd.append("--no-body-clip")
    for name in args.include:
        render_cmd += ["--include", name]
    for name in args.exclude:
        render_cmd += ["--exclude", name]
    if args.exclude_regex:
        render_cmd += ["--exclude-regex", args.exclude_regex]

    # ---- Build compare command ----
    compare_cmd = [image_python, str(compare_script), "--char", char, "--renders", str(renders_dir),
                   "--out", str(compare_dir), "--views", compare_views,
                   "--json", str(iter_dir / "metrics.json"),
                   "--contact-sheet", str(iter_dir / "contact_sheet.png")]
    if args.refs:
        compare_cmd += ["--refs", str(Path(args.refs).expanduser().resolve())]
    if args.landmarks:
        compare_cmd += ["--landmarks", str(Path(args.landmarks).expanduser().resolve())]
    if args.work_size is not None:
        compare_cmd += ["--work-size", str(args.work_size)]
    if args.edge_tol is not None:
        compare_cmd += ["--edge-tol", str(args.edge_tol)]
    if args.quiet:
        compare_cmd.append("--quiet")

    if args.dry_run:
        print("ITER_DIR", iter_dir)
        print("RENDER_CMD", subprocess.list2cmdline(render_cmd))
        print("COMPARE_CMD", subprocess.list2cmdline(compare_cmd))
        return 0

    if iter_dir.exists():
        shutil.rmtree(iter_dir)
    iter_dir.mkdir(parents=True, exist_ok=False)

    print(f"[run_iteration] {char} iter_{iter_no:02d} -> {iter_dir}", flush=True)
    print(f"[run_iteration] blend: {blend}", flush=True)
    print(f"[run_iteration] step 1/2: rendering views ({views}) ...", flush=True)
    rc = run_logged(render_cmd, logs_dir / "render.log", quiet=args.quiet)
    if rc != 0:
        print(f"[run_iteration] RENDER FAILED (exit {rc}); see {logs_dir / 'render.log'}", file=sys.stderr)
        return rc
    render_meta_path = renders_dir / "render_meta.json"
    if not render_meta_path.exists():
        print(f"[run_iteration] RENDER FAILED: render_meta.json was not written; see {logs_dir / 'render.log'}", file=sys.stderr)
        return 1

    print(f"[run_iteration] step 2/2: comparing with references ...", flush=True)
    rc = run_logged(compare_cmd, logs_dir / "compare.log", quiet=args.quiet)
    if rc != 0:
        print(f"[run_iteration] COMPARE FAILED (exit {rc}); see {logs_dir / 'compare.log'}", file=sys.stderr)
        return rc
    metrics_path = iter_dir / "metrics.json"
    if not metrics_path.exists():
        print("[run_iteration] COMPARE FAILED: metrics.json was not written", file=sys.stderr)
        return 1

    render_meta = json.loads(render_meta_path.read_text(encoding="utf-8"))
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    summary = metrics.get("summary", {})
    st = blend.stat()
    iteration = {
        "tool": "reconstruction/qa/run_iteration.py",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "character": char,
        "iteration": int(iter_no),
        "iteration_label": f"iter_{iter_no:02d}",
        "blend": str(blend),
        "blend_size_bytes": int(st.st_size),
        "blend_mtime_unix": float(st.st_mtime),
        "frame": render_meta.get("frame"),
        "side_orientation": render_meta.get("side_orientation"),
        "threequarter_angle_deg": render_meta.get("threequarter_angle_deg"),
        "render": render_meta.get("render"),
        "isolation": {
            "included_objects": render_meta.get("isolation", {}).get("included_objects"),
            "body_like_objects": render_meta.get("isolation", {}).get("body_like_objects"),
            "excluded_objects": render_meta.get("isolation", {}).get("excluded_objects"),
        },
        "landmarks_file_present": bool(metrics.get("landmarks_file", {}).get("present")),
        "summary": summary,
        "warnings": metrics.get("warnings", []),
        "disclaimer": metrics.get("disclaimer"),
        "artifacts": {
            "renders_dir": "renders",
            "compare_dir": "compare",
            "render_meta": "renders/render_meta.json",
            "metrics_json": "metrics.json",
            "contact_sheet": "contact_sheet.png",
            "render_log": "logs/render.log",
            "compare_log": "logs/compare.log",
        },
        "metrics_json_absolute": str(metrics_path),
        "contact_sheet_absolute": str(iter_dir / "contact_sheet.png"),
        "render_seconds": render_meta.get("total_render_seconds"),
        "compare_seconds": metrics.get("elapsed_seconds"),
        "commands": {
            "render": render_cmd,
            "compare": compare_cmd,
            "shell_render": subprocess.list2cmdline(render_cmd),
            "shell_compare": subprocess.list2cmdline(compare_cmd),
        },
    }
    (iter_dir / "iteration.json").write_text(json.dumps(iteration, indent=2), encoding="utf-8")

    print("", flush=True)
    print(f"[run_iteration] DONE {char} iter_{iter_no:02d} in {time.time() - t0:.1f}s", flush=True)
    print(f"  dir        : {iter_dir}", flush=True)
    print(f"  frame      : {render_meta.get('frame', {}).get('mode')} center={render_meta.get('frame', {}).get('center')} ortho_scale={render_meta.get('frame', {}).get('ortho_scale')}", flush=True)
    print(f"  silhouette : mean IoU={fnum(summary.get('mean_silhouette_iou'))} across {summary.get('views_evaluated')}", flush=True)
    print(f"  edges      : mean Canny F1={fnum(summary.get('mean_edge_f1'))} (P={fnum(summary.get('mean_edge_precision'))} R={fnum(summary.get('mean_edge_recall'))})", flush=True)
    if summary.get("mean_landmark_error_norm_iod") is not None:
        print(f"  landmarks  : mean={fnum(summary.get('mean_landmark_error_norm_iod'), 4)} IOD (RMS {fnum(summary.get('mean_landmark_rms_norm_iod'), 4)} IOD) views={summary.get('landmark_views_evaluated')}", flush=True)
    else:
        print(f"  landmarks  : not evaluated (file present={bool(metrics.get('landmarks_file', {}).get('present'))}; see warnings)", flush=True)
    print(f"  metrics    : {metrics_path}", flush=True)
    print(f"  sheet      : {iter_dir / 'contact_sheet.png'}", flush=True)
    print("  NOTE: geometric similarity metrics only - NOT artistic approval.", flush=True)
    return 0


def fnum(v, nd=4):
    if v is None:
        return "n/a"
    try:
        return f"{float(v):.{nd}f}"
    except Exception:
        return str(v)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        print("[run_iteration] interrupted", file=sys.stderr)
        sys.exit(130)

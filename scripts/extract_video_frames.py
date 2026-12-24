"""Extract distinct static keyframes from a local SxS account screen recording.

  python scripts/extract_video_frames.py <video.mp4> [--out data/video_frames] [--fps 2] [--diff 6.0]

Supports either OpenCV (cv2) or ffmpeg + Pillow. Skips near-duplicate frames so a
60-second recording collapses cleanly into ~15-35 crisp frames ready for importing.
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile


def extract_with_cv2(video: str, out_dir: str, sample_fps: float, diff_thresh: float) -> list[dict]:
    import cv2
    import numpy as np

    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        raise SystemExit(f"Could not open video: {video}")
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, int(round(src_fps / max(0.25, sample_fps))))

    saved = []
    prev_small = None
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            t_sec = idx / src_fps
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            small = cv2.resize(gray, (96, 96)).astype(np.float32)
            diff = 999.0 if prev_small is None else float(np.mean(np.abs(small - prev_small)))
            if diff >= diff_thresh:
                fname = f"frame_{len(saved) + 1:03d}_{t_sec:06.1f}s.png"
                cv2.imwrite(os.path.join(out_dir, fname), frame)
                saved.append({"file": fname, "time_s": round(t_sec, 2), "diff": round(diff, 2)})
                prev_small = small
        idx += 1
    cap.release()
    return saved


def extract_with_ffmpeg(video: str, out_dir: str, sample_fps: float, diff_thresh: float) -> list[dict]:
    from PIL import Image, ImageChops, ImageStat

    tmp = tempfile.mkdtemp(prefix="sxs_vid_")
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-i", video, "-vf", f"fps={sample_fps}", os.path.join(tmp, "raw_%04d.png")],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        raw_files = sorted(f for f in os.listdir(tmp) if f.endswith(".png"))
        saved = []
        prev_small = None
        for i, rf in enumerate(raw_files):
            path = os.path.join(tmp, rf)
            im = Image.open(path)
            small = im.convert("L").resize((96, 96))
            if prev_small is None:
                diff = 999.0
            else:
                d_im = ImageChops.difference(small, prev_small)
                diff = float(ImageStat.Stat(d_im).mean[0])
            if diff >= diff_thresh:
                t_sec = i / max(0.25, sample_fps)
                fname = f"frame_{len(saved) + 1:03d}_{t_sec:06.1f}s.png"
                shutil.copy2(path, os.path.join(out_dir, fname))
                saved.append({"file": fname, "time_s": round(t_sec, 2), "diff": round(diff, 2)})
                prev_small = small
        return saved
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="Path to local MP4/WebM screen recording")
    ap.add_argument("--out", default="data/video_frames", help="Output folder for unique keyframes")
    ap.add_argument("--fps", type=float, default=2.0, help="Sampling rate in frames/second")
    ap.add_argument("--diff", type=float, default=6.0, help="Minimum mean pixel diff (0-255) to keep a frame")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    for f in os.listdir(args.out):
        if f.startswith("frame_") and f.endswith(".png"):
            os.remove(os.path.join(args.out, f))

    try:
        import cv2  # noqa: F401
        saved = extract_with_cv2(args.video, args.out, args.fps, args.diff)
        backend = "cv2"
    except ImportError:
        if not shutil.which("ffmpeg"):
            raise SystemExit("Need either opencv-python (cv2) or ffmpeg + Pillow installed.")
        saved = extract_with_ffmpeg(args.video, args.out, args.fps, args.diff)
        backend = "ffmpeg"

    manifest = {"video": os.path.abspath(args.video), "backend": backend, "frames": saved}
    with open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"Extracted {len(saved)} distinct keyframe(s) using {backend} -> {args.out}")


if __name__ == "__main__":
    main()

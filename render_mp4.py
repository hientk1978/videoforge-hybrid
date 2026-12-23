import json
import subprocess
import sys
from pathlib import Path


def escape_srt_path(p: Path) -> str:
    return str(p.resolve()).replace("\\", "\\\\").replace(":", "\\:")


def format_srt_time(sec: float) -> str:
    ms = int(round((sec - int(sec)) * 1000))
    if ms == 1000:
        sec += 1
        ms = 0
    total = int(sec)
    h = total // 3600
    m = (total % 3600) // 60
    s = total % 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(scenes: list, srt_path: Path) -> None:
    cursor = 0.0
    blocks = []
    for i, sc in enumerate(scenes, 1):
        dur = float(sc["duration"])
        start, end = cursor, cursor + dur
        caption = str(sc.get("caption", "")).strip()
        blocks.append(f"{i}\n{format_srt_time(start)} --> {format_srt_time(end)}\n{caption}\n")
        cursor = end
    srt_path.write_text("\n".join(blocks), encoding="utf-8")


def main(proj_file: str, out_file: str = "output_h264.mp4") -> None:
    proj_path = Path(proj_file)
    base_dir = proj_path.parent
    proj = json.loads(proj_path.read_text(encoding="utf-8"))

    w = int(proj["resolution"]["width"])
    h = int(proj["resolution"]["height"])
    fps = int(proj["resolution"]["fps"])
    scenes = proj["scenes"]

    work = Path("_build")
    work.mkdir(exist_ok=True)

    seg_paths = []
    for idx, sc in enumerate(scenes):
        dur = float(sc["duration"])
        frames = max(1, int(round(dur * fps)))
        img_path = Path(sc["image_path"])
        if not img_path.is_absolute():
            img_path = base_dir / img_path
        if not img_path.exists():
            raise FileNotFoundError(f"Missing image for scene {idx + 1}: {img_path}")

        seg = work / f"seg_{idx:03d}.mp4"
        motion = sc.get("motion", "zoom-in")
        if motion == "zoom-in":
            z_expr = f"1+0.10*on/{frames}"
        elif motion == "zoom-out":
            z_expr = f"1.10-0.10*on/{frames}"
        else:
            z_expr = "1"

        vf = (
            f"scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},"
            f"zoompan=z='{z_expr}':d={frames}:s={w}x{h}:fps={fps},"
            f"format=yuv420p"
        )
        subprocess.run([
            "ffmpeg", "-y", "-loop", "1", "-i", str(img_path),
            "-vf", vf, "-t", str(dur),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast",
            str(seg)
        ], check=True)
        seg_paths.append(seg)

    concat_list = work / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in seg_paths),
        encoding="utf-8"
    )
    merged = work / "merged.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-c", "copy", str(merged)
    ], check=True)

    srt_path = work / "subs.srt"
    build_srt(scenes, srt_path)

    sub_filter = (
        f"subtitles='{escape_srt_path(srt_path)}':"
        "force_style='FontName=DejaVu Sans,FontSize=18,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,Outline=2,MarginV=90'"
    )

    voice = proj.get("audio", {}).get("voice_path")
    cmd = ["ffmpeg", "-y", "-i", str(merged)]
    if voice:
        voice_path = Path(voice)
        if not voice_path.is_absolute():
            voice_path = base_dir / voice_path
        if not voice_path.exists():
            raise FileNotFoundError(f"Missing voice audio: {voice_path}")
        cmd += ["-i", str(voice_path), "-map", "0:v", "-map", "1:a", "-shortest"]

    cmd += [
        "-vf", sub_filter,
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
        "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        out_file
    ]
    subprocess.run(cmd, check=True)
    print("Done:", out_file)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python render_mp4.py project.json [output_h264.mp4]")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "output_h264.mp4")

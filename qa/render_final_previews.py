"""Render Codex pet previews by cropping animation cells from the encoded v2 atlas."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont


CELL_WIDTH = 192
CELL_HEIGHT = 208
ATLAS_SIZE = (8 * CELL_WIDTH, 11 * CELL_HEIGHT)
VIDEO_SCALE = 2
VIDEO_FPS = 100
PREVIEW_BACKGROUND = (245, 241, 234)


def crop_frame(atlas: Image.Image, row: int, column: int) -> Image.Image:
    left = column * CELL_WIDTH
    top = row * CELL_HEIGHT
    return atlas.crop((left, top, left + CELL_WIDTH, top + CELL_HEIGHT))


def composite(sprite: Image.Image, scale: int = 1) -> Image.Image:
    if scale != 1:
        size = (CELL_WIDTH * scale, CELL_HEIGHT * scale)
        sprite = sprite.resize(size, Image.Resampling.LANCZOS)
    background = Image.new("RGB", sprite.size, PREVIEW_BACKGROUND)
    background.paste(sprite, (0, 0), sprite)
    return background


def save_mp4(frames: list[Image.Image], durations: list[int], output: Path) -> None:
    writer = imageio_ffmpeg.write_frames(
        str(output),
        (CELL_WIDTH * VIDEO_SCALE, CELL_HEIGHT * VIDEO_SCALE),
        fps=VIDEO_FPS,
        codec="libx264",
        quality=8,
        output_params=["-movflags", "+faststart"],
    )
    writer.send(None)
    try:
        for frame, duration in zip(frames, durations, strict=True):
            rgb = composite(frame, VIDEO_SCALE).tobytes()
            for _ in range(round(duration * VIDEO_FPS / 1000)):
                writer.send(rgb)
    finally:
        writer.close()


def save_stills(rows: dict[str, list[Image.Image]], output: Path) -> None:
    examples = [
        ("Resting", "idle", 0),
        ("Drinking", "running", 2),
        ("Peeking", "look-row-9", 4),
        ("Greeting", "waving", 2),
        ("Jumping", "jumping", 2),
    ]
    band_height = 32
    stills = Image.new(
        "RGB",
        (len(examples) * CELL_WIDTH, CELL_HEIGHT + band_height),
        PREVIEW_BACKGROUND,
    )
    draw = ImageDraw.Draw(stills)
    font = ImageFont.load_default(size=17)
    for column, (label, state, index) in enumerate(examples):
        x = column * CELL_WIDTH
        stills.paste(composite(rows[state][index]), (x, 0))
        draw.text(
            (x + CELL_WIDTH // 2, CELL_HEIGHT + band_height // 2),
            label,
            font=font,
            fill=(50, 46, 41),
            anchor="mm",
        )
    stills.save(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atlas", type=Path)
    parser.add_argument("--scripts-dir", required=True, type=Path)
    parser.add_argument("--qa-dir", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()

    scripts_dir = args.scripts_dir.resolve()
    sys.path.insert(0, str(scripts_dir))
    from render_animation_previews import ROW_DURATIONS, save_preview

    frames_root = args.qa_dir / "final-frames"
    output_dir = args.qa_dir / "previews-final"
    output_dir.mkdir(parents=True, exist_ok=True)
    row_counts = {state: len(durations) for state, durations in ROW_DURATIONS.items()}
    row_counts.update({"look-row-9": 8, "look-row-10": 8})

    with Image.open(args.atlas) as encoded:
        if encoded.size != ATLAS_SIZE:
            raise SystemExit(f"Expected a v2 atlas at {ATLAS_SIZE}, got {encoded.size}")
        atlas = encoded.convert("RGBA")

    rows = {}
    for row, (state, count) in enumerate(row_counts.items()):
        state_dir = frames_root / state
        state_dir.mkdir(parents=True, exist_ok=True)
        frames = []
        for column in range(count):
            frame = crop_frame(atlas, row, column)
            if not frame.getchannel("A").getbbox():
                raise SystemExit(f"Empty required frame at row {row}, column {column}")
            frame.save(state_dir / f"{column:02}.png")
            frames.append(frame)
        rows[state] = frames

    neutral = crop_frame(atlas, 0, 6)
    if neutral.getchannel("A").getbbox():
        neutral.save(frames_root / "neutral.png")

    subprocess.run(
        [
            sys.executable,
            str(scripts_dir / "render_animation_previews.py"),
            "--frames-root",
            str(frames_root),
            "--output-dir",
            str(output_dir),
        ],
        check=True,
    )

    all_frames = [frame for state in ROW_DURATIONS for frame in rows[state]]
    all_durations = [duration for durations in ROW_DURATIONS.values() for duration in durations]
    idle_jump = rows["idle"][-2:] + rows["jumping"] + rows["idle"][:2]
    idle_jump_durations = ROW_DURATIONS["idle"][-2:] + ROW_DURATIONS["jumping"] + ROW_DURATIONS["idle"][:2]
    look_frames = rows["look-row-9"] + rows["look-row-10"]
    save_preview(all_frames, all_durations, output_dir / "all-states.gif")
    save_preview(idle_jump, idle_jump_durations, output_dir / "idle-jump-idle.gif")
    save_preview(look_frames, [130] * len(look_frames), output_dir / "look-loop.gif")
    save_mp4(all_frames, all_durations, output_dir / "all-states.mp4")
    save_stills(rows, output_dir / "still-frames.png")


if __name__ == "__main__":
    main()

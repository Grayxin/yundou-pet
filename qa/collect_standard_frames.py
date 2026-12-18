import json
import shutil
from pathlib import Path

root = Path("qa")
states = (
    "idle", "running-right", "running-left", "waving", "jumping",
    "failed", "waiting", "running", "review",
)
output_dir = root / "frames"
output_dir.mkdir(exist_ok=True)
rows = []
for state in states:
    source = root / "rows" / state / "frames"
    manifest = json.loads((source / "frames-manifest.json").read_text(encoding="utf-8-sig"))
    row = next(row for row in manifest["rows"] if row["state"] == state)
    state_dir = output_dir / state
    state_dir.mkdir(exist_ok=True)
    for item in row["frames"]:
        frame = Path(item)
        shutil.copyfile(frame, state_dir / frame.name)
    rows.append({**row, "frames": [str((state_dir / Path(item).name).resolve()) for item in row["frames"]]})
(output_dir / "frames-manifest.json").write_text(json.dumps({"ok": True, "rows": rows}, indent=2), encoding="utf-8")

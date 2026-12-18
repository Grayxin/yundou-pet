import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

manifest = Path("imagegen-jobs.json")
jobs = json.loads(manifest.read_text(encoding="utf-8-sig"))
state, source = sys.argv[1:]
source = Path(source)
job = next(job for job in jobs["jobs"] if job["id"] == state)
with Image.open(source) as image:
    metadata = {"width": image.width, "height": image.height, "mode": image.mode, "encoded_bytes": source.stat().st_size}
job.update(status="complete", source_path=source.as_posix(), completed_at=datetime.now(timezone.utc).isoformat(), metadata=metadata)
manifest.write_text(json.dumps(jobs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

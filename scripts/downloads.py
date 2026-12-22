"""Build stable downloads from verified files only."""
from pathlib import Path
import csv
import io
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1] / "data"
with ZipFile(root / "china-rates.zip", "w") as archive:
    for path in sorted(root.glob("*.csv")) + [root / "manifest.json"]:
        if path.name != "insurance-focus.csv":
            archive.writestr(ZipInfo(path.name), path.read_bytes(), ZIP_DEFLATED)

buffer = io.StringIO(newline="")
writer = csv.writer(buffer)
keys = "date indicator value unit source source_url collection_time verification_status notes".split()
writer.writerow(keys)
for name in ("insurance_research_history","china_govt_bond_monthly"):
    with (root / (name + ".csv")).open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            writer.writerow([row[k] for k in keys])
(root / "insurance-focus.csv").write_bytes(buffer.getvalue().encode("utf-8-sig"))

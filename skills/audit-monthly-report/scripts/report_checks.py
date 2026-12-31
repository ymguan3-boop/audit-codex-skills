"""Read-only inventory and arithmetic checks for monthly report source data."""
import argparse
import hashlib
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

EXTENSIONS = {".pdf", ".xlsx", ".xls", ".csv", ".docx", ".doc", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".txt"}
def manifest(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError("source folder does not exist")
    result = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in EXTENSIONS or p.is_symlink():
            continue
        # Output and OCR caches are not source evidence.
        if any("OCR" in part.upper() or part in {"_work", "work"} for part in p.relative_to(root).parts[:-1]):
            continue
        h = hashlib.sha256()
        with p.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        result.append({"relative_path": p.relative_to(root).as_posix(), "size": p.stat().st_size, "sha256": h.hexdigest()})
    return result

def amount(raw, unit):
    if raw is None or not str(raw).strip():
        return None
    d = Decimal(str(raw).replace(",", "").strip())
    if not d.is_finite():
        raise ValueError("non-finite amount")
    d *= {"元": 1, "千元": 1000}[unit]
    if d != d.to_integral_value():
        raise ValueError("fractional NTD; verify source units")
    return int(d)

def check(unit, reserve, annual, allocation, executed, arranged=None):
    r, a, al, ex, ar = [amount(x, unit) for x in (reserve, annual, allocation, executed, arranged)]
    rate = (Decimal(ex) / Decimal(al) * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if al not in (None, 0) and ex is not None else None
    return {
        "reserve_ntd": r, "annual_ntd": a,
        "available_ntd": r + a if r is not None and a is not None else None,
        "allocation_ntd": al, "executed_ntd": ex, "arranged_ntd": ar,
        "execution_rate_percent": str(rate) if rate is not None else None,
        "under_80_percent": rate < 80 if rate is not None else None,
        "allocation_exceeds_arranged": al > ar if al is not None and ar is not None else None,
        "notes": "Arithmetic only; verify source, reporting period and portal rules. Blank means unknown, not zero."
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    m = sub.add_parser("manifest")
    m.add_argument("folder")
    c = sub.add_parser("check")
    c.add_argument("--unit", required=True, choices=["元", "千元"])
    for x in ("reserve", "annual", "allocation", "executed", "arranged"):
        c.add_argument("--" + x)
    args = parser.parse_args()
    try:
        obj = manifest(args.folder) if args.command == "manifest" else check(args.unit, args.reserve, args.annual, args.allocation, args.executed, args.arranged)
    except (OSError, ValueError, InvalidOperation) as e:
        parser.error(str(e))
    print(json.dumps(obj, ensure_ascii=True, indent=2))
if __name__ == "__main__":
    main()

"""Read-only bus entry check for project-owned script variables and triggers.

Reuses audit's plain CFG/OSC reader. No inferred declarations, engine fallback
or script execution. Run against each *extracted* candidate or overlay tree.
"""
import argparse
import json
from pathlib import Path
import re
import sys

import audit


def inspect_entry(root, bus, prefixes, triggers=(), encoding="utf-8-sig"):
    """Resolve exactly the lists loaded by this entry. Names are case insensitive."""
    scan = audit.Audit(root, bus, encoding)
    scan.entry()
    scan.scripts()
    prefixes = tuple(dict.fromkeys(p.lower() for p in prefixes))
    if not prefixes or any(not p for p in prefixes):
        raise ValueError("specify at least one nonempty project prefix")
    counts = {}
    for prefix in prefixes:
        counts[prefix] = {}
        for kind in ("num", "str"):
            refs = {key for key in scan.refs[kind] if key.startswith(prefix)}
            counts[prefix][kind] = len(refs)
            for key in sorted(refs - scan.defs[kind]):
                path, line = scan.refs[kind][key]
                scan.note("ERROR", "UNDECLARED_" + kind.upper(), path, line, key)
        if not sum(counts[prefix].values()):
            scan.note("ERROR", "NO_REFERENCES", scan.bus, 0, prefix)
    for trigger in triggers:
        if trigger.lower() not in scan.defs["trigger"]:
            scan.note("ERROR", "MISSING_TRIGGER", scan.bus, 0, trigger)
    return dict(entry=scan.key(scan.bus), references=counts, findings=scan.findings)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="extracted content root containing Vehicles")
    parser.add_argument("--vehicle", required=True, help="one folder name directly under Vehicles")
    parser.add_argument("--prefix", action="append", required=True, help="repeat for each local namespace")
    parser.add_argument("--trigger", action="append", default=[], help="repeat for each required trigger")
    parser.add_argument("--encoding", default="utf-8-sig")
    arg = parser.parse_args(argv)
    root = arg.root.resolve()
    if not re.fullmatch(r"[^/\\:]+", arg.vehicle) or arg.vehicle in (".", ".."):
        parser.error("expected a single vehicle folder name")
    try:
        folder = (root / "Vehicles" / arg.vehicle).resolve(strict=True)
        folder.relative_to(root)
        buses = sorted(p for p in folder.iterdir() if p.suffix.lower() == ".bus" and p.is_file())
        if not buses:
            parser.error("no .bus entry")
        status = 0
        for bus in buses:
            row = inspect_entry(root, bus, arg.prefix, arg.trigger, arg.encoding)
            print(json.dumps(row, ensure_ascii=False))
            if any(f["severity"] == "ERROR" for f in row["findings"]):
                status = 1
            elif row["findings"] and not status:
                status = 2
        return status
    except (OSError, ValueError, LookupError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())

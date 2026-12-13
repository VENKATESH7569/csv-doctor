import argparse
import csv
import json
from pathlib import Path
from zipfile import BadZipFile

from .cleaner import clean, load
from .diagnosis import CHOICES, EXAMPLE, plan, profile, script


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--apply", nargs="+", choices=CHOICES, default=[])
    args = parser.parse_args()
    try:
        data, name = (
            (EXAMPLE, "example.csv")
            if args.example
            else (args.input.read_bytes(), args.input.name)
        )
        frame = load(data, name)
        report = profile(frame)
        actions = plan(report, args.apply)
        outputs = {
            "report.json": json.dumps(report, indent=2),
            "clean.py": script(actions),
            "cleaned.csv": clean(frame, actions).to_csv(index=False),
        }
        if args.example:
            outputs["example.csv"] = EXAMPLE.decode()
        if any((args.out / k).exists() for k in outputs):
            parser.error("Output files already exist. Choose a new directory.")
        args.out.mkdir(exist_ok=True, parents=True)
        for k, v in outputs.items():
            (args.out / k).write_text(v, encoding="utf-8")
        print(
            f"{report['rows']} rows; {len(report['issues'])} findings. Outputs: {args.out}"
        )
    except (ValueError, OSError, csv.Error, BadZipFile) as exc:
        parser.exit(2, f"csv-doctor: {exc}\n")

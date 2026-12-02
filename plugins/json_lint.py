from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DESCRIPTION = "Validate JSON files and report syntax errors with line and column numbers"


def register(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--path",
        default=".",
        help="JSON file or directory to scan (default: current directory)",
    )


def find_json_files(directory: Path) -> tuple[list[Path], list[str]]:
    """Find JSON files recursively without following symbolic links."""
    json_files = []
    errors = []
    pending = [directory]

    while pending:
        current = pending.pop()

        try:
            entries = sorted(current.iterdir(), key=lambda item: item.name)
        except OSError as exc:
            errors.append(f"{current}: {exc}")
            continue

        for entry in entries:
            try:
                if entry.is_symlink():
                    continue

                if entry.is_dir():
                    pending.append(entry)
                elif entry.is_file() and entry.suffix.lower() == ".json":
                    json_files.append(entry)

            except OSError as exc:
                errors.append(f"{entry}: {exc}")

    return sorted(json_files), errors


def validate_json_file(file_path: Path) -> bool:
    """Validate one JSON file and report its result."""
    try:
        content = file_path.read_text(encoding="utf-8")
        json.loads(content)

    except json.JSONDecodeError as exc:
        print(
            f"[INVALID] {file_path}: "
            f"line {exc.lineno}, column {exc.colno}: {exc.msg}"
        )
        return False

    except (OSError, UnicodeError) as exc:
        print(f"[ERROR] {file_path}: {exc}", file=sys.stderr)
        return False

    print(f"[VALID] {file_path}")
    return True


def run(args: argparse.Namespace) -> int:
    target = Path(args.path).expanduser()

    if target.is_symlink():
        print(f"[ERROR] Symbolic links are not supported: {target}", file=sys.stderr)
        return 1

    if not target.exists():
        print(f"[ERROR] Path does not exist: {target}", file=sys.stderr)
        return 1

    if target.is_file():
        files = [target]
        scan_errors = []

    elif target.is_dir():
        files, scan_errors = find_json_files(target)

    else:
        print(f"[ERROR] Not a regular file or directory: {target}", file=sys.stderr)
        return 1

    for error in scan_errors:
        print(f"[ERROR] Could not scan: {error}", file=sys.stderr)

    if not files:
        print(f"No JSON files found in: {target}")
        return 1 if scan_errors else 0

    valid_count = 0
    invalid_count = 0

    for file_path in files:
        if validate_json_file(file_path):
            valid_count += 1
        else:
            invalid_count += 1

    print("\nJSON Validation Summary")
    print("-" * 30)
    print(f"Total files : {len(files)}")
    print(f"Valid files : {valid_count}")
    print(f"Invalid files: {invalid_count}")

    if invalid_count or scan_errors:
        return 1

    return 0

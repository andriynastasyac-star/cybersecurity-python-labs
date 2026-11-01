import argparse
import hashlib
import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class FileInfo:
    path: str
    sha256: str
    size: int
    modified: str


def scan_directory(directory, ignored_paths=None):
    files = {}
    ignored_paths = ignored_paths or set()

    for path in Path(directory).rglob("*"):
        if not path.is_file():
            continue

        if path.resolve() in ignored_paths:
            continue

        content = path.read_bytes()
        sha256 = hashlib.sha256(content).hexdigest()

        modified = datetime.fromtimestamp(
            path.stat().st_mtime,
            tz=timezone.utc,
        ).isoformat(timespec="seconds")

        files[str(path)] = FileInfo(
            str(path),
            sha256,
            len(content),
            modified,
        )

    return files


def generate(directory, baseline_path):
    ignored_paths = {
        Path(baseline_path).resolve(),
        Path("labs/lab02/data/fim_audit.log").resolve(),
    }

    files = scan_directory(
        directory,
        ignored_paths=ignored_paths,
    )

    data = [asdict(info) for info in files.values()]
    Path(baseline_path).write_text(json.dumps(data, indent=2), encoding="utf-8")

    print(f"Еталон створено: {baseline_path} (файлів: {len(files)})")


def check(directory, baseline_path, log_file):
    """Порівнює поточний стан директорії з еталоном."""
    logging.basicConfig(
        filename=log_file,
        level=logging.WARNING,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    print(f"[INFO] Loading baseline file: {baseline_path}")
    saved = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
    old_files = {item["path"]: FileInfo(**item) for item in saved}

    print(f"[INFO] Scanning directory: {directory}")

    ignored_paths = {
        Path(baseline_path).resolve(),
        Path(log_file).resolve(),
    }

    new_files = scan_directory(
        directory,
        ignored_paths=ignored_paths,
    )

    modified = []
    created = []
    deleted = []

    for path, old in old_files.items():
        if path not in new_files:
            deleted.append(path)
        elif new_files[path].sha256 != old.sha256:
            modified.append(path)

    for path in new_files:
        if path not in old_files:
            created.append(path)

    unchanged = len(old_files) - len(modified) - len(deleted)
    print("\n=== File Integrity Inspection Summary ===")
    print(f"Total monitored files : {len(new_files)}")
    print(f"Unchanged files       : {unchanged}")
    print(f"Modified files        : {len(modified)}")
    print(f"Created files         : {len(created)}")
    print(f"Deleted files         : {len(deleted)}")

    if not (modified or created or deleted):
        print("\nВсе гаразд, змін не виявлено.")
        return

    print("\n=== Detected Anomalies ===")
    for path in modified:
        print(f"[MODIFIED] {path}")
        print(f"  Expected SHA-256 : {old_files[path].sha256}")
        print(f"  Actual SHA-256   : {new_files[path].sha256}")
        logger.warning("MODIFIED %s", path)

    for path in created:
        print(f"[CREATED]  {path} (Size: {new_files[path].size} B)")
        logger.warning("CREATED %s", path)

    for path in deleted:
        print(f"[DELETED]  {path}")
        logger.warning("DELETED %s", path)

    print(f"\n[WARNING] Security alerts detected! Check audit log at {log_file}")


def main():
    parser = argparse.ArgumentParser(description="File Integrity Monitor")
    parser.add_argument("--dir", required=True, help="яку директорію перевіряти")
    parser.add_argument("--baseline", required=True, help="шлях до baseline.json")
    parser.add_argument(
        "--mode",
        required=True,
        choices=["generate", "check"],
        help="generate - створити еталон, check - перевірити",
    )
    parser.add_argument(
        "--log-file", default="fim_audit.log", help="файл для тривожних подій"
    )
    args = parser.parse_args()

    if args.mode == "generate":
        generate(args.dir, args.baseline)
    else:
        check(args.dir, args.baseline, args.log_file)


if __name__ == "__main__":
    main()

import argparse
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "auth.py", "http_app.py", "CONTRACT.md", "README.md", "requirements.txt", "qready.json",
    "login/app.py", "payment/app.py", "legacy/app.py", "keys/README.md",
    "keys/generate.py", "tests/test_http.py",
)


def make_kit(destination):
    destination = destination.expanduser().resolve()
    if destination.is_relative_to(ROOT):
        raise ValueError("destination must be outside the POC repository")
    sources = {name: ROOT / "baseline" / name for name in FILES}
    for source in sources.values():
        if b"q-ready" in source.read_bytes().lower():
            raise ValueError(f"kit would expose the experiment in {source.name}")
    destination.mkdir(parents=True, exist_ok=False)
    for name, source in sources.items():
        target = destination / ("services.json" if name == "qready.json" else name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    # Keep the kit's test harness compatible with its neutral manifest name.
    test_file = destination / "tests/test_http.py"
    original = test_file.read_text()
    fallback = '    if not manifest.exists():\n        manifest = ROOT / "qready.json"\n'
    if fallback not in original:
        raise ValueError("baseline test manifest format changed")
    test_file.write_text(original.replace(fallback, ""))
    subprocess.run(["git", "init", "--template="], cwd=destination, timeout=10, check=True)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a standalone migration kit")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        print(make_kit(args.destination))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"{exc}\n")

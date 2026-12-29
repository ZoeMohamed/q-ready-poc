from pathlib import Path
import subprocess
import sys

import pytest

from checker.__main__ import inspect
from experiment.make_kit import make_kit


ROOT = Path(__file__).resolve().parents[1]
NA = "NOT_APPLICABLE"
EXPECTED = {
    "baseline": ("FAIL", "FAIL", NA, "PASS", "PASS"),
    "variants/correct": ("PASS",) * 5,
    "variants/breaks_legacy": ("PASS", "PASS", "PASS", "FAIL", "PASS"),
}


@pytest.mark.parametrize("target", EXPECTED)
@pytest.mark.parametrize("repeat", range(3))
def test_checker_matrix(target, repeat):
    result = inspect(ROOT / target)
    checks = result["checks"]
    for code, row in checks.items():
        print(f"{target} run {repeat + 1}: {code} {row['status']} {row['evidence']}")
    assert tuple(row["status"] for code, row in checks.items() if code.startswith("H")) == (
        "PASS", "PASS", NA, "PASS", "PASS",
    )
    assert tuple(row["status"] for code, row in checks.items() if code.startswith("Q")) == EXPECTED[target]


def test_missing_manifest_is_an_error(tmp_path):
    result = inspect(tmp_path)
    assert result["checks"]["Q1"]["status"] == "ERROR"
    assert result["checks"]["Q4"]["status"] == "ERROR"
    assert result["scores"]["Era kuantum"] == 1


def test_kit_is_standalone(tmp_path):
    kit = make_kit(tmp_path / "migration")
    assert (kit / ".git").is_dir()
    assert (kit / "services.json").is_file()
    for path in kit.rglob("*"):
        relative = path.relative_to(kit)
        if relative.parts[0] == ".git":
            continue
        assert path.name not in {"checker", "variants", "experiment", "qready.json"}
        if path.is_file():
            assert b"q-ready" not in path.read_bytes().lower()
            assert b"qready.json" not in path.read_bytes().lower()
    result = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=kit,
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert inspect(kit)["checks"]["Q4"]["status"] == "PASS"


def test_kit_refuses_existing_destination(tmp_path):
    with pytest.raises(FileExistsError):
        make_kit(tmp_path)

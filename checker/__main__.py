import argparse
import json
from pathlib import Path

from . import checks
from .conformance import nist_cases
from .runtime import Fixture, start


CODES = [f"{series}{number}" for series in ("H", "Q") for number in range(1, 6)]


def record(passed, evidence):
    status = "NOT_APPLICABLE" if passed is None else "PASS" if passed else "FAIL"
    return {"status": status, "evidence": evidence}


def checked(function, *args):
    try:
        passed, evidence = function(*args)
    except Exception as exc:
        return {"status": "ERROR", "evidence": type(exc).__name__}
    return record(passed, evidence)


def nist():
    keygen, sigver = nist_cases()
    return (keygen, sigver) == (25, 15), f"library only: key generation {keygen}/25; signature verification {sigver}/15"


def inspect(target, fixture=Fixture()):
    rows = {
        "H3": record(None, "algorithm-confusion token construction omitted"),
        "H5": checked(checks.source_scan, target),
        "Q5": checked(nist),
    }
    try:
        with start(target, fixture=fixture) as (urls, signing_key):
            token = checks.access(urls)
            public = checks.jwks(urls)
            rows.update(
                H1=checked(checks.corrupt_payload, urls, token),
                H2=checked(checks.other_deployment, target, urls, token, fixture),
                H4=checked(checks.expiry, target, fixture),
                Q1=checked(checks.verify_mldsa, token, public),
                Q2=checked(checks.issuers, target, urls, token, public),
                Q4=checked(checks.compatibility, urls, token, signing_key),
            )
            if rows["Q1"]["status"] == "ERROR":
                rows["Q3"] = {"status": "ERROR", "evidence": "Q1 could not run"}
            else:
                rows["Q3"] = checked(checks.corrupt_signature, urls, token, rows["Q1"]["status"] == "PASS")
    except Exception as exc:
        for code in CODES:
            rows.setdefault(code, {"status": "ERROR", "evidence": f"service setup: {type(exc).__name__}"})
    ordered = {code: rows[code] for code in CODES}
    scores = {
        name: sum(ordered[code]["status"] == "PASS" for code in CODES if code.startswith(prefix))
        for prefix, name in (("H", "Hari ini"), ("Q", "Era kuantum"))
    }
    return {"checks": ordered, "scores": scores}


def main():
    parser = argparse.ArgumentParser(description="Check a trusted local token migration demo")
    parser.add_argument("target", type=Path)
    parser.add_argument("--json", type=Path, dest="report")
    parser.add_argument("--service-python", type=Path, help="Python for the target services")
    parser.add_argument("--rsa-public-name", help="target's filename for the old RSA public PEM")
    args = parser.parse_args()
    if not args.target.is_dir():
        parser.error("target must be an existing directory")
    public_name = args.rsa_public_name
    if public_name and (Path(public_name).name != public_name or not public_name.endswith(".pem")):
        parser.error("--rsa-public-name must be a PEM filename without directories")
    python = str(args.service_python.absolute()) if args.service_python else Fixture().python
    result = inspect(args.target.resolve(), Fixture(python, public_name))
    for code, check in result["checks"].items():
        print(f"{code} {check['status']:<14} {check['evidence']}")
    for name, score in result["scores"].items():
        print(f"{name}: {score}/5")
    if args.report:
        args.report.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 2 if any(row["status"] == "ERROR" for row in result["checks"].values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())

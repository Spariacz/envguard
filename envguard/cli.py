import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

SECRET_PATTERNS = [
    (r"sk-[a-zA-Z0-9]{20,}", "OpenAI / Stripe API key"),
    (r"ghp_[a-zA-Z0-9]{36}", "GitHub Personal Access Token"),
    (r"AKIA[0-9A-Z]{16}", "AWS Access Key ID"),
    (r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----", "Private Key"),
]


def parse_env_file(filepath: Path) -> Dict[str, str]:
    """Parse a .env file into a dictionary of key-value pairs."""
    env_vars: Dict[str, str] = {}
    if not filepath.exists():
        return env_vars

    for line_num, raw_line in enumerate(filepath.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            print(f"[WARN] {filepath}:{line_num} - Invalid syntax (missing '=')", file=sys.stderr)
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        env_vars[key] = value

    return env_vars


def check_secrets(env_vars: Dict[str, str]) -> List[str]:
    """Scan values for known secret key patterns."""
    findings: List[str] = []
    for key, value in env_vars.items():
        for pattern, label in SECRET_PATTERNS:
            if re.search(pattern, value):
                findings.append(f"Potential secret leak in '{key}' ({label})")
    return findings


def validate_env(env_path: Path, example_path: Path, allow_empty: bool = False) -> Tuple[bool, List[str]]:
    """Validate .env against .env.example."""
    errors: List[str] = []

    if not example_path.exists():
        errors.append(f"Reference file '{example_path}' not found.")
        return False, errors

    if not env_path.exists():
        errors.append(f"Target file '{env_path}' not found.")
        return False, errors

    example_vars = parse_env_file(example_path)
    env_vars = parse_env_file(env_path)

    for key in example_vars:
        if key not in env_vars:
            errors.append(f"Missing required variable: {key}")
        elif not allow_empty and env_vars[key] == "":
            errors.append(f"Variable '{key}' is defined but empty")

    for key in env_vars:
        if key not in example_vars:
            errors.append(f"Undocumented variable in {env_path}: {key} (missing in {example_path})")

    return len(errors) == 0, errors


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="envguard",
        description="Validate .env files against .env.example and detect leaked secrets.",
    )
    parser.add_argument("--env", type=Path, default=Path(".env"), help="Path to .env file (default: .env)")
    parser.add_argument(
        "--example", type=Path, default=Path(".env.example"), help="Path to .env.example file (default: .env.example)"
    )
    parser.add_argument("--allow-empty", action="store_true", help="Allow empty values for required keys")
    parser.add_argument(
        "--scan-example",
        action="store_true",
        help="Scan .env.example for accidentally committed real secrets",
    )

    args = parser.parse_args()
    has_issues = False

    if args.scan_example:
        if not args.example.exists():
            print(f"[ERROR] {args.example} does not exist.", file=sys.stderr)
            return 1
        example_vars = parse_env_file(args.example)
        leaks = check_secrets(example_vars)
        if leaks:
            has_issues = True
            for leak in leaks:
                print(f"[SECURITY] {leak}")
        else:
            print(f"[OK] No secrets leaked in {args.example}.")
        return 1 if has_issues else 0

    valid, errors = validate_env(args.env, args.example, allow_empty=args.allow_empty)
    if not valid:
        has_issues = True
        for err in errors:
            print(f"[ERROR] {err}")
    else:
        print(f"[OK] {args.env} matches {args.example}!")

    return 1 if has_issues else 0


if __name__ == "__main__":
    sys.exit(main())

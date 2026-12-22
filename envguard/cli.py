import argparse
import re
import sys
from pathlib import Path

SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9_-]{20,}", "OpenAI API key"),
    (r"(?:sk|rk)_(?:live|test)_[a-zA-Z0-9]{16,}", "Stripe API key"),
    (r"(?:gh[pousr]_[a-zA-Z0-9]{36}|github_pat_[a-zA-Z0-9_]{40,})", "GitHub token"),
    (r"(?:AKIA|ASIA)[0-9A-Z]{16}", "AWS Access Key ID"),
    (r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----", "Private key"),
]


def _read(path: Path) -> str:
    if not path.is_file():
        raise ValueError(f"'{path}' is missing or is not a regular file.")
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(f"'{path}' is not valid UTF-8.") from None
    except OSError as exc:
        raise ValueError(f"Cannot read '{path}': {exc.strerror}") from None


def _value(raw: str, lines) -> str:
    value = raw.lstrip()
    if not value.startswith(("'", '"')):
        # Preserve embedded hashes such as URL fragments.
        comment = re.search(r"\s#", raw)
        return (raw[:comment.start()] if comment else raw).strip()

    quote = value[0]
    parts = []
    part = value[1:]
    while True:
        escaped = False
        for index, char in enumerate(part):
            if char == quote and not escaped:
                tail = part[index + 1:].strip()
                if tail and not tail.startswith("#"):
                    raise ValueError("Unexpected text after closing quote")
                parts.append(part[:index])
                return "\n".join(parts)
            escaped = char == "\\" and not escaped
        parts.append(part)
        following = next(lines, None)
        if following is None:
            raise ValueError("Unclosed quoted value")
        part = following[1]


def _parse(text: str, path: Path) -> tuple[dict[str, str], list[str]]:
    values = {}
    errors = []
    lines = enumerate(text.splitlines(), start=1)
    for number, raw in lines:
        line = raw.lstrip()
        if not line or line.startswith("#"):
            continue
        location = f"{path}:{number}"
        line = re.sub(r"^export\s+", "", line)
        key, sep, raw_value = line.partition("=")
        key = key.strip()
        if not sep or not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_.-]*", key):
            errors.append(f"{location} - Expected a valid variable name and '='")
            continue
        try:
            value = _value(raw_value, lines)
        except ValueError as exc:
            errors.append(f"{location} - {exc}")
            continue
        if key in values:
            errors.append(f"{location} - Duplicate variable")
        else:
            values[key] = value
    return values, errors


def parse_env_file(filepath: Path) -> dict[str, str]:
    """Read valid assignments or raise ValueError with line diagnostics."""
    values, errors = _parse(_read(filepath), filepath)
    if errors:
        raise ValueError("\n".join(errors))
    return values


def _labels(text: str) -> list[str]:
    return [label for pattern, label in SECRET_PATTERNS if re.search(pattern, text)]


def _safe_key(key: str) -> str:
    return "[redacted]" if _labels(key) else key


def check_secrets(env_vars: dict[str, str]) -> list[str]:
    """Check already parsed values. The CLI scans the entire source instead."""
    return [
        f"Potential secret leak in '{_safe_key(key)}' ({label})"
        for key, value in env_vars.items()
        for label in _labels(value)
    ]


def validate_env(env_path: Path, example_path: Path, allow_empty: bool = False) -> tuple[bool, list[str]]:
    """Validate .env against .env.example."""
    try:
        example_vars = parse_env_file(example_path)
        env_vars = parse_env_file(env_path)
    except ValueError as exc:
        return False, str(exc).splitlines()

    errors = []
    for key in example_vars:
        if key not in env_vars:
            errors.append(f"Missing required variable: {_safe_key(key)}")
        elif not allow_empty and env_vars[key] == "":
            errors.append(f"Variable '{_safe_key(key)}' is defined but empty")

    for key in env_vars:
        if key not in example_vars:
            errors.append(f"Undocumented variable in {env_path}: {_safe_key(key)} (missing in {example_path})")

    return not errors, errors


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
    if args.scan_example:
        try:
            text = _read(args.example)
        except ValueError as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 1
        # Scan the original lines, including comments and duplicate assignments.
        found = False
        for number, line in enumerate(text.splitlines(), start=1):
            for label in _labels(line):
                found = True
                print(f"[SECURITY] {args.example}:{number} - Potential secret ({label})")
        _, errors = _parse(text, args.example)
        if not found and not errors:
            print(f"[OK] No known secret patterns detected in {args.example}.")
    else:
        valid, errors = validate_env(args.env, args.example, allow_empty=args.allow_empty)
        found = False
        if valid:
            print(f"[OK] {args.env} matches {args.example}!")

    for error in errors:
        print(f"[ERROR] {error}", file=sys.stderr)
    return int(found or bool(errors))


if __name__ == "__main__":
    sys.exit(main())

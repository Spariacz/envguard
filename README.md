# 🛡️ envguard

[![Run Tests](https://github.com/Spariacz/envguard/actions/workflows/tests.yml/badge.svg)](https://github.com/Spariacz/envguard/actions/workflows/tests.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

**Zero-dependency CLI tool to validate `.env` files against `.env.example` and catch leaked secrets before commit.**

---

## ✨ Features

- **Zero external dependencies:** Uses only the Python standard library (`argparse`, `pathlib`, `re`).
- **Schema synchronization:** Ensures all keys from `.env.example` exist in `.env` and flags undocumented variables.
- **Empty value detection:** Catches variables that were declared but left empty.
- **Secret leak scanner:** Detects accidentally committed API keys (OpenAI, Stripe, GitHub, AWS, Private Keys) in `.env.example`.
- **CI/CD ready:** Returns standard exit codes (`0` on success, `1` on validation failure) for seamless integration with GitHub Actions and pre-commit hooks.

---

## 📦 Installation

Install from PyPI:

```bash
pip install spariacz-envguard
```

---

## 🚀 Usage

### Validate `.env` against `.env.example`
```bash
envguard
```

### Specify custom file paths
```bash
envguard --env .env.production --example .env.example
```

### Allow empty values
```bash
envguard --allow-empty
```

### Scan `.env.example` for accidentally leaked secrets
```bash
envguard --scan-example
```

---

### Validation rules in 0.1.2

Both modes return 1 for unreadable files, duplicate names or malformed assignments.
Use UTF-8 (optional BOM), one assignment per line and optional `export`.
Names start with an ASCII letter or underscore and can also contain digits, dots and hyphens.
Use whitespace before inline comments in unquoted values. Quoted values can span lines.
Escapes are preserved and variables are not expanded. Empty values in the template are allowed.

`--scan-example` checks the example only, including comments and repeated lines.
It reports line numbers without printing values. Pattern matching can miss secrets
or flag placeholders. A clean scan does not guarantee a file is safe to publish.

## ⚙️ GitHub Actions Integration

Add `envguard` to your CI pipeline to prevent secret leaks in Pull Requests:

```yaml
- name: Check .env.example for leaked secrets
  run: |
    pip install spariacz-envguard
    envguard --scan-example
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

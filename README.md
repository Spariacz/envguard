# 🛡️ envguard

[![Run Tests](https://github.com/Spariacz/envguard/actions/workflows/tests.yml/badge.svg)](https://github.com/Spariacz/envguard/actions/workflows/tests.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.8+-blue.svg)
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

Install directly from GitHub:

```bash
pip install git+https://github.com/Spariacz/envguard.git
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

## ⚙️ GitHub Actions Integration

Add `envguard` to your CI pipeline to prevent secret leaks in Pull Requests:

```yaml
- name: Check .env.example for leaked secrets
  run: |
    pip install git+https://github.com/Spariacz/envguard.git
    envguard --scan-example
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.


Invoice Generator — Build & Packaging

Quick build steps

- Install system deps (on Linux): Python 3.10+, virtualenv.

Build for current OS:

```bash
./build.sh
```

Build with obfuscation (uses PyArmor):

```bash
./build.sh obf
```

Notes and best practices

- Manually review sources before release; do not commit credentials or sample customer data.
- Obfuscation: `pyarmor` is available as an optional step. It increases difficulty of reverse-engineering but is not foolproof.
- Shipping considerations: Many AV products flag packed/obfuscated binaries; test builds across platforms and add checksums and reproducible versioning.

CI builds

- A GitHub Actions workflow is included at `.github/workflows/build.yml` that builds a Linux executable and uploads it as an artifact on run. Use the `Run workflow` button in the Actions tab or push to `main` to trigger it.

Security checklist before release

- Manually inspect sources and remove any sample/test data or embedded credentials before release.
- Provide clear support and uninstaller instructions to buyers.


# NVDA core Windows build and unit-test setup

Use this when NVDA core unit tests need native helper artifacts on Tim's Windows host. These steps use the source checkout only; they do not start, restart, or modify installed NVDA.

## Keep Python installations separate

- Hermes uses its own private Python virtual environment under `AppData\Local\hermes\hermes-agent\venv`; do not upgrade or replace it for NVDA work.
- Read the refreshed checkout's `.python-versions` and `projectDocs/dev/createDevEnvironment.md` for the exact managed interpreter; never reuse a historical pin. If installed uv cannot discover that version, download a current official uv ZIP into private scratch and call its executable explicitly rather than upgrading system/Hermes uv. Set `UV_PYTHON_PREFERENCE=managed`; the surrounding Hermes environment may otherwise force system-only discovery.
- Prefer the managed interpreter controlled by `uv`:

```bash
uv python install 3.13.13
unset PYTHONPATH
export UV_PYTHON_PREFERENCE=managed
```

Clearing `PYTHONPATH` is essential in a Hermes terminal: otherwise Hermes' package directory can shadow NVDA modules (for example, a top-level `utils.py`).

## Initialize source dependencies before building

A normal `git clone` records NVDA's pinned submodule commits but does **not** populate their contents. Before any native build, initialize all submodules:

```bash
git submodule update --init --recursive
```

For a fresh checkout, prefer `git clone --recurse-submodules ...`. Do not treat missing `include/liblouis/configure.ac` as a compiler failure; it means the submodules were not initialized.

## Build environment and optional multi-architecture package build

Load Visual Studio’s x64 developer environment before SCons:

```bat
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
```

A complete `scons source` build also produces ARM64/ARM64EC package targets, even on an AMD64 host. It may require Clang, ARM64 C++ tools, and ARM64 ATL libraries. Install or modify Visual Studio only with Tim’s explicit approval.

If Clang is missing, the requested component is **C++ Clang tools for Windows** (`Microsoft.VisualStudio.Component.VC.Llvm.Clang`). Do not add unsupported `--wait` to this installer version. Verify a completed install with `vswhere`:

```bash
'/c/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe' \
  -products '*' -requires Microsoft.VisualStudio.Component.VC.Llvm.Clang \
  -property installationPath
```

## x64 artifacts needed by unit tests

Avoid a needless complete multi-architecture package build for host-side unit testing. `rununittests.bat` discovers/imports the test suite before applying `-k`, so it needs more than `nvdaHelperLocal.dll`:

```bat
uv run scons source/lib/x64/nvdaHelperLocal.dll ^
  source/lib/x64/nvdaHelperLocalWin10.dll ^
  source/lib/x64/UIARemote.dll --all-cores
uv run scons source/liblouis.dll --all-cores
uv run scons source/louis --all-cores
```

`source/louis` generates the Python wrapper and Braille tables. `source/liblouis.dll` must match that wrapper; otherwise ctypes can load an incompatible DLL and fail on missing `lou_*` exports.

## Run a focused unit test

Use a `.bat` wrapper to retain the compiler environment while clearing Hermes variables:

```bat
@echo off
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
set PYTHONPATH=
set UV_PYTHON_PREFERENCE=managed
cd /d "C:\path\to\nvda"
call rununittests.bat -k <test-substring>
```

## Pitfalls

- A test that checks `config.confspec` observes ConfigObj’s normalized string (for example `_featureFlag(... behaviorOfDefault="DISABLED", default="DEFAULT")`), not the raw `configSpec.py` declaration.
- Build warnings from liblouis/clang-cl are not passing tests; always rerun the selected test command after the required artifacts are present.
- Before an authorized reference refresh, inspect tracked/untracked changes and recursive submodule status; never automatically commit, stash, reset, or rebase user work. Use fast-forward only on a clean relevant source tree, preserve unrelated untracked artifacts, or build in a separate versioned checkout.
- Treat a pre-existing untracked file in the NVDA checkout as user-owned: do not clean, stash, or commit it during setup.
- After comtypes changes, SCons may incorrectly retain old generated wrappers. If unit discovery reports `_check_version` / `ImportError: Wrong version`, run `uv run scons -c source/comInterfaces`, then `uv run scons source/comInterfaces`. This scopes cleanup to generated COM outputs; SCons does not support a make-style `-B` option.
- Unit-test runtime prerequisites also include `source/synthDrivers/espeak.dll`, `source/synthDrivers/espeak-ng-data`, `source/synthDrivers/sonic.dll`, and `source/locale`. Building eSpeak alone does not install its dependent Sonic DLL. Missing language resources can cause `pl` absent from available languages.

## Exact-commit binary fallback without changing installed NVDA

When a full `scons source dist` build is blocked by unavailable cross-architecture ATL (such as ARM64 `atls.lib`), do not install global compiler components without approval. Query the official `testAndPublish.yml` workflow runs by full HEAD SHA, then its artifact/deployment records. A successful exact-commit deployment payload supplies `NVDA_VERSION`, launcher artifact ID, and `NVDA_HASH` (SHA-1).

If Actions artifact retrieval fails (including Azure egress HTTP 503), inspect `https://download.nvaccess.org/snapshots/alpha/` and download only the filename matching the deployment version and commit. Verify downloaded SHA-1 against that deployment payload, record SHA-256, and validate Authenticode signer NV Access Limited.

Extract with existing 7-Zip rather than running the installer. Put `$PLUGINSDIR/app` in a new versioned development `runtime` directory. Following `installer.createPortableCopy`, copy `nvda_noUIAccess.exe` byte-for-byte to `nvda.exe` and create an empty local `userConfig` without copying installed settings. Do not launch or restart NVDA. For headless checks, use matching CPython with `-I -S`, prepend runtime/library.zip and runtime to sys.path, add its DLL directory, import bundled `buildVersion` and `wx`, assert exact version and `wx.GetApp() is None`, and CRC-test library.zip. Report that full GUI/audio execution remains untested and that the local full build was blocked even when the verified official fallback succeeded.

"""No-dependency Windows fixture build, hidden MSAA smoke, explicit interactive run."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from typing import Any

HERE = Path(__file__).resolve().parent
SCRATCH = Path("C:/Users/trssh/AppData/Local/hermes/cache/scratch")
CSC = Path("C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe")


def build(output=None):
    if sys.platform != "win32":
        raise RuntimeError("The native WinForms fixture requires Windows")
    output = Path(output) if output else SCRATCH / "classic-speech-custom-labels-fixture" / "Fixture.exe"
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(CSC), "/nologo", "/target:exe", "/reference:System.Windows.Forms.dll",
                    "/reference:System.Drawing.dll", "/reference:Accessibility.dll",
                    "/out:" + str(output), str(HERE / "Fixture.cs")], check=True, timeout=45)
    print("BUILD " + str(output), flush=True)
    return output


def probe(exe, hwnd):
    result = subprocess.run([str(exe), "--probe", str(hwnd)], capture_output=True,
                            text=True, check=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)
    rows = json.loads(result.stdout)
    errors = [r for r in rows if "error" in r]
    assert not errors, errors
    assert rows, "external MSAA enumeration returned no descendants"
    return rows


def supported(rows):
    """Fixture-only selector oracle, not the production custom-label implementation."""
    candidates = [r for r in rows if r["role"] in (43, 44)]
    result = {}
    for row in candidates:
        key = (row["parent_id"], row["id"], row["role"])
        if row["id"] and sum((r["parent_id"], r["id"], r["role"]) == key for r in candidates) == 1:
            result[key] = row
    return result


def await_condition(fn, seconds=8):
    end = time.monotonic() + seconds
    last = None
    while time.monotonic() < end:
        last = fn()
        if last:
            return last
        time.sleep(.05)
    raise AssertionError("Timed out waiting for fixture condition; last=" + repr(last))


def publish_command(target, value):
    """Publish a complete, closed command file via same-directory atomic replace."""
    target = Path(target)
    pending = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent,
                                         prefix=target.name + ".", suffix=".pending", delete=False) as stream:
            pending = Path(stream.name)
            stream.write(value)
        os.replace(pending, target)
    finally:
        # One bounded cleanup attempt; do not retry indefinitely or hide errors.
        if pending is not None:
            pending.unlink(missing_ok=True)


def smoke():
    if sys.platform != "win32":
        print("SKIP native MSAA smoke: Windows required")
        return
    import ctypes
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = ctypes.c_void_p
    user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
    user32.IsWindow.argtypes = [ctypes.c_void_p]
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    class RECT(ctypes.Structure):
        _fields_ = [(name, ctypes.c_long) for name in ("left", "top", "right", "bottom")]
    user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(RECT)]
    foreground = user32.GetForegroundWindow()
    exe = build()
    metadata_result = subprocess.run([str(exe), "--metadata"], capture_output=True, text=True,
                                     check=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)
    metadata = json.loads(metadata_result.stdout)
    assert metadata == {"product": "ClassicSpeech Custom Labels Test Fixture",
                        "title": "ClassicSpeech Custom Labels Test Fixture",
                        "company": "ClassicSpeech Project"}, metadata
    print("FileVersionInfo " + json.dumps(metadata), flush=True)
    manifest = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    evidence: list[dict[str, Any]] = []
    SCRATCH.mkdir(parents=True, exist_ok=True)
    snapshots = []
    for variant in ([], ["--alternate"]):
        with tempfile.TemporaryDirectory(prefix="custom-label-fixture-", dir=SCRATCH) as temp:
            ready, command = Path(temp) / "ready", Path(temp) / "command"
            proc = subprocess.Popen([str(exe), "--hidden", "--ready", str(ready), "--command", str(command), *variant],
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                await_condition(lambda: ready.exists() and ready.stat().st_size > 0)
                hwnd = int(ready.read_text())
                assert not user32.IsWindowVisible(hwnd), "automated fixture became visible"
                assert user32.GetForegroundWindow() == foreground, "foreground window changed during smoke"
                rows = probe(exe, hwnd)
                title = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(hwnd, title, len(title))
                rect = RECT()
                assert user32.GetWindowRect(hwnd, ctypes.byref(rect))
                evidence.append({"variant": variant, "metadata": metadata, "hwnd": hwnd, "title": title.value,
                                 "position": [rect.left, rect.top], "provider": "external MSAA OBJID_CLIENT", "rows": rows})
                selected = supported(rows)
                expected_keys = set()
                for case in manifest["cases"]:
                    key = (case["container_id"], case["control_id"], case["role"])
                    expected_keys.add(key)
                    row = selected[key]
                    assert row["name"] == case["native_name"], (case["case"], row)
                    assert row["action"], ("missing native default action", row)
                    assert not (row["state"] & 1), ("unexpected unavailable state", row)
                assert len([r for r in rows if r["parent_id"] == 300 and r["id"] == 999 and r["role"] == 43]) == 2
                assert any(r["parent_id"] == 300 and r["id"] == 0 and r["role"] == 43 for r in rows)
                assert (300, 999, 43) not in selected
                assert (300, 0, 43) not in selected
                assert not (selected[(100, 102, 44)]["state"] & 16), "checkbox unexpectedly checked"
                snapshots.append({key: (selected[key]["name"], selected[key]["role"]) for key in expected_keys})
                print("MSAA launch %d: %d descendants; %d manifest cases; unnamed names/roles/actions verified; duplicate + missing rejected" % (len(snapshots), len(rows), len(expected_keys)), flush=True)
                publish_command(command, "toggle")
                await_condition(lambda: supported(probe(exe, hwnd))[(100, 102, 44)]["state"] & 16)
                publish_command(command, "named")
                await_condition(lambda: supported(probe(exe, hwnd))[(100, 101, 43)]["name"] == "Native Start task")
                updated = probe(exe, hwnd)
                evidence[-1]["updated_rows"] = updated
                assert not user32.IsWindowVisible(hwnd), "automated fixture became visible"
                assert user32.GetForegroundWindow() == foreground, "foreground window changed during smoke"
                print("MSAA runtime update: checkbox CHECKED (0x10), native name='Native Start task'", flush=True)
            finally:
                if proc.poll() is None:
                    try:
                        publish_command(command, "exit")
                        proc.wait(timeout=4)
                    except (OSError, subprocess.TimeoutExpired):
                        proc.kill()
                        proc.wait(timeout=4)
                assert proc.returncode == 0, ("fixture exit", proc.returncode)
            assert not user32.IsWindow(hwnd), "fixture native window leaked"
    assert snapshots[0] == snapshots[1], "identity drift across fresh launch/layout/title/location variants"
    assert evidence[0]["title"] != evidence[1]["title"], "title variant did not change native title"
    assert evidence[0]["position"] != evidence[1]["position"], "movement variant did not move native window"
    orders = [[r["id"] for r in item["rows"] if r["parent_id"] == 200] for item in evidence]
    assert orders[0] != orders[1], "reorder variant did not change native child order"
    evidence_path = exe.parent / "msaa-evidence.json"
    evidence_path.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print("EVIDENCE " + str(evidence_path), flush=True)
    print("PASS external MSAA only: stable container/ID/role identity across 2 launches; hidden, no input simulation, no NVDA integration", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "smoke", "interactive"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "smoke":
        smoke()
    else:
        exe = build(args.output)
        if args.command == "interactive":
            subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    main()

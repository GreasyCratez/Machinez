"""Full standalone build and verification pipeline for GreasyCratez Machinez.

    python tools/build_all.py 

Order: parameter contract, patterns, sounds, programs -> engine tests, side by side (tests/probe.cpp, measure.py,
measure_filters.py) -> native build (params.json) -> skin over the baked plates -> logo check -> tile and icon -> full SDK build
(native + arm32 + arm64 + validator) -> host_sim -> preset_report_check -> preview_ui -> package zip.
The plates (panel_paint.py, then render_plates.py in Blender) and the calculated waves (roms.py) are made separately.
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sdk = Path(os.environ.get("MPC_SDK", root.parents[1])).resolve()
hand = Path(os.environ.get("GC_HANDBOOK", sdk / "plugins/GreasyCratez-Handbook"))
py = sys.executable


def run(*args, log=None, env=None):
    print(">", *args, flush=True)
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    text = r.stdout.decode(errors="replace")
    print(text, flush=True)
    if log:
        Path("build/" + log).write_text(text, encoding="utf-8")
    r.check_returncode()
    return text


def main():
    ext = ".exe" if os.name == "nt" else ""
    dll = "build/native/machinez." + ("dll" if ext else "dylib" if sys.platform == "darwin" else "so")
    sim = sdk / ".sdk-tools" / ("host_sim" + ext)
    report = sdk / ".sdk-tools" / ("preset_report_check" + ext)
    Path("build").mkdir(exist_ok=True)

    for maker in ("panel", "patterns", "sounds", "bank"):
        run(py, "tools/%s.py" % maker)
    Path("build/demo").mkdir(exist_ok=True)
    run(py, "tools/build_probe.py")
    probe = str(root / "build" / ("probe" + ext))
    tests = ["voices", "filters", "groove", "panel", "remap", "stress"] + ["parts%d" % n for n in range(4)] + ["bank%d" % n for n in range(4)]
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda t: run(probe, t, log="p_%s.log" % t), tests))
    run(py, "tools/measure.py", log="measure.log")
    run(py, "tools/measure_filters.py", log="measure_filters.log")
    run(probe, "speed", log="p_speed.log")

    shutil.rmtree("skins", ignore_errors=True)
    run(py, str(sdk / "tools/build.py"), str(root), "--target", "native", log="native.log")
    run(py, "tools/make_skin.py", "build/params.json", "skins", "--preview", "docs/skin-preview", log="skin.log")

    if (hand / "tools/logo_check.py").exists():
        run(py, str(hand / "tools/logo_check.py"), str(root))

    run(py, str(sdk / "tools/make_tile.py"), str(root),
        "--background", "build/tile_art.png", "--dim", "0.10", "--blur", "0.3", "--font", "tools/fonts/TitilliumWeb-Black.ttf", "--glow", "0.9",
        "--accent", "#f4ecda", "--preview", "build/grid.png")

    run(py, str(sdk / "tools/build.py"), str(root), log="sdk.log")
    run(str(sim), dll, "test", "--wav", "build/test.wav", log="host.log")
    if report.exists():
        run(str(report), dll, log="preset.log")
    else:
        print("Preset reporting checker unavailable. Run before release.")

    run(py, str(sdk / "tools/preview_ui.py"), str(root), log="preview.log")
    dest = root / "docs/skin-preview/sdk"
    dest.mkdir(exist_ok=True, parents=True)
    for path in Path("build/preview").glob("TUI*.png"):
        shutil.copy(path, dest)

    run(py, str(sdk / "tools/package.py"), str(root))
    ver = json.loads(Path("plugin.json").read_text(encoding="utf-8"))["version"]
    with zipfile.ZipFile("dist/machinez-%s-mpc.zip" % ver) as z:
        assert z.testzip() is None
        for arch in ("arm32", "arm64"):
            assert any(n.endswith("VST/machinez-%s.so" % arch) for n in z.namelist())
    print("Machinez standalone build and tests complete.")


if __name__ == "__main__":
    main()

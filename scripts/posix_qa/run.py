"""Verify the shipped client code and then reuse the cold store from the next client."""
from contextlib import contextmanager, nullcontext
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

HERE = Path(__file__).resolve().parent
APP = Path.cwd()
WORK = Path(os.environ["RUNNER_TEMP"]) / "ClicknTranslate-QA"
REPORT = WORK / "results"


def instrument(app):
    # The disposable checkout's existing QA entry is the only modified module.
    # Do not publish, install or sign this application as a release.
    smoke = app / "src/candidate_smoke.py"
    source = smoke.read_text(encoding="utf-8")
    marker = "                    pil_image = source.convert('RGB')"
    assert source.count(marker) == 1
    begin = source.index(marker) + len(marker)
    end = source.index("                report['status'] = 'passed'", begin)
    smoke.write_text(source[:begin] + """
                from component_probe import exercise
                exercise(main, ocr, pil_image, report, report_path)
""" + source[end:], encoding="utf-8")
    shutil.copyfile(HERE / "probe.py", app / "src/component_probe.py")
    changes = subprocess.check_output(["git", "diff", "--name-only"], cwd=app, text=True)
    assert changes.strip() == "src/candidate_smoke.py", changes


@contextmanager
def local_metadata():
    # The test root exists for one job. All model and engine downloads are public HTTPS.
    sys.path.insert(0, str(HERE.parent))
    from component_repository import publish
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        public = tmp / "metadata-test"
        fixture = HERE.parents[1] / "verification/posix-r1/fixture.json"
        root = publish(fixture, public, tmp / "disposable-authority")
        handler = functools.partial(SimpleHTTPRequestHandler, directory=str(public))
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            pump = threading.Thread(target=server.serve_forever, daemon=True)
            pump.start()
            try:
                yield {"CNT_FIXTURE_ROOT": str(root),
                       "CNT_FIXTURE_URL": f"http://127.0.0.1:{server.server_port}/"}
            finally:
                server.shutdown()
                pump.join()


def run():
    REPORT.mkdir(exist_ok=True, parents=True)
    if sys.platform == "darwin":
        binary = APP / "dist/ClicknTranslate.app/Contents/MacOS/ClicknTranslate"
    else:
        binary = APP / "dist/clickntranslate/clickntranslate"
    assert binary.is_file()
    new = APP.parent / "next"
    for folder in (APP, new):
        print(folder.name, subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=folder, text=True))
    production = os.environ.get("CNT_PUBLIC_CATALOG") == "1"
    with (nullcontext({}) if production else local_metadata()) as urls:
        env = {**os.environ, **urls, "CLICKNTRANSLATE_COMPONENTS_DIR": str(WORK / "Components store"),
               "CLICKNTRANSLATE_COMPONENT_CHANNEL": "stable", "PYTHONDONTWRITEBYTECODE": "1"}
        for phase, cmd, app in [("install", [str(binary)], APP),
                                ("reopen", [sys.executable, "-B", "src/main.py"], new)]:
            report = REPORT / phase / "report.json"
            report.parent.mkdir()
            env["CNT_PHASE"] = phase
            if phase == "install":
                env["PATH"] = "/usr/bin:/bin:/usr/sbin:/sbin"
                for opt in ("VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME"):
                    env.pop(opt, None)
            else:
                env["PATH"] = os.environ["PATH"]
            status = subprocess.run([*cmd, "--candidate-smoke-test", str(report)], cwd=app, env=env, timeout=1650)
            if report.is_file():
                info = json.loads(report.read_bytes())
                print(json.dumps({k:info.get(k) for k in ("status","version","target","frozen","engines","error")},
                                 ensure_ascii=False, indent=2), flush=True)
                assert info["status"] == "passed" and len(info["engines"]) == 5
            else:
                status.check_returncode()
                raise RuntimeError(f"No {phase} report")
            status.check_returncode()


if __name__ == "__main__":
    if sys.argv[1:] == ["instrument"]:
        instrument(APP)
        instrument(APP.parent / "next")
    else:
        run()

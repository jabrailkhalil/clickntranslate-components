"""Component probe for the application's explicit, isolated QA mode."""
import json
import os
from pathlib import Path
import sys
import time
import traceback


def exercise(main, ocr, image, report, path):
    from app_version import APP_VERSION
    import component_argos
    import component_easyocr
    import component_hymt
    import component_runtime as managed
    from component_catalog import current_platform, trusted_catalog
    from component_download import ComponentDownloader

    root = Path(os.environ["CLICKNTRANSLATE_COMPONENTS_DIR"]).resolve()
    cold = os.environ["CNT_PHASE"] == "install"
    if cold:
        assert not root.exists(), "Use a fresh store"
    else:
        assert root.is_dir()
    report.update(version=APP_VERSION, target=current_platform(), cold=cold, engines={})
    assert report["frozen"] is cold
    assert report["target"]["arch"] == os.environ["CNT_ARCH"]
    url = os.environ.get("CNT_FIXTURE_URL")
    report["catalog"] = "fixture" if url else "production"
    assert bool(url) != (os.environ["CNT_PUBLIC_CATALOG"] == "1")
    if url:
        def load_catalog(store):
            return trusted_catalog(store, metadata_url=url+"metadata/", target_url=url+"targets/",
                                   bootstrap=Path(os.environ["CNT_FIXTURE_ROOT"]).read_bytes())
    else:
        load_catalog = trusted_catalog
    common = dict(root=root, channel="stable", catalog_loader=load_catalog)
    downloader = ComponentDownloader()
    calls = {
        "argos": lambda: component_argos.install(downloader, pairs=[
            ("en", "ru"), ("ru", "en"), ("en", "ar"), ("ar", "en")], **common),
        "tesseract": lambda: managed.install_tesseract(
            downloader, languages=["eng", "rus", "ara"], **common),
        "rapidocr": lambda: managed.install_rapidocr(downloader, **common),
        "easyocr": lambda: component_easyocr.install(
            downloader, groups=["english_g2", "cyrillic_g2", "arabic"], **common),
        "hymt": lambda: component_hymt.install(downloader, **common),
    }
    # Record only executable locations, never arguments or the environment.
    children = []

    def observe(event, args):
        if event == "subprocess.Popen" and args[0]:
            children.append(Path(os.fsdecode(args[0])).resolve())
    sys.addaudithook(observe)
    for engine, install in calls.items():
        started = time.monotonic()
        result = report["engines"][engine] = {}
        try:
            print("Checking", engine, "on", report["target"], flush=True)
            active = install() if cold else managed.managed_runtime(engine)
            assert active and active["folder"].resolve().is_relative_to(root)
            record = active["receipt"]
            result.update(bundle=record["bundle"], selected=record["languages"])
            assert record["channel"] == "stable" and record["contract"] == 3
            # Verify actual inference separately from validation during install.
            children.clear()
            if engine in ("tesseract", "easyocr", "rapidocr"):
                lines = ocr._recognize_image_layout(image.copy(), engine, "en")
                value = " ".join(line[4] for line in lines)
                assert "OCR" in value.upper(), (engine, value)
                assert all(line[2] > 0 and line[3] > 0 for line in lines)
                if engine == "tesseract":
                    data = active["folder"] / "runtime/tessdata"
                    for config in ("tsv", "txt"):
                        assert (data / "configs" / config).is_file()
                    plain = managed.recognize_tesseract(
                        image.copy(), active["command"][0], data, "eng", 6)
                    assert "OCR" in plain.upper(), plain
                    result["plain"] = plain.strip()
            else:
                phrase = "Hello, world!"
                if engine == "argos":
                    value = main.translater._try_argos_translate(phrase, "en", "ru", allow_install=False)
                else:
                    value = main.translater.hymt_translate(phrase, "en", "ru")
                assert isinstance(value, str) and any("а" <= c <= "я" for c in value.lower()), value
            result["sample"] = value
            executable = Path(active["command"][0]).resolve()
            assert executable in children, (engine, "did not use installed runtime", [p.name for p in children])
            result["managed_child"] = executable.relative_to(active["folder"].resolve()).as_posix()
            result["ok"] = True
        except Exception:
            result["error"] = traceback.format_exc()
            print(result["error"], flush=True)
        result["seconds"] = round(time.monotonic()-started, 2)
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        print(engine, result.get("ok", False), result["seconds"], flush=True)
    failed = [key for key, value in report["engines"].items() if not value.get("ok")]
    assert not failed, failed
    assert not {"torch", "onnxruntime", "cv2", "ctranslate2"}.intersection(sys.modules)

"""Download every referenced object and verify it through the unmodified desktop store."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tempfile
import zipfile

from component_catalog import materialize_bundle, parse_catalog, trusted_catalog
from component_download import ComponentDownloader
from component_store import ComponentStore


def check(item):
    digest, (artifact, members) = item
    # Isolate test downloads. No archive is executed or installed.
    with tempfile.TemporaryDirectory() as work:
        store = ComponentStore(Path(work))
        with store.lock():
            path = store.obtain(digest, artifact, ComponentDownloader(), lambda: None)
            if members:
                with zipfile.ZipFile(path) as archive:
                    for member in members:
                        assert archive.getinfo(member).file_size > 0
            print(digest, path.stat().st_size)
            return path.stat().st_size


def main():
    with tempfile.TemporaryDirectory() as root:
        if len(sys.argv) > 1:
            catalog = parse_catalog(Path(sys.argv[1]).read_bytes())
        else:
            catalog = trusted_catalog(Path(root))
    objects = {}
    for bundle in catalog["bundles"]:
        if bundle["os"] not in ("macos", "linux") or bundle["channel"] != "stable" or bundle.get("revoked"):
            continue
        for file in materialize_bundle(bundle, bundle["languages"])["files"]:
            digest = file["sha256"]
            _, members = objects.setdefault(digest, (catalog["artifacts"][digest], set()))
            if file["kind"] == "zip_member":
                members.add(file["member"])
    assert objects, "No Linux or macOS assets"
    with ThreadPoolExecutor(max_workers=3) as pool:
        total = sum(pool.map(check, sorted(objects.items(), key=lambda it: -it[1][0]["size"])))
    print("Verified", len(objects), "objects,", total, "bytes, catalog revision", catalog["revision"])


if __name__ == "__main__":
    main()

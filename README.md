# ClicknTranslate components

Verified optional engine runtimes and model manifests for [ClicknTranslate](https://github.com/jabrailkhalil/clickntranslate).

In ClicknTranslate, open **Settings → Engines and API**. Choose **OCR** or **Translation**, pick an engine, then select languages or translation directions where available. Use **Install** and wait for verification to finish. Choose the installed engine to make it active. Application downloads remain in the [main project's releases](https://github.com/jabrailkhalil/clickntranslate/releases).

## Linux and macOS

The stable catalog supplies five engines to compatible ClicknTranslate clients starting at 1.8.3. The application chooses the archive for the current system and checks its SHA-256 against the signed catalog.

| Platform | Minimum for these packages | OCR | Translation |
| --- | --- | --- | --- |
| Linux x86-64 | Kernel 5.15, glibc 2.35 | Tesseract, RapidOCR, EasyOCR | Argos, Hy-MT |
| macOS on Intel | macOS 13.4 | Tesseract, RapidOCR, EasyOCR | Argos, Hy-MT |
| macOS on Apple Silicon | macOS 14 | Tesseract, RapidOCR, EasyOCR | Argos, Hy-MT |

Argos includes four directions, English ↔ Russian and English ↔ Arabic. Hy-MT downloads its 1.13 GB model separately. EasyOCR uses CPU Torch 2.2.2 on Intel Macs and 2.14.1 on Linux and Apple Silicon. Tesseract includes the text and TSV configurations needed for area and full-screen OCR.

[Runtime archives and source files](https://github.com/jabrailkhalil/clickntranslate-components/releases/tag/posix-engines-r2) · [Native checks and hashes](verification/posix-r1/approval.json) · [Live download verification](verification/posix-r1/production.json)

## Publication

- `public/metadata/`: signed TUF metadata. The application embeds the initial public root.
- `public/targets/`: authenticated compatibility catalogs.
- Releases: immutable, prepared runtime archives. Models can retain their original pinned upstream URL and digest.
- `recipes/`: maintainer inputs and exact dependency locks.
- `scripts/`: publisher and upstream discovery. Root/targets private keys are never stored here or uploaded to CI.

## Windows x64

The Windows stable catalog contains five tested component packages. The older RapidOCR preview profiles remain available.

| Component | Published Windows runtime |
| --- | --- |
| RapidOCR | 3.10.0 with explicit PP-OCRv5 models |
| Tesseract | 5.5.3, source-built PNG/TSV executable |
| EasyOCR | 1.7.2 with CPU Torch 2.14.1 and 14 model families |
| Argos | 1.11.0 with pinned EN↔RU / EN↔AR directions |
| Hy-MT | HY-MT1.5-1.8B Q4_K_M with llama.cpp b11899 |

Tesseract is compiled from pinned Tesseract, Leptonica, libpng and zlib sources. It includes format configs required by fullscreen TSV recognition. Its native executable imports only Windows system libraries; the older candidate with a third-party DLL closure is not published. Corresponding source archives and the build recipe accompany its component Release. Recognition models remain separate selected downloads.

Python-based runtimes use private interpreters and pinned wheels. Original vendor licenses/notices and Microsoft runtime terms are retained; publication adds notices without changing the previously tested code or DLLs. All final archives are hash-verified and natively validated. Prepared candidates are never promoted automatically, and published runtime bytes are never overwritten.

Argos uses the application's sentence splitter without Torch/Stanza/SpaCy. Hy-MT's runner and 1.13 GB GGUF model are separate authenticated objects, so runner updates reuse an unchanged model. EasyOCR preserves its original shared model families and validates each selected recognizer before activation. Removal, cancellation, rollback and selected-model preservation use the same transactional store for all engines.

[Publication verification](verification/windows-publication-20261026/approval.json) and [frozen client checks](verification/windows-publication-20261026/frozen-client.json) record the final hashes, cold installation from actual public runtime/model URLs, real inference through all five engines and production module equality with the delivered Windows test build. The isolated QA executable changes only the explicit smoke-test harness. No native engine SDK is imported into the Qt process. UI checks use Qt offscreen with Windows fonts.

[Earlier candidate verification](verification/all-engines-windows-20261026.json) retains preparation history, 355 source tests, 72 rendered UI states, lifecycle tests and exact OCR samples. Synthetic OCR checks establish runtime viability and do not guarantee accuracy on every image.

## Maintenance

The [Linux and Mac inputs](recipes/posix) record the release profiles and exact Python wheel hashes. The signed catalog determines which packages a client can install. When preparing a new candidate, keep the Tesseract text and TSV configurations and check the deployment target of every native library, including the NumPy and SciPy wheels on Intel.

The [delivery workflow](.github/workflows/verify-posix.yml) tests a candidate with a disposable trust root. Select the production option to repeat the checks with the embedded root. Manually running the [download workflow](.github/workflows/check-downloads.yml) fetches every stable Linux and macOS object from the live catalog using the desktop client's size and SHA-256 checks.

Daily automation refreshes short-lived snapshot/timestamp metadata using restricted online keys. Approval of a new catalog requires the author's targets key. Targets approval expires after 90 days and must be renewed by the maintainer; refresh automation fails visibly before it can serve an expired approval.

Upstream discovery produces a report; it never silently publishes untested dependencies or models. Runtime recipes must be prepared and tested natively for each OS/architecture. A Python virtual environment copied from a development machine is not a portable runtime.

Discovery reads the prepared recipe pins and watches the Windows CPU `bNNNN` llama.cpp track and the Hy-MT model repository revision. Unrelated stable tags or rolling builds without a Windows CPU archive are not reported as ready. A failed source is shown as unavailable; other source results are retained and the workflow fails visibly, with its partial report attached.

No secrets, user API keys, OCR text, histories or private signing certificates belong in this repository.

# DawaLens

Educational Pakistan and US product identity browser. No clinical assessment, patient workflows, personal recommendations, dosage guidance or automatic translation. For an emergency, contact local emergency services immediately.


## Live browser edition

[Open DawaLens](https://syedabdullah-ai.github.io/DawaLens/) — public, no login. The original interface and archived catalogue run locally in your browser, with English label OCR and optional on-device Whisper transcription. First-time model downloads may take a moment. Microphone access and local English speech playback depend on browser/device support. Review transcripts and product codes before searching; never enter personal or clinical details. The browser deployment is maintained on the [gh-pages branch](https://github.com/syedabdullah-ai/DawaLens/tree/gh-pages); the original Windows implementation below remains unchanged.

## Local use

For a fresh Windows checkout with Python 3.12, create a virtual environment from the project root. The core dependency list supports text search, Windows OCR and API tests. Voice is optional.

```powershell
py -3.12 -m venv backend/venv
backend/venv/Scripts/python.exe -m pip install -r requirements-core.txt
```

Start the local app from the project root.

```powershell
backend/venv/Scripts/python.exe -B -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log
```

Open http://127.0.0.1:8000/ on the same computer. Use one worker. The frontend requires the same host and port. Do not open index.html directly, expose the server on a network or use a shared kiosk. Host checks are not authentication against local programs. No user session database. Clear removes the current screen and stops playback. An already running local inference can finish after cancellation.

## Scope and provenance

Pakistan records come from the [DRAP public pharmaceutical prices table](https://e.dra.gov.pk/public/price?page=516). The 14 entries are a small snapshot of 200-unit packs. The effective date concerns pricing only. Page numbers may move. Verify by registration number, manufacturer, form and pack. No current registration, availability, equivalence, price or clinical claim is inferred. Enter PK followed by a six-digit registration number, keeping leading zeros. Example searches include Panadol, پیناڈول, PK 101138 and PK 001612. Names alone only offer records to compare. A small Urdu glossary shows English search terms. Recognized Urdu names in typed searches and voice transcripts receive automatic English glossary translations. The original transcript stays editable. Arbitrary speech and medical advice are not translated.

For US records, enter an exact US product NDC (first two segments), optionally prefixed with NDC or US NDC. Names only suggest codes for manual comparison. A code identifies a product label record, not the physical contents, authenticity, package size or suitability. No cross-country substitutions. The nine static DailyMed records in backend/rag.py include the US packager, formulation, updated date, version and stable set link. Links open externally only on request. Compare the indicated version in the label archives if the live page changes.

- [50580-449](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=59773893-09a8-47a2-943a-e9ea9da4458a) version 24
- [50580-937](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=103d109d-f520-409c-8da2-eb6b0fbec891) version 16
- [85237-1786](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=3ca752d8-957c-21b4-e063-6294a90a5285) version 2
- [Aspirin 81 mg Low Dose 51316-601](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=23b29044-6389-42ea-839a-5351557a6ce3) version 6
- [Loratadine 70677-1240](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a527f83a-4ae9-47b1-94e0-7ab3148b025f) version 4
- [Cetirizine Hydrochloride 51655-801](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=f70886af-a8a4-63a0-e053-6294a90a2d2c) version 5
- [Omeprazole 57483-235](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e7ccf584-acc2-49f4-9e0e-f35eebeb1fb1) version 1
- [Amoxicillin 68999-112](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=61a9829b-4792-4caa-b75a-b84812f28d4a) version 1
- [Metformin Hydrochloride 68788-8600](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e1ebb146-acfd-4301-a79c-f5bb243f8575) version 2
- [FDA terminology for paracetamol and acetaminophen](https://www.fda.gov/drugs/safe-use-over-counter-pain-relievers-and-fever-reducers/acetaminophen). Urdu spellings are search cues only.

The legacy importer used one search hit and truncated text. It is disconnected from the app. Do not use it to certify records. legacy_names.json is a frozen set from rag.build_index() containing filename stems and whole brand/generic fields. Counts include duplicates across products, combinations and imperfect metadata before deduplication. No legacy text enters an answer. New entries require independent checks of exact product code, market, label version, product form, strength and packager against an official source. Recheck stale records before use.

Emergency rules are incomplete across languages and paraphrases. All nonmatching free text is refused. Qwen is isolated in a synthetic diagnostic. It cannot create or rewrite label content.

## Voice and checks

For the optional voice packages use requirements.txt in the same environment. Whisper requires local small.pt or base.pt in ~/.cache/whisper and FFmpeg on PATH. The Windows Piper CLI beside python.exe needs the local en_US-lessac-medium ONNX and JSON files under backend/voices. No model downloads. Status checks presence, not inference readiness. Microphone input is optional. Review spelling and type product codes manually. TTS is English only. Audio uses in-memory upload and per-call temporary synthesis directories. A process crash can leave temporary files. Use fictional inputs.

Run individually from the root with backend/venv/Scripts/python.exe -B followed by one script path.

- tests/test_local.py uses FastAPI TestClient and httpx with simulated service failures.
- node tests/photo_ui.js checks photo review and explicit confirmation.
- tests/speech_smoke.py uses real local speech models and an isolated fictional label.
- backend/llm.py uses three fixed fictional prompts on a running loopback Ollama server with qwen2.5:3b.
- node tests/ui_smoke.js uses a mock DOM and no real network.

## Local benchmark and interface

The Urdu toggle localises interface guidance. DailyMed product strings remain in English. No translation service receives text. Use the library drawer to browse exact codes. Motion follows pointer movement and respects reduced motion.

Compare six fictional one-word lookups using tests/compare_local.py old (Ollama on loopback) or tests/compare_local.py new (offline Transformers in backend/venv). These test individual extraction behaviours only. The candidate uses Qwen/Qwen3-0.6B at revision c1899de289a04d12100db370d81485cdf75e47ca under backend/models/qwen3. Weights, caches, backups and results are excluded from distribution. Model files and Transformers are optional for the app. Never release the old backup or use real patient inputs. No free-form model response is displayed.

## Scan a photo

Choose Scan a photo under the search field. Select a JPEG, PNG or WebP up to 12 MiB. Crop out personal information first. The preview stays in the browser until you click Read label locally. Only grayscale pixels are sent to the loopback server. Windows English OCR reads the image in memory. Compare the detected text with the box. Choose a suggested name or type the printed code, including PK for Pakistan, then confirm. Remove photo clears the preview and transcript. A running recognition job may finish after cancellation. No identification by appearance or automatic verification. English print only. Requires Windows PowerShell and Windows English OCR. If script execution is restricted use manual entry.

## Name search

The featured 23 identity records now appear as separate candidates immediately on name search. The additional backend/drap_index.json snapshot holds 600 price listing rows (582 distinct printed titles, 586 registration numbers) from selected public [DRAP pages](https://e.dra.gov.pk/public/price?page=501). Each row links to its original page, which may move. These entries show the listed title, manufacturer, pack, registration and price effective date only. They do not establish current registration, composition, use, equivalence or dosage. Name and formulation suffix matches are browsing aids. Type a name to see suggestions. The optional tests/collect_public.py uses fixed URLs only and refuses to overwrite the snapshot. It is never called by the app.

# DawaLens local checks

## Synthetic extraction

Six fictional questions about colours, shapes and missing fields. Exact match after case folding and trimming. Same examples for both prompt variants, so these are exploratory checks, not independent validation. Runtime and model size also differ.

| Local system | Initial prompt | Revised prompt |
|---|---:|---:|
| Ollama Qwen2.5 3B | 2/6 | 6/6 |
| Transformers Qwen3 0.6B | 3/6 | 4/6 |

The initial Ollama run always abstained. With revised instructions Qwen3 missed both multi-object lookups. Keep generation outside product lookup. Use tests/compare_local.py with old or new and optionally append structured for the revised prompt.

## App

The library includes 14 Pakistan price entries and nine US labels. API checks include registration prefixes, leading zeros, cross-market confusion, Urdu search and unsupported formulations. Node mock covered locale switching, catalog construction, responses and clearing. Browser host unavailable, so rendered breakpoints and physical microphone remain unverified. Prior English Piper to Whisper checks merged a fictional two-word name. After changing English speech phrasing and adding a general word-spacing transcription prompt, one strict Silver Kite round trip passed using Whisper small. Past failures remain relevant. Manual confirmation is essential. No Urdu speech accuracy evaluation was performed. Urdu interface strings are curated, not speech translation. No clinical accuracy measurements.

The distribution contains source only. Use Python 3.12 and requirements.txt for the app. The documented local interpreter and cached speech assets are machine-specific. For text-only use, run python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log from a prepared environment. Model assets, original results, legacy ingestion corpus, environment folders and historical evaluator are intentionally excluded.

Final run passed all 12 API test groups and the Node mock. Loopback returned HTTP 200 and 23 records. Exact PK code, brand alone and an invented name produced IDENTITY, NAME_ONLY and UNSUPPORTED respectively.

Photo update: 13 API test groups passed. The in-memory fictional label test (tests/photo_smoke.py, system Python with Pillow and project venv) returned SILVER KITE and 123456 through Windows OCR. No real medicine package, phone camera or rendered browser was tested.

Name search update: 15 groups passed, including exact retrieval checks for all 582 extra catalogue titles. Both mock UI scripts passed. Live API returned one Panadol record, two Barigyl records, one Feralife listing and no invented-name result. This measures index retrieval, not completeness or clinical accuracy.

Valam update: 16 API groups and both Node smoke scripts passed. Manufacturer records are separate from DRAP entries. No current registration or leaflet revision date inferred.

## Release checks

A clean export of the staged source passed 17 API test groups and both Node mock scripts with the existing runtime. The Urdu name glossary is applied to typed input and recognized transcripts. Mocked transcript checks do not measure speech recognition quality. Full browser rendering and unrestricted translation remain outside these results.

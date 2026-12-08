# Step 3 CCS Practice

Four static pages for practicing USMLE Step 3 Computer-based Case Simulations (CCS) and Step 3 Qbank questions.

- `index.html`: **Primum-style CCS Simulator** — run 224 clinical cases (covering all official USMLE sample patterns, Emergency, Office, and Inpatient Ward onset scenarios) with 486 atomic US orders (`orders.json`), Primum-style order confirmation (route, frequency, start time, Reason for Consultation), active & pre-existing order discontinuation, realistic initial-vitals `SpO2` gating (hidden until `Pulse oximetry` is ordered), 7 EHR chart tabs (`Treatment / Orders`, `Lab Reports`, `Imaging`, `Other Tests`, `Progress Notes`, `Vital Signs`, `History & PE`), zero-cost `Lab Values` normal reference table, 12-item Interval History & Physical Exam menu with variable time costs, 4-mode Primum clock dialog (`With next available result`, `Call/See me as needed`, `In...`, `On Day... at...`), simulated transfer times & discharge follow-up prompts, automatic early case stabilization, 6-domain Step 3 scoring, Primum scratchpad, performance analytics, export/import progress, and a 13-case Exam Mode with optional 6-minute CCS tutorial and Day 2 Break Time rollover bank.
- `casebook.html`: **CCS Casebook & Mnemonics** — rapid-drill mode synced with the simulator, critical sequence rules, high-yield order mnemonics (`VOMICAA`, `CUBE T3`, `AID LUV Tubes`, `P-MIST / SASS`), and official Day 2 format reference.
- `prep.html`: **CCS Preparation Hub** — guided 7-step learning path with live Readiness Dashboard synced to Simulator progress (`ccs-progress-v2`); 60-second CCS mental model, 10 Golden Primum Logics, 30 categorized "X before Y" critical sequences (with Study Mode blur-to-reveal & direct Simulator links), and USPSTF/P-MIST age-bracket table; 7 interactive SVG decision mindmaps (62 nodes covering 100% of High-Yield topics including Arrhythmias/HTN, Toxicology/Heme/Ward Crises, Pyelo/Rhabdo/Compartment) structured as Clue → First 3 Moves → Fatal Trap → Simulator cases with Recall Mode; 3 Active Recall Drills ("Which Comes First?" Sequence Blitz, 30-order Speed Alias Typing Trainer, and 34 Mnemonic/Trap/Exception Flashcards); 27 most-tested Step 3 CCS presentations, 22 Clinical Exception Conditions (Autopilot Trap → Step 3 Safe Swap with Study Mode), and 24 searchable/categorized Reddit `r/Step3`, SDN & Primum workflow/ethics/isolation traps with live mastery badges; 12 Simulator-verified order bundles with expanded order preview + Top 30 Speed Aliases & searchable 486-order cheat sheet; printable 6-minute tutorial scratch-sheet blueprint with Memory Test blur mode; and **All 224 Prep Notes** powered live from `cases.json` (filterable by specialty, setting, high-yield, urgent, or unpracticed, with Study Mode blur-to-reveal).
- `qbank.html`: **Step 3 Qbank** — text-only Q&A practice built from local OCR over all 4,634 archive screenshots (`qbank-data.json`, `qbank.js`, `qbank-core.js`, `qbank.css`, `scripts/qbank_curation.json`). Contains **1,271 extracted questions**: **1,270 ready for scored practice** (including 95 transcribed clinical/biostats exhibits and 43 researched Block 13 Renal / archive-incomplete Q&As with transparent source notes) and **1 under "Needs source review"** (Block 2 Q6009, whose ECG exhibit and answer screenshot were absent from the source folder; 2 non-question FDA/NIH browser popups are logged in `qbank-import-report.json`). Supports subject/block/progress/keyword filters, shuffle, choice cross-out (right-click or `×`), keyboard shortcuts (`A`–`E` select, `Enter` check/next, `←`/`→` navigate, `M` bookmark), exhibit callout boxes, formatted `(Choice …)` notes & highlighted Educational Objective callouts, and browser-local progress persistence (`ccs-qbank-progress-v1`). No source screenshots are copied into or displayed by the site.
- `cases.json`, `orders.json`, `results.json`, `updates.json`, `qbank-data.json`, `qbank-import-report.json`: static data files and OCR audit report shared across the site.

## Qbank OCR & Re-import

To regenerate `qbank-data.json` and `qbank-import-report.json` from the local screenshot archive:

```bash
python3 scripts/import_qbank.py "/Users/srivatsavbusi/Downloads/step 3 Latest" --prepare
swiftc -O scripts/ocr_qbank.swift -o .qbank-cache/ocr_qbank
.qbank-cache/ocr_qbank .qbank-cache/manifest.json .qbank-cache/ocr
python3 scripts/repair_qbank_headers.py
python3 scripts/import_qbank.py "/Users/srivatsavbusi/Downloads/step 3 Latest"
```

**Source archive limitations:** Blocks 3, 4, 6, 10, 11, and 12 contain no screenshots in the supplied archive; Blocks 2 and 13 have question screenshots without answer screenshots (kept under *Needs source review*); Blocks 1 and 5 have answer screenshots only (stems, choices, and explanations recovered from those pages).

## Tests

```bash
python3 -m unittest discover -s tests -p "test_import_*.py" -v
node --test tests/qbank-core.test.cjs
python3 -m unittest discover -s tests -p "test_qbank_browser.py" -v  # with local server on :8000
```

## Run locally

The pages load JSON with `fetch`, so open them through a local server rather than double-clicking:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000

## Disclaimer

Cases, lab values, patient updates, and model order sheets are study notes written for exam practice. They are not official USMLE cases or answer keys, and they are not medical advice. Pair them with a question bank and the official practice software on usmle.org.

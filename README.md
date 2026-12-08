# Step 3 CCS Practice

Four static pages for practicing USMLE Step 3 Computer-based Case Simulations (CCS) and Step 3 Qbank questions.

- `index.html`: **Primum-style CCS Simulator** — run 140 clinical cases (covering all official USMLE sample patterns, Emergency, Office, and Inpatient Ward onset scenarios) with 397 atomic US orders (`orders.json`), Primum-style order confirmation (route, frequency, start time, Reason for Consultation), active & pre-existing order discontinuation, realistic initial-vitals `SpO2` gating (hidden until `Pulse oximetry` is ordered), 7 EHR chart tabs (`Treatment / Orders`, `Lab Reports`, `Imaging`, `Other Tests`, `Progress Notes`, `Vital Signs`, `History & PE`), zero-cost `Lab Values` normal reference table, 12-item Interval History & Physical Exam menu with variable time costs, 4-mode Primum clock dialog (`With next available result`, `Call/See me as needed`, `In...`, `On Day... at...`), simulated transfer times & discharge follow-up prompts, automatic early case stabilization, 6-domain Step 3 scoring, Primum scratchpad, performance analytics, export/import progress, and a 13-case Exam Mode with optional 6-minute CCS tutorial and Day 2 Break Time rollover bank.
- `casebook.html`: **CCS Casebook & Mnemonics** — rapid-drill mode synced with the simulator, critical sequence rules, high-yield order mnemonics (`VOMICAA`, `CUBE T3`, `AID LUV Tubes`, `P-MIST / SASS`), and official Day 2 format reference.
- `prep.html`: **CCS Preparation Hub** — guided 7-step learning path with live Readiness Dashboard synced to Simulator progress (`ccs-progress-v2`); 60-second CCS mental model, 10 Golden Primum Logics, 30 categorized "X before Y" critical sequences (with Study Mode blur-to-reveal & direct Simulator links), and USPSTF/P-MIST age-bracket table; 7 interactive SVG decision mindmaps (62 nodes covering 100% of High-Yield topics including Arrhythmias/HTN, Toxicology/Heme/Ward Crises, Pyelo/Rhabdo/Compartment) structured as Clue → First 3 Moves → Fatal Trap → Simulator cases with Recall Mode; 3 Active Recall Drills ("Which Comes First?" Sequence Blitz, 30-order Speed Alias Typing Trainer, and 34 Mnemonic/Trap/Exception Flashcards); 27 most-tested Step 3 CCS presentations, 22 Clinical Exception Conditions (Autopilot Trap → Step 3 Safe Swap with Study Mode), and 24 searchable/categorized Reddit `r/Step3`, SDN & Primum workflow/ethics/isolation traps with live mastery badges; 12 Simulator-verified order bundles with expanded order preview + Top 30 Speed Aliases & searchable 397-order cheat sheet; printable 6-minute tutorial scratch-sheet blueprint with Memory Test blur mode; and **All 140 Prep Notes** powered live from `cases.json` (filterable by specialty, setting, high-yield, urgent, or unpracticed, with Study Mode blur-to-reveal).
- `qbank.html` & `qbank.json`: **Step 3 Qbank & CCSQB Hub** — customizable Tutor & Timed (90s/Q) test block builder across 60 original Step 3 Day 1 & Day 2 MCQs (including 3 multi-question Day 1 Drug Advertisement & Research Abstract exhibits) with option strikethrough, Lab Values drawer, built-in calculator, full distractor rationales, and direct links to matching Simulator cases; self-paced **Bio Stats & Drug Ads Module** with plain-language analogies and live 2×2 / ARR / NNT calculators; 48 spaced-repetition Step 3 flashcards; system-by-system weak-area analytics (`ccs-qbank-v1` with JSON export/import); and an **Official CCSQB (`qb.ccscases.com`) Guide & Comparison** detailing the 5,200+ question CCSCases.com Qbank bundle.
- `cases.json`, `orders.json`, `results.json`, `updates.json`, `qbank.json`: unified US-standardized data files shared across the site.

## Run locally

The pages load JSON with `fetch`, so open them through a local server rather than double-clicking:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000

## Disclaimer

Cases, lab values, patient updates, and model order sheets are study notes written for exam practice. They are not official USMLE cases or answer keys, and they are not medical advice. Pair them with a question bank and the official practice software on usmle.org.

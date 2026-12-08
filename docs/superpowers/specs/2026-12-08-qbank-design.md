# Text practice Qbank

The user requested all questions from the extracted archive in the existing Qbank tab and explicitly corrected the approach: extract text, do not display screenshots, and make it usable for practice.

Use local OCR to recover question IDs, stems, choices, correct answer markers, and explanations. Group continuation pages by question ID within each block. Retain provenance in data and an import report. Never invent missing answers or silently treat uncertain matches as verified. Include incomplete records in a separate review filter so all source material is accounted for.

The practice interface uses the site's existing typography, teal accent (#0b6b74), light background (#f3f6f7), white surface, dark ink (#14262b), and existing dark theme. A compact filter row leads into one readable question with radio choices, check-answer/reveal, explanation, and previous/next navigation. Search, block/subject filters, shuffle, and locally saved progress support practice. No screenshots are copied to the site or displayed. Questions requiring a missing visual must be flagged and excluded from scored practice.

Approaches: screenshot cards were initially recommended but explicitly rejected by the user. Editable OCR text with conservative quality flags is now required. Rewriting medical content or inferring missing correct answers is outside scope. This is a static HTML/JS/JSON site; no new framework, remote OCR, or server dependency. Publishing is separate from this local change.

# Officer acceptance update

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

## What now runs locally

A fresh synthetic project explicitly activates a span-comparison rule. The schedule records B-81 at 30 m and B-82 at 18 m. The first drawing records B-81 at 25 m. The acceptance test verifies the 5 m discrepancy, the missing counterpart for B-82, both original files, the source bounds, the officer decision and retained historical trace after replacing the drawing with 30 m. A second synthetic owner can open their own project and receives 404 for the first owner's project, observation and original file. Authentication is substituted in that last check. Adding a second schedule value of 29 m for B-81 yields insufficient evidence and preserves all three comparison inputs.

The proof drawer loads source pages independently on demand through the existing authorized preview endpoint. Unique native PDF key/value lines now carry approximate source bounds where positioned text is available. Repeated identical lines remain page-level evidence. Existing stored proofs can still open their page without a highlight.

The field outbox now queries IndexedDB by user and project. Its version-2 upgrade creates indexes on existing stores. The user-wide queue limit and retry capture IDs continue to use their existing semantics. Production build and type checks passed. Physical-device migration, permission, offline replay and synchronization still require acceptance.

## Measured results

| Metric | Result |
|---|---|
| Local backend regression | 39 passed, 13 warnings |
| Native PDF span assignments | 5 correct of 5 automatic assignments against 7 labels |
| Source regions | 5 of 7 matched at intersection-over-union of at least 0.5 |
| Image-only span evidence | Both missed labels were on pages marked for review. Enabling local OCR generated review items but did not improve automatic span recall. |
| Sampled memory | Peak Python acceptance-test process RSS of 99.8 MiB, sampled every 20 ms in a separate run. Excludes renderer processes. |
| Initial two uploads | 0.509 seconds, 3 pages parsed and 3 numeric evaluations |
| Corrected drawing | 0.173 seconds, 1 page parsed and 1 numeric evaluation. One of five resulting checks changed. |

Timings cover one synthetic local run. They do not estimate hosted throughput. The five fixture PDFs use controlled layouts; the corrected drawing is part of the same scenario. These are regression measurements, not independent corpus accuracy estimates. Full per-file measurements appear in officer-review-native.jsonl and officer-review-ocr.jsonl.

## Reproduction

From backend run `python -m pytest -q`. To print the revision measurements run `python -m pytest -q -s -k officer_pdf_review_acceptance`. To score the labelled documents run `python -m marg.evaluate_parsing ../fixtures/officer-review/labels.json` with MARG_ENABLE_OCR set to 0 or 1.

The staging browser journey is in test/officer_browser_acceptance.py. It uses Python Playwright and its Chromium browser, an HTTPS synthetic staging URL and an officer account. The script creates a new synthetic project, activates its rule, uploads both PDFs, inspects the previews, saves a decision and uploads the revision. It saves a video after successful completion. No staging URL or test login was configured here and Playwright could not be installed from the available package index. The script passed Python syntax checking only. No hosted video was produced.

Live two-account Supabase isolation, large-project peak memory, shared-worker restart and physical phone-to-desktop evidence delivery remain open. The public demonstration verdict remains pending these checks.

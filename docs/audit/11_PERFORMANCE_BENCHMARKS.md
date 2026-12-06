# Performance & Scalability Benchmarks

> **GitHub Repository:** [https://github.com/Pranav-joshi02/Marg](https://github.com/Pranav-joshi02/Marg)

**Host Environment**: Windows x64 (`Python 3.13.2`, `Node v24.6.0`), `MARG_ENABLE_OCR=0` for native benchmarks, `MARG_ENABLE_OCR=1` (`Docling 2.156.0` + `RapidOCR 3.10.0`) for OCR benchmarks.

## 1. Document Extraction & Validation Benchmarks

| Corpus / Benchmark | Pages / Size | Elapsed Time | Throughput | Peak Memory | Output Counts |
| --- | --- | --- | --- | --- | --- |
| `test/Synthetic_DPR_NH999_Master.pdf` (Native + `pdftoppm` residuals) | 1,614 pages (4,183,151 B) | Extract `173.446 s`, Validate `0.987 s` | `0.107 s/page` extract | `80.94 MiB` (`tracemalloc` Python heap peak) | `68` batches, `27,874` blocks/facts, `3,305` records, `90` assets, `2,897` checks, `16` observations |
| `backend/marg/sample_gad.pdf` (Native) | 1 page | `0.141 s` | `0.141 s/page` | — | `6/6` labelled facts (100% precision & recall) |
| `fixtures/officer-review/schedule.pdf` | 1 page | `0.251 s` | `0.251 s/page` | — | `2/2` facts, `2/2` regions |
| `fixtures/officer-review/drawing.pdf` | 1 page | `0.120 s` | `0.120 s/page` | — | `1/1` fact, `1/1` region |
| `fixtures/officer-review/corrected-drawing.pdf` | 1 page | `0.135 s` | `0.135 s/page` | — | `1/1` fact, `1/1` region |
| `fixtures/officer-review/scanned-drawing.pdf` (`OCR=1`) | 1 page | `21.212 s` (includes weight load) | `21.212 s/page` | — | `0/1` auto-assigned; `3` review items flagged (`0` unflagged misses) |
| `fixtures/officer-review/mixed-report.pdf` (`OCR=1`) | 2 pages (1 native + 1 scan) | `2.902 s` | `1.451 s/page` | — | `1/2` auto-assigned (native page); `3` review items (`0` unflagged misses) |
| `test_officer_pdf_review_acceptance` (Revision increment) | 1-page corrected drawing | `0.173 s` vs `0.509 s` initial | — | `99.8 MiB` RSS (prior sampled run) | `1/5` checks changed; unchanged snapshot reused |

## 2. Frontend Build & Asset Footprint

- **Production build (`npm run build`, Next.js 16.5.0 Turbopack)**: Compiled in `874 ms`, TypeScript check in `3.5 s`, static export in `174 ms`.
- **Static JS/CSS output (`frontend/out/_next/static`)**: `34` files totaling `4,750,716` bytes (~4.53 MiB on disk across lazy-loaded chunks for Three.js, MapLibre/deck.gl, ECharts, and Cytoscape).
- **Landing animation sequence (`frontend/public/frames/`)**: `120` WebP frames (`1280×720`), `7,782,418` bytes total; progressive neighbor loader (`<= 3` concurrent requests, evicts frames `> 5` away while keeping frame `0`), `44` frames loaded during full desktop scroll sweep.

## 3. Optimizations Applied

1. **Eliminated 3D Corridor idle React re-renders (`corridor3d.tsx`)**: Diffing callout screen coordinates (`Math.round`) and measurement pill strings before `setCallouts` / `setMeasureScreen` eliminated ~30 React re-renders/sec when the 3D scene is stationary.
2. **Bounded 3D fact pagination & non-spatial BOQ filtering (`corridor3d.tsx`, `corridor3d-data.ts`)**: Paginated `/facts` up to 2,000 items and filtered unlocated BOQ/take-off items (`E-01`..`12.3`) from 3D alignment clutter.
3. **Hybrid vector + FTS clause query (`repository.py`)**: Single-trip SQL fallback avoids extra client roundtrips when vector embeddings are partial.
4. **Streaming ZIP extraction (`extraction.py`)**: Bounds peak decompression memory to `MAX_BYTES` (24 MiB).

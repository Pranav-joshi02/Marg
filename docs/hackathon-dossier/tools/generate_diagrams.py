"""Generate crisp, high-resolution engineering architecture diagrams for the MARG Hackathon 8.0 dossier."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)

W, H = 2200, 1280

# Palette
BG = (248, 250, 252)
NAVY = (16, 38, 63)
TEAL = (8, 126, 131)
ORANGE = (229, 85, 23)
SLATE = (71, 85, 105)
MUTED = (100, 116, 139)
BORDER = (203, 213, 225)
WHITE = (255, 255, 255)
PANEL_BLUE = (239, 246, 255)
PANEL_TEAL = (240, 253, 250)
PANEL_AMBER = (255, 247, 237)
PANEL_SLATE = (241, 245, 249)
PANEL_GREEN = (240, 253, 244)
GREEN = (21, 128, 61)
RED = (185, 28, 28)


def load_font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
    ]
    for c in candidates:
        p = Path(c)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                pass
    return ImageFont.load_default()


F_TITLE = load_font(38, True)
F_SUB = load_font(22, False)
F_SEC = load_font(24, True)
F_BOX_H = load_font(22, True)
F_BOX_B = load_font(18, False)
F_TAG = load_font(17, True)
F_ARROW = load_font(17, True)


def new_canvas(title, subtitle, tag="MARG ARCHITECTURE"):
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    # Top header bar
    draw.rectangle([0, 0, W, 112], fill=NAVY)
    draw.rectangle([0, 112, W, 118], fill=TEAL)
    draw.text((48, 22), title, font=F_TITLE, fill=WHITE)
    draw.text((48, 70), subtitle, font=F_SUB, fill=(203, 213, 225))
    # Badge on right
    bw = 330
    draw.rounded_rectangle([W - bw - 48, 32, W - 48, 80], radius=8, fill=TEAL)
    bbox = draw.textbbox((0, 0), tag, font=F_TAG)
    tw = bbox[2] - bbox[0]
    draw.text((W - 48 - bw / 2 - tw / 2, 44), tag, font=F_TAG, fill=WHITE)
    # Footer
    draw.line([(40, H - 46), (W - 40, H - 46)], fill=BORDER, width=2)
    draw.text((48, H - 36), "MARG (Multi-source Audit & Road Governance)  |  NHAI Innovation Hackathon 8.0 Technical Architecture", font=F_BOX_B, fill=MUTED)
    return img, draw


def group(draw, x, y, w, h, title, fill=PANEL_SLATE, border=BORDER, title_color=NAVY):
    draw.rounded_rectangle([x, y, x + w, y + h], radius=14, fill=fill, outline=border, width=3)
    draw.text((x + 20, y + 14), title, font=F_SEC, fill=title_color)
    draw.line([(x + 16, y + 50), (x + w - 16, y + 50)], fill=border, width=2)


def wrap_lines(draw, text, font, max_w):
    lines = []
    for raw in text.split("\n"):
        words = raw.split(" ")
        cur = ""
        for word in words:
            cand = (cur + " " + word).strip()
            if draw.textbbox((0, 0), cand, font=font)[2] <= max_w:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def box(draw, x, y, w, h, title, body="", accent=TEAL, fill=WHITE, title_fill=NAVY):
    draw.rounded_rectangle([x + 3, y + 4, x + w + 3, y + h + 4], radius=10, fill=(226, 232, 240))
    draw.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=fill, outline=accent, width=3)
    draw.rounded_rectangle([x, y, x + w, y + 40], radius=10, fill=accent)
    draw.rectangle([x, y + 26, x + w, y + 40], fill=accent)
    draw.text((x + 14, y + 8), title, font=F_BOX_H, fill=WHITE)
    if body:
        lines = wrap_lines(draw, body, F_BOX_B, w - 28)
        yy = y + 52
        for ln in lines:
            if yy + 22 > y + h - 8:
                break
            draw.text((x + 14, yy), ln, font=F_BOX_B, fill=SLATE)
            yy += 24


def arrow(draw, x1, y1, x2, y2, label="", color=NAVY, width=4):
    draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    head = 15
    p1 = (x2 - head * math.cos(ang - 0.42), y2 - head * math.sin(ang - 0.42))
    p2 = (x2 - head * math.cos(ang + 0.42), y2 - head * math.sin(ang + 0.42))
    draw.polygon([(x2, y2), p1, p2], fill=color)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        bb = draw.textbbox((0, 0), label, font=F_ARROW)
        lw, lh = bb[2] - bb[0], bb[3] - bb[1]
        draw.rounded_rectangle([mx - lw / 2 - 8, my - lh / 2 - 5, mx + lw / 2 + 8, my + lh / 2 + 5], radius=6, fill=WHITE, outline=BORDER, width=2)
        draw.text((mx - lw / 2, my - lh / 2 - 1), label, font=F_ARROW, fill=color)


def save(img, name):
    p = OUT_DIR / name
    img.save(str(p), "PNG", optimize=True)
    print("generated", p.name)


# 1. End-to-End System Overview
def diag_01():
    img, d = new_canvas(
        "MARG End-to-End System Architecture",
        "Deterministic Multi-Source DPR Extraction, Decimal Validation, Proof Governance & Dual-Mode Persistence",
        "SYSTEM OVERVIEW",
    )
    group(d, 40, 145, 500, 1050, "1. Client Layer (Next.js 16 + PWA)", PANEL_BLUE, (147, 197, 253))
    box(d, 70, 215, 440, 165, "Public Narrative & Onboarding", "LandingPage (/): 121-frame WebP diorama\n/about & /working: Interactive architecture\nPresentation Mode / Supabase JWT Login", TEAL)
    box(d, 70, 410, 440, 260, "Officer Command Center (14 Views)", "Overview, Documents, Corridor (MapLibre+deck.gl)\nModel3D (Three.js), Crossings (SVG + Preview)\nData Explorer, Geometry (ECharts), Cost\nObservations (Poppler Proof), Rules, Revisions", NAVY)
    box(d, 70, 700, 440, 220, "Field Evidence Mobile PWA (/field)", "Service Worker (sw.js marg-next-shell-v1)\nIndexedDB (marg-field v2): offline outbox\nGPS capture + consent + 24 MiB photo cap\nIdempotent retry via capture_id UUID", ORANGE)
    box(d, 70, 950, 440, 210, "Client API Bridge (lib/api.ts)", "Bearer JWT attachment + ApiError handling\nXHR upload progress + DprParsingLoader\n30s state poll + Supabase Realtime marg_events", SLATE)

    group(d, 610, 145, 920, 1050, "2. FastAPI Backend & Deterministic Engine (backend/marg/)", PANEL_TEAL, (94, 234, 212))
    box(d, 640, 215, 860, 145, "REST API v1 & Security Middleware (api.py)", "RBAC: owner / officer / uploader / expert / committee / auditor / field\nX-Request-ID, Cache-Control: no-store, CSP default-src 'none' SVG banners\nOptimistic locking (version) + can_resolve passing check gate (HTTP 409)", NAVY)
    box(d, 640, 390, 415, 250, "Multi-Format Extraction", "extraction.py: identify() + safe_zip() <= 24 MiB\nPDF: inspect_layout(), table_rows(), residuals()\npage_batches.py: 24p chunks + .json.gz cache\ncost_register.py + curve_register.py\ndimensions.py (vector witness-line pairing)\nXLSX (defusedxml), DXF (ezdxf), GeoJSON", TEAL)
    box(d, 1085, 390, 415, 250, "Deterministic Validation", "validation.py: Decimal + Indian 2,2,3 + SI\n(chainage_system, asset_id) identity isolation\nCOVERAGE, SPAN, WIDTH, BOQ, X04, B01-B04\nTri-state: pass / fail / insufficient_evidence\nrevision(): SHA-256 fingerprint deduplication", TEAL)
    box(d, 640, 670, 415, 220, "Crossings & Analytics", "crossings.py: 10-slot EvidenceIndex\nNon-publishing preview simulator (L x W x D)\nDuckDB ephemeral analytics aggregation\nCSV (csv_safe) & JSON review pack exports", SLATE)
    box(d, 1085, 670, 415, 220, "Leased Worker & OCR/Render", "worker.py: FOR UPDATE SKIP LOCKED\n45-min lease + 60s heartbeat + 3 attempts\nPoppler pdftoppm (768/1400/2200 px)\nOptional Tesseract TSV OCR (MARG_ENABLE_OCR)", ORANGE)
    box(d, 640, 920, 860, 240, "Decoupled Optional AI Providers (providers.py)", "Ollama /api/embed -> 768-dim float vectors ONLY for registered standards clauses\nGemini generateContent -> ONLY static 'mapping' & 'proof' formatting help (<100 words)\nZero DPR documents or BOQ figures ever transmitted to external LLMs", GREEN)

    group(d, 1600, 145, 560, 1050, "3. Persistence & Storage Layer", PANEL_AMBER, (253, 186, 116))
    box(d, 1630, 215, 500, 220, "Local Mode (MARG_MODE=local)", "SQLite: .marg/workspace.sqlite3\nTables: workspaces + audit\nLocal FS blobs: .marg/objects/{key}\nIn-process synchronous extraction", SLATE)
    box(d, 1630, 465, 500, 455, "Shared Production (Supabase PG 15)", "marg.workspaces (JSONB state + id check)\nmarg.audit (audit_append_only trigger)\nmarg.ingestion_jobs (leased worker queue)\nmarg.marg_locations (PostGIS Point 4326 GiST)\nmarg.marg_clause_index (tsvector + vector 768)\npublic.marg_members & marg_events (RLS + RT)", NAVY)
    box(d, 1630, 950, 500, 210, "Private Object Storage", "Bucket: marg-private (public=false, 24 MiB cap)\nOriginals, extracted .gz batches, field photos\nContent-addressed SHA-256 keys", ORANGE)

    arrow(d, 540, 295, 640, 295, "HTTPS/JSON", NAVY)
    arrow(d, 540, 790, 640, 790, "Multipart", ORANGE)
    arrow(d, 1055, 515, 1085, 515, "Facts", TEAL)
    arrow(d, 1500, 300, 1630, 300, "SQLite", SLATE)
    arrow(d, 1500, 560, 1630, 600, "psycopg", NAVY)
    arrow(d, 1500, 1020, 1630, 1040, "Service Key", ORANGE)
    save(img, "arch_01_system_overview.png")


# 2. Innovation: Proof-Carrying Pipeline & Abstention
def diag_02():
    img, d = new_canvas(
        "Proof-Carrying Validation & Abstention Pipeline",
        "Exact Decimal Arithmetic, Chainage System Isolation, Tri-State Outcomes & SHA-256 Proof Fingerprinting",
        "INNOVATION ENGINE",
    )
    box(d, 60, 190, 380, 240, "1. Raw Extracted Claims", "Source file ID, filename, locator\n(CSV R2C5, Page 1 bbox, DXF handle)\nRaw token + formula state\nRole: schedule | drawing | boq | report", SLATE)
    box(d, 510, 190, 430, 240, "2. Decimal & Unit Normalizer", "Western (1,234.50) & Indian (12,34,567)\nReject ambiguous '12,5' -> (None, None)\nChainage: '12+400' / 'km 12.4' -> 12400 m\nUnits: mm/cm/km/ft -> m (Decimal)", TEAL)
    box(d, 1010, 190, 430, 240, "3. Reference-System Isolation", "Enforce single asset_id per row\nEnforce <= 1 chainage_system per row\nQuarantine Excel formulas (usable=False)\nIdentity key = f'{system}:{asset_id}'", NAVY)
    box(d, 1510, 190, 630, 240, "4. Tri-State Evaluator (evaluate)", "Compare schedule vs drawing/report\nProduct: qty * rate vs amount (B01)\nEmbedded Rate Join & Rounding (B02-B04)\nCurve Schedule vs Plan (X04)", GREEN)

    arrow(d, 440, 310, 510, 310, "raw", SLATE)
    arrow(d, 940, 310, 1010, 310, "SI Dec", TEAL)
    arrow(d, 1440, 310, 1510, 310, "facts", NAVY)

    group(d, 60, 500, 2080, 320, "5. Deterministic Tri-State Decision Branches (Zero Silent False Passes)", PANEL_SLATE, BORDER)
    box(d, 100, 575, 620, 210, "PASS (Verified Agreement)", "|a - b| <= tolerance (e.g., B-08: |24 - 24| = 0 m)\nIf prior revision had active failure:\nOld observation -> current=False, revalidation='pass'\nSets can_resolve=True (officer must close)", GREEN, PANEL_GREEN)
    box(d, 790, 575, 620, 210, "FAIL (Proof-Carrying Deficiency)", "|a - b| > tolerance (e.g., B-07: |30 - 25| = 5 m)\nEmits trace + rule_version + inputs[] + bbox\nCreates state='machine_proposed' observation\nTracks severity + separate officer severity_override", RED, PANEL_AMBER)
    box(d, 1480, 575, 620, 210, "INSUFFICIENT EVIDENCE (Explicit Abstention)", "Missing counterpart (e.g., B-14 not in GAD)\nUnspecified system (system=='unspecified')\nAmbiguous multi-operand (B-81: 30m & 29m)\nUnverified Excel formula or OCR candidate", ORANGE, PANEL_BLUE)

    arrow(d, 1650, 430, 410, 575, "within tol", GREEN)
    arrow(d, 1825, 430, 1100, 575, "exceeds tol", RED)
    arrow(d, 2000, 430, 1790, 575, "missing / ambig", ORANGE)

    group(d, 60, 870, 2080, 310, "6. Revision Fingerprinting & Officer Adjudication Gate (revision() + api.py)", PANEL_TEAL, (94, 234, 212))
    box(d, 100, 945, 630, 205, "SHA-256 Policy & Check Fingerprint", "Policy hash = SHA256(manifest + active rules)\nCheck fingerprint = SHA256(rule_ver, cat, outcome, trace, inputs)\nFast path when unchanged & NORMALIZATION_VERSION==7 (~0.173 s)", NAVY)
    box(d, 790, 945, 630, 205, "check_results Snapshot Deduplication", "Unchanged fingerprints reuse existing check ID\nChanged source re-parses ONLY changed file; retains unchanged facts\nPrior failure superseded cleanly without losing history", TEAL)
    box(d, 1480, 945, 620, 205, "Optimistic Lock & Resolution Guard", "POST /observations/{id}/decisions requires version match (409)\naction='resolved' blocked with HTTP 409 unless passing_recheck()==True\nAppends immutable entry to marg.audit", ORANGE)
    arrow(d, 730, 1048, 790, 1048, "dedup", NAVY)
    arrow(d, 1420, 1048, 1480, 1048, "gate", TEAL)
    save(img, "arch_02_innovation_proof_pipeline.png")


# 3. Vector Dimension Extraction & Crossings Commercial Simulator
def diag_03():
    img, d = new_canvas(
        "Vector PDF Dimension Extraction & Crossing Commercial Simulator",
        "Witness-Line Geometry Pairing (dimensions.py) + 10-Slot Dossier (crossings.py) + Non-Publishing Delta Preview",
        "DRAWINGS & CROSSINGS",
    )
    group(d, 40, 150, 1020, 500, "A. Vector PDF Witness-Line Extraction (backend/marg/dimensions.py)", PANEL_BLUE, (147, 197, 253))
    box(d, 70, 220, 440, 180, "1. Content Stream Visitor", "Requires unrotated page & no /XObject\nIntercepts PDF ops: m, l, S, s, B, b, re\nApplies Current Transformation Matrix (cm)\nCaps: 3,500 segments & 300 labels/page", NAVY)
    box(d, 560, 220, 470, 180, "2. Witness-Line & Span Pairing", "Vertical witness: |dx| < 0.5, |dy| >= 4\nHorizontal span: |dy| < 0.5, |dx| >= 10\nMatches endpoints terminating on 2 witness lines\n(+-1.0 pt vertical overlap & horizontal gap)", TEAL)
    box(d, 70, 435, 960, 185, "3. Label Binding & SVG Context Capture", "Regex matches metric label (e.g. '25 m') with 0 <= y_label - y_span <= 16 inside [x_left, x_right]\nRejects if >1 label matches; stores normalized [0..1] bbox + up to 120 nearby context segments in block['dimension']\nFrontend Drawing SVG renders interactive zoomable witness lines without re-parsing PDF", GREEN)
    arrow(d, 510, 310, 560, 310, "segments", NAVY)
    arrow(d, 795, 400, 795, 435, "paired", TEAL)

    group(d, 1120, 150, 1040, 500, "B. 10-Slot Crossing Evidence Dossier (backend/marg/crossings.py)", PANEL_TEAL, (94, 234, 212))
    box(d, 1150, 220, 460, 180, "EvidenceIndex & Candidate Discovery", "Indexes blocks, table rows & >=10-word passages\nSearches schedule by asset_id, village, road_name\nSurfaces clickable candidates without auto-linking", TEAL)
    box(d, 1650, 220, 480, 180, "10 Governed Evidence Slots", "request | decision | mapping | schedule\ndrawing | takeoff | boq | omission\nexclusion | response\nRole check + revision concurrency guard (409)", NAVY)
    box(d, 1150, 435, 980, 185, "Completeness & Chainage-Equation Questions (describe())", "If decision=='approved' and no exclusion link: raises open questions for unlinked/superseded schedule, drawing, takeoff, boq\nIf consultation citation uses different chainage_system than schedule: requests explicit mapping (chainage equation)\nFeeds directly into field task assignment & observation references", ORANGE)
    arrow(d, 1610, 310, 1650, 310, "links", TEAL)
    arrow(d, 1890, 400, 1890, 435, "audit", NAVY)

    group(d, 40, 690, 2120, 490, "C. Non-Publishing Commercial Impact Simulator (POST .../crossings/{case_id}/preview)", PANEL_AMBER, (253, 186, 116))
    box(d, 80, 765, 580, 180, "Baseline Quantities (quantities())", "Verifies takeoff item_id == BOQ item_id\nVerifies unit in ('m3', 'm^3') & currency == 'INR'\nBaseline: 20 x 6 x 1 = 120 m^3 @ Rs 8,000/m^3\nBaseline Cost = Rs 9,60,000", NAVY)
    box(d, 760, 765, 620, 180, "Officer What-If Input (Draft Dimensions or CSV)", "Mode 1: Three dimensions (L, W, D) e.g. 20 x 6 x 1.2\nMode 2: Draft takeoff CSV upload (<= 256 KB)\n@model_validator(one_input) enforces exclusive input\nDraft Volume = 144 m^3 -> Cost = Rs 11,52,000", TEAL)
    box(d, 1480, 765, 640, 180, "Computed Commercial Delta (Zero State Mutation)", "Volume Delta: +24.0 m^3 (+20%)\nCost Delta: +Rs 1,92,000 INR\nZero mutation to workspaces.state or BOQ\nGuides pre-approval design appraisal", GREEN)
    box(d, 80, 975, 2040, 175, "End-to-End Traceability Example (U-04 Underpass)", "Consultation Request/Approval (05_crossing_consultation.csv) -> Schedule Row (U-04 Ch. 18+910) -> Vector GAD Dimension (25 m) -> Take-off (20x6x1 m^3, item 12.3) -> BOQ Rate (Rs 8,000/m^3) -> Preview (+Rs 1,92,000) -> Optional Field Geofence Task", SLATE, PANEL_SLATE)
    arrow(d, 660, 855, 760, 855, "compare", NAVY)
    arrow(d, 1380, 855, 1480, 855, "delta", TEAL)
    save(img, "arch_03_vector_dimension_crossings.png")


# 4. Feasibility Dual Runtime & Security Hardening
def diag_04():
    img, d = new_canvas(
        "Dual-Runtime Deployment & Defense-in-Depth Security Architecture",
        "Zero-Code-Fork Local SQLite vs Shared Supabase Runtime + Ingestion Quarantine, Formula Safety & Offline PWA Sync",
        "FEASIBILITY & SECURITY",
    )
    group(d, 40, 145, 1020, 520, "A. Defense-in-Depth Ingestion & Export Security Pipeline", PANEL_AMBER, (253, 186, 116))
    box(d, 70, 215, 450, 195, "1. Archive & Magic-Byte Quarantine", "identify(): inspects %PDF-, PNG/JPG/TIFF/WebP, PK\\x03\\x04\nsafe_zip(): 64 KiB streaming read, MAX_BYTES=24 MiB\nRejects traversal (.. / drive / abs), symlinks,\nencrypted entries, depth >= 2, >100 files", RED)
    box(d, 580, 215, 450, 195, "2. XML, Formula & Banner Hardening", "workbook.py: defusedxml blocks XXE & external rels\nFormula cells (<f>) quarantined as usable=False\nvalidate_banner_image(): blocks <script>, foreignObject,\nonload=/onerror=, javascript: in SVGs (<5 MiB)\nServed with CSP: default-src 'none'", ORANGE)
    box(d, 70, 445, 960, 190, "3. API Response & Export Guards (api.py)", "Middleware injects X-Request-ID, Cache-Control: private, no-store, X-Content-Type-Options: nosniff\ncsv_safe(): prefixes cells starting with =, +, -, @ with single quote (') to prevent Excel formula injection\nRBAC authorize(): field role receives HTTP 403 on observations, sources/original, crossings, and admin events", NAVY)
    arrow(d, 520, 312, 580, 312, "verified", RED)
    arrow(d, 550, 410, 550, 445, "clean", ORANGE)

    group(d, 1120, 145, 1040, 520, "B. Dual-Mode Runtime Switching (MARG_MODE=local | shared)", PANEL_TEAL, (94, 234, 212))
    box(d, 1150, 215, 460, 420, "MARG_MODE = local (Air-Gapped / Eval)", "Auth: synthetic 'local-reviewer'\nDB: SQLite (.marg/workspace.sqlite3)\nBlobs: .marg/objects/ atomic write\nExecution: synchronous upload commit\nGeofence: Haversine / Python fallback\nAnalytics: DuckDB 1.4.3 / Python fallback\nZero external network calls required", SLATE)
    box(d, 1660, 215, 470, 420, "MARG_MODE = shared (Supabase Cloud)", "Auth: Supabase JWT (/auth/v1/user)\nDB: PostgreSQL 15 + PostGIS 3.3.7 + pgvector\nRLS: rowsecurity=true on all 7 tables\nBlobs: marg-private bucket (24 MiB limit)\nQueue: HTTP 202 -> marg.worker (45m lease)\nEvents: Supabase Realtime marg_events\nGeofence: PostGIS ST_Distance(Point, 4326)", NAVY)

    group(d, 40, 705, 2120, 480, "C. Offline-First Mobile Field Verification PWA & PostGIS Geofencing", PANEL_BLUE, (147, 197, 253))
    box(d, 80, 780, 560, 190, "1. Mobile PWA Offline Capture (field.tsx)", "Service Worker caches Next.js static shell\nIndexedDB (marg-field v2) caches assigned tasks\nEngineer captures photo + consent + GPS fix\nCaps: 24 MiB/photo, 12 photos / 48 MiB outbox", TEAL)
    box(d, 740, 780, 640, 190, "2. Idempotent Retry & Replay Guard (api.py)", "Upload sends capture_id UUID + payload\nServer computes request_signature (SHA-256)\nSame ID + same sig -> HTTP 201 idempotent return\nSame ID + different payload -> HTTP 409 Conflict", NAVY)
    box(d, 1480, 780, 640, 190, "3. PostGIS Geofence Classification (location_status)", "ST_Distance(target_point, captured_point)\nwithin: dist + accuracy <= radius (100 m)\noutside: dist - accuracy > radius\nuncertain: error band overlaps boundary\nunverified: accuracy > 30 m or drift > 60 s", GREEN)
    box(d, 80, 1000, 2040, 150, "Verified Audit Evidence (5 December 2026)", "47/47 pytest checks passed (45.80 s)  |  0 npm production vulnerabilities  |  Live Supabase RLS cross-user isolation verified (HTTP 404 & [])  |  Mobile 390x844 Playwright verified", SLATE, PANEL_SLATE)
    arrow(d, 640, 875, 740, 875, "reconnect", TEAL)
    arrow(d, 1380, 875, 1480, 875, "lon, lat", NAVY)
    save(img, "arch_04_feasibility_dual_runtime.png")


# 5. Scalability: Checkpointed Batching & Leased Worker
def diag_05():
    img, d = new_canvas(
        "Checkpointed 24-Page Batching & Leased Worker Architecture",
        "Bounded 80.94 MiB Heap Execution on 1,614-Page DPRs + PostgreSQL FOR UPDATE SKIP LOCKED Crash Recovery",
        "SCALABILITY & RECOVERY",
    )
    group(d, 40, 145, 1180, 1040, "A. Adaptive Checkpointed Batch Engine (page_batches.py)", PANEL_TEAL, (94, 234, 212))
    box(d, 75, 215, 1110, 135, "1. Trigger & Deterministic Cache Key", "Triggered when PDF pages > 120 OR single-pass blocks exceed ITEM_LIMIT (40,000)\nCache Key = SHA256(source_sha256, role, MARG_ENABLE_OCR, pypdf_ver, pdftoppm_path, tesseract_path, adapter_code_hashes)", NAVY)
    box(d, 75, 385, 530, 230, "2. 24-Page Window & Bisection", "Iterates [1..24], [25..48], ... (68 batches on NH999)\nTracks cross-page table header_stamp\nIf block count hits 40,000 and first < last:\nRecursively bisects [first..mid], [mid+1..last]\nDown to 1-page granularity with zero drops", TEAL)
    box(d, 655, 385, 530, 230, "3. Checkpoint & Retry Gate", "Skips checkpoint write if retry_fields present:\n('OCR unavailable', 'OCR crop unavailable',\n'page extraction error', 'render unavailable')\nOtherwise writes atomic .json.gz checkpoint\nRe-uploads of identical PDFs load in <1 s", ORANGE)
    box(d, 75, 655, 1110, 225, "4. Off-Snapshot Blob Hydration & uuid5 Re-Keying", "Uploads compressed batch payload to {project_id}/extraction/{sha256}.gz (never bloats workspaces.state JSON)\nRe-keys block IDs deterministically via uuid5(NAMESPACE_URL, source_id + '/' + old_id)\nSummarizes narrative text, unmapped columns, and unassigned visual regions per page\nHydrates full page blocks on-demand via GET .../sources/{sid}/batches/{first}", GREEN)
    box(d, 75, 915, 1110, 235, "5. Measured NH999 Stress Benchmark (1,614 Pages / 4.18 MB)", "Native + Poppler residuals: 173.446 s (0.107 s/page)  |  Native structure only: 95.2 s (0.059 s/page)\nPeak Python heap (tracemalloc): 80.94 MiB  |  Validation of 2,897 checks across 90 assets: 0.987 s\n68 batches committed cleanly -> 27,874 blocks/facts, 3,305 records, 16 observations", SLATE, PANEL_SLATE)
    arrow(d, 340, 350, 340, 385, "window", NAVY)
    arrow(d, 605, 500, 655, 500, "packet", TEAL)
    arrow(d, 630, 615, 630, 655, "persist", GREEN)

    group(d, 1280, 145, 880, 1040, "B. Leased Distributed Worker (worker.py)", PANEL_BLUE, (147, 197, 253))
    box(d, 1315, 215, 810, 160, "1. Non-Blocking Upload Enqueue (HTTP 202)", "POST /uploads stores original blobs -> repo.queue_ingestion()\nInserts row into marg.ingestion_jobs (state='queued', attempt=0)\nReturns job_id immediately; UI polls GET /jobs/{job_id} every 2s", NAVY)
    box(d, 1315, 410, 810, 200, "2. Atomic Claim & Lease Acquisition", "claim_ingestion() fails expired jobs with attempt >= 3\nSELECT ... WHERE state='queued' OR (state='running' AND lease_until < now())\nFOR UPDATE SKIP LOCKED (zero double-claims across workers)\nSets attempt = attempt + 1, lease_until = now() + 45 minutes", TEAL)
    box(d, 1315, 645, 810, 185, "3. 60-Second Heartbeat Daemon Thread", "Spawns Thread renewing lease_until every 60s via renew_ingestion()\nIf renewal returns False (lease stolen after stall):\nSets stop Event to abort processing before state mutation", ORANGE)
    box(d, 1315, 865, 810, 285, "4. Lease-Verified Commit & Backoff Retry", "commit_upload() asserts WHERE id=? AND attempt=? AND state='running'\nAND lease_until > now() inside single DB transaction (rowcount == 1)\nOn transient Exception: fail_ingestion(retry=True), backoff 2^attempt s\nOn HTTPException: fail_ingestion(retry=False) -> state='failed'", GREEN)
    arrow(d, 1720, 375, 1720, 410, "poll 2s", NAVY)
    arrow(d, 1720, 610, 1720, 645, "lease 45m", TEAL)
    arrow(d, 1720, 830, 1720, 865, "commit", ORANGE)
    save(img, "arch_05_scalability_batch_worker.png")


# 6. Database Schema, RLS & PostGIS/pgvector Trust Boundaries
def diag_06():
    img, d = new_canvas(
        "PostgreSQL / PostGIS / pgvector Schema & RLS Trust Boundaries",
        "Schema Separation (marg vs public), Append-Only Audit Trigger, Spatial GiST Index & Hybrid Vector/FTS Search",
        "DATA & GOVERNANCE SCHEMA",
    )
    group(d, 40, 145, 1380, 1040, "Private Schema: marg (REVOKE ALL FROM public, anon, authenticated)", PANEL_SLATE, NAVY)
    box(d, 75, 220, 620, 210, "marg.workspaces", "id text PRIMARY KEY\nstate text NOT NULL CHECK ((state::jsonb->>'id') = id)\nStores sources, facts, assets, check_results,\nobservations, revisions, crossings, rules, field", NAVY)
    box(d, 745, 220, 640, 210, "marg.audit (Immutable Ledger)", "seq bigint GENERATED ALWAYS AS IDENTITY PK\nproject_id text FK -> marg.workspaces(id)\npayload text NOT NULL  |  INDEX (project_id, seq DESC)\nTRIGGER audit_append_only: blocks UPDATE/DELETE/TRUNCATE", RED)
    box(d, 75, 470, 620, 220, "marg.ingestion_jobs", "id text PK  |  project_id FK  |  actor text\npayload text  |  state IN ('queued','running','completed','failed')\nattempt int  |  available_at timestamptz  |  lease_until timestamptz\nINDEX ingestion_job_claim(state, available_at, lease_until)", ORANGE)
    box(d, 745, 470, 640, 220, "marg.marg_locations (PostGIS 3.3.7)", "project_id text FK  |  task_id text\npoint extensions.geography(Point, 4326) NOT NULL\nPRIMARY KEY (project_id, task_id)\nINDEX marg_locations_geo USING GIST (point)", TEAL)
    box(d, 75, 730, 1310, 230, "marg.marg_clause_index (pgvector 0.8.2 + Full-Text Search)", "project_id text FK  |  id text  |  content text NOT NULL  |  PRIMARY KEY (project_id, id)\nfts tsvector GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED  [GIN index]\nembedding extensions.vector(768)  [cosine <=> operator via Ollama nomic-embed-text]\nHybrid Query: vector top-25 unioned with plainto_tsquery('simple', q) ts_rank fallback", GREEN)
    box(d, 75, 990, 1310, 160, "Private Object Storage Bucket: storage.buckets ('marg-private')", "public = false  |  file_size_limit = 25,165,824 bytes (24 MiB)  |  Accessed solely via backend SERVICE_KEY\nKeys: {project}/sources/{sha256}, {project}/extraction/{sha256}.gz, {project}/field/{sha256}, {project}/banner/{sha256}", SLATE)

    group(d, 1480, 145, 680, 1040, "Public Schema (RLS Enabled) + Analytical Engine", PANEL_BLUE, TEAL)
    box(d, 1515, 220, 610, 270, "public.marg_members (RLS)", "project_id text FK  |  user_id uuid FK -> auth.users(id)\nPRIMARY KEY (project_id, user_id)\nRLS Policy marg_members_self:\nFOR SELECT TO authenticated USING (user_id = auth.uid())\nZero INSERT/UPDATE/DELETE grants to anon/authenticated", NAVY)
    box(d, 1515, 530, 610, 310, "public.marg_events (Supabase Realtime)", "seq bigint IDENTITY PK  |  project_id FK\nrevision int CHECK (revision >= 0)  |  event_type text\nRLS Policy marg_events_members:\nEXISTS (SELECT 1 FROM public.marg_members WHERE project_id & uid)\nPublished to supabase_realtime for live UI sync", TEAL)
    box(d, 1515, 880, 610, 270, "Ephemeral DuckDB 1.4.3 Analytics", "In-memory DuckDB instance inside GET /analytics\nComputes outcome distributions across check_results\nGraceful native Python fallback if DuckDB absent\nZero persistent analytical state drift", GREEN)

    arrow(d, 695, 325, 745, 325, "append", RED)
    arrow(d, 1385, 290, 1515, 290, "membership", NAVY)
    arrow(d, 1385, 390, 1515, 610, "realtime ping", TEAL)
    save(img, "arch_06_database_erd_security.png")


# 7. Frontend SPA & Visualization Architecture
def diag_07():
    img, d = new_canvas(
        "Frontend Next.js 16 SPA, Visualization Engines & Field PWA",
        "15-Route Officer Workspace, 121-Frame WebP Scroll Diorama, Three.js 3D Corridor Twin & Offline Outbox",
        "PRESENTATION & UI",
    )
    group(d, 40, 145, 640, 1040, "1. Public Narrative & App Shell (app.tsx)", PANEL_BLUE, (147, 197, 253))
    box(d, 70, 215, 580, 240, "Public Marketing & Walkthroughs", "/ (LandingPage): 121-frame WebP <canvas>\nProgressive stride preload [16,8,4,2,1] + +-8 window\nExponential damping 1 - exp(-13*dt), STUDIO_BG #e8e7de\n/about & /working: Interactive 6-stage explorer & SVG flows", TEAL)
    box(d, 70, 485, 580, 280, "ProjectShell & Session Sync", "Keyed by ${id}:${summary} (lightweight summary mode)\n30s interval polling + Supabase Realtime marg:${id}\nRBAC guard: role=='field' locked to /field route\nPrefers-reduced-motion + persistent Motion toggle\nBanner pre-validation (5 MiB SVG/PNG/JPEG)", NAVY)
    box(d, 70, 795, 580, 355, "Client Transport & Offline Cache (lib/)", "api.ts: Bearer JWT injection, ApiError mapping,\nlocalhost:5173 -> :8000 fallback, XHR upload progress\noffline.ts: IndexedDB 'marg-field' v2\nStores: 'captures' (userProject idx) & 'tasks'\nDprParsingLoader: 150ms ticker + 2s /jobs poll", SLATE)

    group(d, 740, 145, 720, 1040, "2. 15 Workspace Governance Modules", PANEL_TEAL, (94, 234, 212))
    box(d, 770, 215, 660, 200, "Appraisal & Evidence Review (review.tsx)", "Documents: multi-upload, role selector, supersedes\nEvidence: residuals, original download, batch loader,\non-demand Poppler PNG crop + #e55517 bbox\nObservations: filter, <dialog> proof, severity override", NAVY)
    box(d, 770, 440, 660, 210, "Crossings & Geometry Registers (crossings.tsx, modules.tsx)", "Crossings: 10-slot dossier, SVG vector witness lines,\ndebounced candidate picker, LxWxD commercial preview\nGeometry: 10 SI metric selectors, paginated /facts\nCost: BOQ coverage + B01-B04 arithmetic table", TEAL)
    box(d, 770, 675, 660, 215, "Governance, Revisions & Admin (modules.tsx)", "Rules: Hybrid FTS+pgvector clause search + Rule DSL\nRevisions: Rev-by-rev changed sources & checks diff\nReports: Filtered JSON review pack + csv_safe CSV\nAdmin: Audit events, DuckDB analytics, member roles", GREEN)
    box(d, 770, 915, 660, 235, "Field Operations Workspace (field.tsx)", "Desktop task assignment (lat/lon/radius/accuracy)\nMobile 390x844 camera + GPS consent capture\nOffline queue/replay with capture_id deduplication\nOfficer photo verification (verified | rejected)", ORANGE)

    group(d, 1520, 145, 640, 1040, "3. Lazy-Loaded Visualization Suite (visual/)", PANEL_AMBER, (253, 186, 116))
    box(d, 1550, 215, 580, 320, "Three.js 3D Corridor Twin (corridor3d.tsx)", "Equirectangular projection -> 72x56 terrain mesh\nCatmullRomCurve3 carriageway/shoulder/median ribbons\nFilters non-spatial BOQ clutter; paginates 2,000 facts\nColor modes: Audit Status | Chainage System | Category\nCamera presets (ISO/TOP/LEFT/FRONT), fly-through,\nraycast distance/area tool, zero-idle-render diffing", NAVY)
    box(d, 1550, 560, 580, 180, "MapLibre GL + deck.gl (map.tsx)", "Self-contained #153748 dark-teal style (no external tiles)\ndeck.gl ScatterplotLayer + GeoJSON alignment line\nfitBounds padding 48, interactive asset selection", TEAL)
    box(d, 1550, 765, 580, 175, "ECharts & Three.js Width Schematic", "chart.tsx: Tree-shaken ScatterChart (km vs metric)\nsection.tsx: 3D deck/span width schematic\nResizeObserver + deterministic unmount disposal", GREEN)
    box(d, 1550, 965, 580, 185, "Cytoscape Provenance Graph (graph.tsx)", "breadthfirst directed graph (Asset -> Finding -> Source)\nPaginated 20 observations/page, triangle-arrow edges", SLATE)

    arrow(d, 650, 580, 770, 320, "views", NAVY)
    arrow(d, 1430, 540, 1550, 370, "lazy", TEAL)
    arrow(d, 1430, 580, 1550, 650, "geojson", TEAL)
    save(img, "arch_07_frontend_spa_3d_twin.png")


# 8. Automated Information Extraction Pipeline
def diag_08():
    img, d = new_canvas(
        "Multi-Format DPR Extraction, Layout & Residual Ink Pipeline",
        "100% Byte & Page Accounting via Magic-Byte Dispatch, pypdf Visitors, Domain Registers, Residual Grid & Selective OCR",
        "FUNCTIONALITY (i)",
    )
    box(d, 50, 180, 340, 190, "1. Intake & Hashing", "extract(name, data, role)\nSHA-256 blob -> put_blob()\nidentify() magic bytes\nNull-byte text guard", NAVY)
    arrow(d, 390, 275, 450, 275, "stream", NAVY)

    group(d, 450, 150, 620, 1020, "2. Format-Specific Deterministic Adapters", PANEL_BLUE, (147, 197, 253))
    box(d, 480, 215, 560, 130, ".zip (safe_zip, depth < 2)", "100-entry & 24 MiB cap, infer_role() per member", RED)
    box(d, 480, 365, 560, 145, ".xlsx / .xlsm (workbook.py)", "defusedxml sharedStrings + merged ranges + <f> formula quarantine", TEAL)
    box(d, 480, 530, 560, 130, ".csv / .tsv (unpack_rows)", "Exact R{row}C{col} locators, up to 40,000 items", SLATE)
    box(d, 480, 680, 560, 135, ".dxf (ezdxf) & .geojson / .kml / .gpx", "TEXT/MTEXT indexing + CAD review flags; coordinate bounds check", GREEN)
    box(d, 480, 835, 560, 140, ".docx / .pptx & Images", "defusedxml paragraphs/slides + media warnings; image review blocks", SLATE)
    box(d, 480, 995, 560, 145, ".pdf (extract_pdf / page_batches)", "Native runs + XObjects; >120p -> 24-page checkpointed batches", ORANGE)

    group(d, 1140, 150, 1020, 1020, "3. Deep PDF Page Inspection & Zero-Silent-Miss Reconciliation", PANEL_TEAL, (94, 234, 212))
    box(d, 1175, 215, 450, 210, "Layout Visitor (inspect_layout)", "visitor_text & visitor_operand_before\nCaptures text runs (<=40,000) & XObject/inline\nimages (<=1,000) as normalized [0..1] bboxes\nDetects /Rotate & native-vs-empty pages", NAVY)
    box(d, 1675, 215, 450, 210, "Table & Register Readers", "table_rows(): y-cluster, continued headers\ncost_register.py: BOQ + rate_analysis + components\ncurve_register.py: 12-col schedule + plan regex\ndimensions.py: vector witness lines (drawing)", TEAL)
    box(d, 1175, 465, 950, 220, "Poppler Visual Residual Boxing (residuals())", "Renders page via pdftoppm (-scale-to 768 -gray), masks out ALL native text & XObject bboxes\nThresholds remaining ink (p < 205), downsamples to 32x32 occupancy grid (>= 3 pixels/cell)\n4-connected BFS groups uncovered regions into 'unassigned visual region' review blocks", ORANGE)
    box(d, 1175, 725, 950, 220, "Selective OCR Isolation (MARG_ENABLE_OCR=1)", "Mixed page (native text + 1 image 1%-70% area): 2200px crop -> tesseract --psm 6 tsv\nScanned page: batched 8 pages -> scale=1800 -> OCR candidate blocks (review_required=True)\nMissing tesseract binary raises OcrUnavailable -> explicit alert (never silent pass)", RED)
    box(d, 1175, 985, 950, 155, "Officer Evidence Verification Loop (POST .../evidence/{bid}/review)", "Dispositions: 'mapped' (emits officer_verified fact + triggers revision) | 'decorative' | 'unreadable'\nBenchmark: 100% precision/recall on native fixtures; 0 unflagged misses on mixed & scanned PDFs", GREEN)

    arrow(d, 1040, 1065, 1175, 320, "PDF page", ORANGE)
    arrow(d, 1625, 320, 1675, 320, "runs", NAVY)
    arrow(d, 1650, 425, 1650, 465, "covered", TEAL)
    arrow(d, 1650, 685, 1650, 725, "uncovered", ORANGE)
    arrow(d, 1650, 945, 1650, 985, "candidates", RED)
    save(img, "arch_08_extraction_pipeline.png")


# 9. Technical Validation & Gated Rule Compiler
def diag_09():
    img, d = new_canvas(
        "Technical Validation, Curve Registers & Gated Rule Compiler",
        "12-Column Curve Schedule vs Plan Reconciliation (X04), Hybrid FTS/pgvector Clause Search & Technical Minimum Gate",
        "FUNCTIONALITY (ii)",
    )
    group(d, 40, 145, 1020, 510, "A. Horizontal Curve Reconciliation (curve_register.py & X04)", PANEL_BLUE, (147, 197, 253))
    box(d, 75, 215, 450, 190, "Curve Schedule Parser", "Detects 12-column Table 2.1 headers:\nCurve, PI Ch, Delta, R, Ls, e, TS, SC, CS, ST, Lc, Dir\nExtracts printed_revision (Doc. No. ... Rev)\nEmits section_role='curve_schedule'", NAVY)
    box(d, 575, 215, 450, 190, "Plan Sheet Regex Parser", "Matches plan annotations:\nHC-01 R=2000 m Ls=120 m e=3.5% PI 14+250\nCaptures sheet Rev stamp & page bbox\nEmits section_role='curve_plan'", TEAL)
    box(d, 75, 440, 950, 185, "curve_plan_checks() (X04 Execution)", "Joins schedule & plan on Curve ID + printed_revision + PI Station agreement\nCompares radius_m, transition_m, superelevation_pct at zero tolerance\nNH999 Stress Run: 41 schedule curves & 41 plan curves -> 123 checks (118 Pass, 5 Fail)", GREEN)
    arrow(d, 300, 405, 300, 440, "sched", NAVY)
    arrow(d, 800, 405, 800, 440, "plan", TEAL)

    group(d, 1120, 145, 1040, 510, "B. Hybrid Standards Clause Library (clauses & pgvector)", PANEL_TEAL, (94, 234, 212))
    box(d, 1155, 215, 450, 190, "Clause Registration (POST /clauses)", "Roles: owner | expert\nFields: title, edition, locator, text\nShared mode calls providers.embed()\nStores 768-dim float vector + GIN tsvector", TEAL)
    box(d, 1665, 215, 460, 190, "Hybrid Search (GET /clauses)", "semantic=true -> vector cosine (<=>) top 25\nUnions PostgreSQL plainto_tsquery('simple', q)\nRanked by ts_rank when embeddings partial\nZero unverified DPR claims in vector index", NAVY)
    box(d, 1155, 440, 970, 185, "Geometry Profile Telemetry (/geometry & SectionScene)", "Plots 10 SI metric fields (span_m, radius_m, transition_m, superelevation_pct, gradient_pct, etc.)\nPaginated /facts?key=... (limit=200) -> ECharts scatter (km vs value) + Three.js width schematic", SLATE)
    arrow(d, 1605, 310, 1665, 310, "index", TEAL)

    group(d, 40, 695, 2120, 490, "C. Declarative Rule DSL Compiler & Safety Gate (41 Rule Families in engineering-rule-catalogue.csv)", PANEL_AMBER, (253, 186, 116))
    box(d, 80, 770, 580, 190, "1. Rule Schema Validation (Rule DSL)", "operator IN {'compare', 'minimum', 'product'}\nfield IN NUMERIC (SI meters, %, deg, INR)\ntolerance >= 0 Decimal; minimum requires clause ID\nPersisted initially as status='draft'", NAVY)
    box(d, 760, 770, 640, 190, "2. Explicit Approval Gate (POST /rules/{id}/approve)", "Requires role IN {'owner', 'expert'} + reason (>=6 chars)\ncompare & product -> status='active' -> triggers revision()\nminimum -> HTTP 409 Safety Gate:\n'requires approved applicability & fixture suite'", RED)
    box(d, 1500, 770, 620, 190, "3. Rule Catalogue Coverage (41 Families)", "Cost: B01-B10  |  Geometry: G01-G07\nStructures: S01-S04  |  Consistency: X01-X10\nCompleteness: C01-C06  |  Docs: A01-A04\nPrevents false rejections lacking terrain/speed context", GREEN)
    box(d, 80, 990, 2040, 160, "Why Gate Technical Thresholds?", "A flat threshold (e.g. R >= 360 m) produces false failures in 60 km/h hilly stretches (min 130 m) or approved design-speed relaxations.\nMARG enforces applicability predicates + independent fixture suites before activating any lookup_minimum/maximum rule.", SLATE, PANEL_SLATE)
    arrow(d, 660, 865, 760, 865, "approve", NAVY)
    arrow(d, 1400, 865, 1500, 865, "catalogue", RED)
    save(img, "arch_09_technical_validation_rules.png")


# 10. Technical Schedule Validation
def diag_10():
    img, d = new_canvas(
        "Technical Schedule Validation & Crossing Reconciliation Engine",
        "Asset Canonicalization (facts_and_assets), Station Agreement Guards, Schedule-vs-Drawing Matrix & Crossing Dossiers",
        "FUNCTIONALITY (iii)",
    )
    box(d, 50, 175, 620, 250, "1. Canonical Asset Assembly (facts_and_assets)", "Groups records by (source, row) via itertools.groupby\nExtracts asset_id + chainage_system -> key f'{sys}:{id}'\nCollects chainage_m (schedule) & pi_station (curve_schedule)\nSets asset['chainage'] ONLY if all schedule values agree\nBinds lat/lon within [-90..90], [-180..180]; sorts by chainage", NAVY)
    box(d, 740, 175, 680, 250, "2. Cross-Source Comparison Matrix (evaluate)", "Iterates active 'compare' rules (SPAN, WIDTH, etc.)\nIndexed lookup: (asset_key, role, field)\nPairs left = indexed[asset, 'schedule', field]\nwith right = indexed[asset, 'drawing'|'report', field]\nRequires len(left)==1, len(right)==1, both usable==True", TEAL)
    box(d, 1490, 175, 660, 250, "3. Worked Validation Scenarios", "B-07 (design): 30 m vs 25 m -> Fail (|30-25|=5 m > 0.10)\nB-08 (design): 24 m vs 24 m -> Pass (|24-24|=0 m)\nC-12 (design): 8.0 m vs 7.6 m -> Fail (0.4 m > 0.10)\nB-14 (design): 36 m vs missing -> Insufficient Evidence\nB-81 (29m + 30m in schedule) -> Abstained (ambiguous)", GREEN)
    arrow(d, 670, 300, 740, 300, "assets", NAVY)
    arrow(d, 1420, 300, 1490, 300, "checks", TEAL)

    group(d, 50, 470, 2100, 710, "Crossing Schedule Validation & Evidence Dependency Graph (crossings.py)", PANEL_TEAL, (94, 234, 212))
    box(d, 90, 545, 460, 210, "Consultation Discovery", "05_crossing_consultation.csv\nIdentifies U-04 (Approved),\nU-09 (Approved), U-11 (Conditional)\nSuggestions scan >=10-word passages", SLATE)
    box(d, 610, 545, 460, 210, "Schedule & System Check", "06_crossing_schedule.csv\nMatches U-04 Ch. 18+910\nFlags chainage_system mismatch ->\nrequests explicit 'mapping' slot link", TEAL)
    box(d, 1130, 545, 460, 210, "Vector GAD & Take-Off", "sample_crossing.pdf (25 m span)\n07_crossing_takeoff.csv (20x6x1 m^3)\nLinked to item 12.3 in BOQ\n08_crossing_boq.csv (Rs 8,000/m^3)", NAVY)
    box(d, 1650, 545, 460, 210, "Omission / Exclusion Gate", "Crossings describe() checks if\nschedule, drawing, takeoff, or boq\nslots are unlinked or superseded\nExplicit exclusion stops questions", ORANGE)

    box(d, 90, 800, 2020, 165, "Interactive Candidate Search & Officer Linking", "EvidenceIndex.schedule_keys() matches asset_id, village, and road_name across active schedule tables\nDebounced 180ms Picker UI presents candidate evidence rows; officer explicitly commits slot links with revision concurrency check (HTTP 409)", GREEN, PANEL_GREEN)
    box(d, 90, 995, 2020, 155, "3D Corridor & Alignment Projection (corridor3d-data.ts)", "Maps every located asset onto GeoJSON LineString centerline or synthetic chainage spline; colors bridges/underpasses/culverts by AuditTone (fail/partial/pass/field)", SLATE, PANEL_SLATE)

    arrow(d, 550, 650, 610, 650, "match", SLATE)
    arrow(d, 1070, 650, 1130, 650, "verify", TEAL)
    arrow(d, 1590, 650, 1650, 650, "audit", NAVY)
    save(img, "arch_10_schedule_reconciliation.png")


# 11. Completeness & Consistency (BOQ B01-B04 + Coverage)
def diag_11():
    img, d = new_canvas(
        "Completeness, BOQ Arithmetic (B01-B04) & Revision Lineage",
        "Manifest Coverage, Indian 2,2,3 Currency Normalization, Rate-Analysis Joins & Display-Precision Tolerance Bounds",
        "FUNCTIONALITY (iv)",
    )
    group(d, 40, 145, 620, 510, "A. Submission Completeness (COVERAGE)", PANEL_BLUE, (147, 197, 253))
    box(d, 75, 215, 550, 190, "Project Manifest Ledger", "project['manifest'] defines required roles:\nschedule, drawing, boq, report, alignment\nChecks active_sources() for status=='parsed'\nMissing or 'partial' role -> insufficient_evidence", NAVY)
    box(d, 75, 435, 550, 190, "BOQ Coverage Counter (boq_coverage)", "Aggregates every active boq row:\nPriority: fail > insufficient_evidence > pass\nOutputs: {received, evaluated, passed,\nfailed, insufficient, active}", TEAL)

    group(d, 720, 145, 1440, 510, "B. Embedded BOQ & Rate-Analysis Engine (cost_register.py + embedded_cost_checks)", PANEL_TEAL, (94, 234, 212))
    box(d, 755, 215, 420, 195, "B01: Priced Line Product", "Audits qty * rate vs amount\nTol: 0.01 (rule) or 0.50 (embedded)\nCatches E-02: 130 * 4,500 = 5,85,000\nvs declared 5,70,000 (Rs 15,000 diff)", RED)
    box(d, 1225, 215, 440, 195, "B02: BOQ vs Rate Analysis", "Joins BOQ & rate_analysis on item_id,\ndescription, pay_unit (+ spec, rev)\nNH999 RW-502 (p.955 vs p.1147):\n8,659 vs 9,020 = -361 INR/m^3 Fail", ORANGE)
    box(d, 1715, 215, 410, 195, "B03 & B04: Component Sums", "B03: resource qty * rate vs amt\nB04: sum(components) vs direct_cost\nChecks expected component_count\nTolerates printed rounding only", GREEN)
    box(d, 755, 440, 1370, 185, "Exact Display-Precision Rounding Bound Formula (validation.py L331-348)", "dq = Decimal(1).scaleb(qty.as_tuple().exponent) / 2  |  dr = .../2  |  da = .../2\ntolerance = abs(rate) * dq + abs(qty) * dr + dq * dr + da\nPrevents false positives on legitimately rounded printed rate-analysis breakdowns while catching real arithmetic errors", NAVY)

    group(d, 40, 695, 2120, 490, "C. Source Replacement Lineage & Formula Quarantine (revision + workbook.py)", PANEL_AMBER, (253, 186, 116))
    box(d, 80, 770, 620, 190, "1. Root Source Lineage (source_lineages)", "Tracks supersedes chain: Rev 2 -> Rev 1\nMaps active sources to root lineage ID\nBOQ checks key on [lineage[src], asset]\nDecisions survive row reordering in new BOQ", TEAL)
    box(d, 760, 770, 620, 190, "2. Unevaluated Formula Guard (workbook.py)", "Reads <v> cached & <f> formula XML tags\nIf formula != None -> usable=False, status='unresolved'\nEmits insufficient_evidence instead of trusting\npotentially stale Excel cached numbers", ORANGE)
    box(d, 1440, 770, 680, 190, "3. Replacement Recheck Flow (B-07 Rev 1 -> Rev 2)", "Rev 1: Schedule 30m vs GAD 25m -> Fail (5m)\nUpload 03_revised_gad_register.csv (30m, supersedes GAD)\nrevision() re-parses ONLY revised GAD -> Pass (0.173 s)\nPrior obs -> Historical · Pass; can_resolve=True", GREEN)
    box(d, 80, 990, 2040, 160, "Indian & Western Currency Parsing (MONEY & normalize)", "Normalizes 1,25,000 (Indian 2,2,3) and 1,234.50 (Western 3-digit) to exact Decimal; rejects ambiguous single-comma strings like '12,5' to prevent silent 10x/1000x errors.", SLATE, PANEL_SLATE)
    arrow(d, 700, 865, 760, 865, "guard", TEAL)
    arrow(d, 1380, 865, 1440, 865, "recheck", ORANGE)
    save(img, "arch_11_cost_boq_completeness.png")


# 12. Automated Review Observations & Governance Lifecycle
def diag_12():
    img, d = new_canvas(
        "Automated Review Observations & Human-in-the-Loop Governance",
        "State Machine, Evidence Proof Drawer (Poppler Bbox), Optimistic Concurrency, Audit Trigger & Safe Exports",
        "FUNCTIONALITY (v)",
    )
    group(d, 40, 145, 1320, 560, "A. Observation State Machine & Revalidation Lifecycle", PANEL_BLUE, (147, 197, 253))
    box(d, 75, 225, 390, 165, "machine_proposed (v=1)", "Emitted automatically on check fail\nEmbeds check, rule_ver, clause,\ntrace, inputs[], severity\nAlways marked for officer review", RED)
    box(d, 540, 215, 420, 230, "Officer Triage States", "confirmed\nclarification_requested\nneeds_verification (+ Field Task)\nrejected (false positive / waived)\nIncludes optional severity_override", TEAL)
    box(d, 1020, 225, 305, 165, "resolved / reopened", "resolved ONLY allowed when\npassing_recheck() == True\nElse HTTP 409 Conflict!\nReopenable with audit reason", GREEN)
    box(d, 75, 475, 1250, 195, "Revision Replacement Transitions (validation.py revision())", "If check passes on new revision: current=False, revalidation='pass', revalidated_revision=N (stays open until officer resolves)\nIf check fails with changed fingerprint: old obs -> current=False, revalidation='superseded'; new machine_proposed created\nOptimistic concurrency: POST /decisions checks payload.version == obs['version'] (HTTP 409 on stale client)", NAVY)
    arrow(d, 465, 307, 540, 307, "decide", NAVY)
    arrow(d, 960, 307, 1020, 307, "if pass", GREEN)

    group(d, 1420, 145, 740, 560, "B. Proof Drawer & On-Demand Crop", PANEL_TEAL, (94, 234, 212))
    box(d, 1455, 220, 670, 200, "GET /observations/{oid}", "Returns full check proof, raw vs SI values,\ninput locators, officer history[], and\ncomputed boolean can_resolve", NAVY)
    box(d, 1455, 455, 670, 215, "GET .../evidence/{bid}/preview", "Renders PDF page via Poppler (scale=1400)\nDraws crisp #e55517 (orange) rectangle\nover exact normalized block['bbox']\nFalls back cleanly for legacy proofs", ORANGE)
    arrow(d, 1790, 420, 1790, 455, "Show page", NAVY)

    group(d, 40, 740, 2120, 445, "C. Atomic Audit Logging, Realtime Notification & Safe Appraisal Exports", PANEL_AMBER, (253, 186, 116))
    box(d, 80, 815, 620, 190, "1. Transactional Mutation (repo.change)", "Acquires BEGIN IMMEDIATE / SELECT FOR UPDATE\nUpdates observation state, history[], version++\nFails cleanly on concurrency or RBAC mismatch", NAVY)
    box(d, 760, 815, 640, 190, "2. Append-Only Audit & Realtime", "Inserts JSON event into marg.audit\nDB trigger blocks UPDATE / DELETE / TRUNCATE\nPings public.marg_events -> UI live refresh", RED)
    box(d, 1460, 815, 660, 190, "3. Filtered JSON & CSV Exports", "GET /exports/review (state, severity, asset)\nPreserves complete histories & check inputs\nGET /exports/facts -> UTF-8 BOM + csv_safe()", GREEN)
    box(d, 80, 1030, 2040, 125, "Governance Principle (NHAI Hackathon 8.0 Notice)", "Assist, never replace, NHAI Principal & Domain Experts: machine findings remain clearly tagged 'machine_proposed', require explicit officer closure even after source fixes, and preserve every historical decision.", SLATE, PANEL_SLATE)
    arrow(d, 700, 910, 760, 910, "commit", NAVY)
    arrow(d, 1400, 910, 1460, 910, "export", RED)
    save(img, "arch_12_observation_lifecycle.png")


# 13. Mobile Phone Field Evidence Capture, Offline PWA & Geofencing
def diag_13():
    img, d = new_canvas(
        "Mobile Field Photo Capture, Offline PWA & Geofenced Review",
        "QR Direct Routes (/field & Demo Deep-Link), Rear Camera Capture, IndexedDB Outbox & PostGIS Distance Proof",
        "MOBILE FIELD CAPTURE",
    )
    group(d, 40, 145, 620, 1040, "1. Phone QR Entry & PWA Shell", PANEL_BLUE, (147, 197, 253))
    box(d, 75, 215, 550, 250, "Workspace-Aware QR Entry (app.tsx & field.tsx)", "Static QR #1 -> /field (loads user workspaces & roles)\nStatic QR #2 -> /projects (select corridor -> Field)\nIn-App Dynamic QR -> /projects/{id}/field?task={tid}\nAuto-fallback if legacy demo ID absent in shared mode", TEAL)
    box(d, 75, 495, 550, 260, "PWA Manifest & Service Worker", "manifest.webmanifest: id='/field',\nstart_url='/field', display='standalone'\nsw.js (marg-next-shell-v1): precaches '/'\nand /_next/static/ bundles; offline fallback\nredirects navigations to cached shell", NAVY)
    box(d, 75, 785, 550, 365, "RBAC Route Lock & Mobile CSS", "app.tsx L209: member role == 'field'\nauto-redirects ALL routes -> /:id/field\nstyles.css @media (max-width: 650px):\nsingle-column grids, min-height 42px touch\ntargets, max-height 350px preview frame,\nsidebar collapses into slide-over drawer", SLATE)

    group(d, 720, 145, 720, 1040, "2. Phone Camera, GPS & Offline Outbox (field.tsx)", PANEL_TEAL, (94, 234, 212))
    box(d, 755, 215, 650, 235, "Hardware Camera & Privacy Form (L151-159)", "<input type='file' capture='environment'\naccept='image/jpeg,image/png,image/webp' />\nRejects > 24 MiB upfront; URL.createObjectURL\npreview; explicit consent checkbox required", ORANGE)
    box(d, 755, 480, 650, 220, "High-Accuracy GPS Acquisition (locate() L70-79)", "navigator.geolocation.getCurrentPosition(\n  enableHighAccuracy=true, timeout=12000,\n  maximumAge=0) -> lat, lon, accuracy (m), ts\nFalls back cleanly if user denies location", NAVY)
    box(d, 755, 730, 650, 420, "IndexedDB Outbox ('marg-field' v2, offline.ts)", "Generates UUID capture_id = crypto.randomUUID()\nEnforces client quota: <= 12 photos & <= 48 MiB\nIndexed stores: 'captures' [user, project] & 'tasks'\nOnline -> auto-syncs via XHR multipart upload\nOffline -> saved locally; 'online' event replays\nSign-out prompts confirm before clearing queue", TEAL)

    group(d, 1500, 145, 660, 1040, "3. Server Proof, Geofence & Review (api.py)", PANEL_AMBER, (253, 186, 116))
    box(d, 1535, 215, 590, 255, "Evidence Endpoint & Integrity (L839-878)", "POST /projects/{pid}/field-tasks/{tid}/evidence\nChecks task['assignee'] == user, consent, +/-300s clock\nidentify() magic-byte guard + PIL Image.verify()\nSHA-256 content-addressed put_blob('{pid}/field/{hash}')\nIdempotent replay: same capture_id + sig -> 200,\nmutated payload on same capture_id -> HTTP 409", RED)
    box(d, 1535, 500, 590, 315, "Geofence Verification (location_status L828-837)", "Guards: abs(captured - located) <= 60 s and\n0 <= accuracy <= max_accuracy (default 30 m)\nDistance: PostGIS ST_Distance (geography) or\nWGS-84 Haversine (R = 6,371,008.8 m)\nd + acc <= R -> within | d - acc > R -> outside\nBoundary overlap -> uncertain | Missing -> unverified", NAVY)
    box(d, 1535, 845, 590, 305, "Officer Appraisal & Audit Trail (L908-920)", "POST /field-evidence/{photo_id}/review\nStates: verified (locks task) | rejected (recapture)\nRequires EDITOR role & non-empty reason (3..1200 ch)\nWrites immutable marg.audit + Realtime ping\nScoped GET .../image (only EDITOR or capturer)", GREEN)

    arrow(d, 625, 340, 755, 330, "launch", TEAL)
    arrow(d, 625, 620, 755, 590, "offline shell", NAVY)
    arrow(d, 1405, 920, 1535, 340, "POST FormData", ORANGE)
    arrow(d, 1830, 470, 1830, 500, "coordinates", NAVY)
    arrow(d, 1830, 815, 1830, 845, "pending task", GREEN)
    save(img, "arch_13_mobile_field_pwa_qr.png")


if __name__ == "__main__":
    for fn in (diag_01, diag_02, diag_03, diag_04, diag_05, diag_06, diag_07, diag_08, diag_09, diag_10, diag_11, diag_12, diag_13):
        fn()

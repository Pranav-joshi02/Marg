"""Pure-Python ISO/IEC 18004 QR Code encoder + branded card renderer for MARG Mobile Field routes.

Generates deterministic, scannable QR code cards verified against OpenCV's QRCodeDetector.
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "diagrams"

# ISO/IEC 18004 EC Level M parameters: (version, size, total_cw, data_cw, ec_per_blk, g1_blk, g1_data, g2_blk, g2_data, align_pos)
VERSION_M = [
    (1, 21, 26, 16, 10, 1, 16, 0, 0, []),
    (2, 25, 44, 28, 16, 1, 28, 0, 0, [6, 18]),
    (3, 29, 70, 44, 26, 1, 44, 0, 0, [6, 22]),
    (4, 33, 100, 64, 18, 2, 32, 0, 0, [6, 26]),
    (5, 37, 134, 86, 24, 2, 43, 0, 0, [6, 30]),
    (6, 41, 172, 108, 16, 4, 27, 0, 0, [6, 34]),
    (7, 45, 196, 124, 18, 4, 31, 0, 0, [6, 22, 38]),
    (8, 49, 242, 154, 22, 2, 38, 2, 39, [6, 24, 42]),
]

# GF(256) with primitive polynomial 0x11d
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_gen_poly(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        # multiply poly by (x - alpha^i) in GF(256)
        nxt = [0] * (len(poly) + 1)
        alpha_i = _GF_EXP[i]
        for j, coef in enumerate(poly):
            nxt[j] ^= coef
            nxt[j + 1] ^= _gf_mul(coef, alpha_i)
        poly = nxt
    return poly


def _rs_remainder(data: list[int], degree: int) -> list[int]:
    gen = _rs_gen_poly(degree)
    res = list(data) + [0] * degree
    for i in range(len(data)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data):]


def _bch_format(data_5bit: int) -> int:
    # Generator polynomial G(x) = x^10 + x^8 + x^5 + x^4 + x^2 + x + 1 = 0x537
    d = data_5bit << 10
    rem = d
    for bit in range(14, 9, -1):
        if rem & (1 << bit):
            rem ^= 0x537 << (bit - 10)
    return ((data_5bit << 10) | rem) ^ 0x5412


def _bch_version(version: int) -> int:
    # Generator polynomial G(x) = x^12 + x^11 + x^10 + x^9 + x^8 + x^5 + x^2 + 1 = 0x1f25
    d = version << 12
    rem = d
    for bit in range(17, 11, -1):
        if rem & (1 << bit):
            rem ^= 0x1F25 << (bit - 12)
    return (version << 12) | rem


def _encode_bytes_m(text: str):
    raw = text.encode("utf-8")
    spec = None
    for row in VERSION_M:
        # Byte mode indicator (4 bits) + char count (8 bits for v1..9) + 8*len + 4 terminator
        data_cw = row[3]
        max_bytes = (data_cw * 8 - 4 - 8) // 8
        if len(raw) <= max_bytes:
            spec = row
            break
    if spec is None:
        raise ValueError(f"Payload too long ({len(raw)} bytes) for V1..V8-M encoder")

    version, size, total_cw, data_cw, ec_len, g1_b, g1_d, g2_b, g2_d, align_pos = spec

    bits: list[int] = []

    def push(val: int, width: int) -> None:
        for shift in range(width - 1, -1, -1):
            bits.append((val >> shift) & 1)

    push(0b0100, 4)  # Byte mode
    push(len(raw), 8)  # 8-bit count for Versions 1..9
    for b in raw:
        push(b, 8)
    # Terminator (up to 4 zero bits)
    term = min(4, data_cw * 8 - len(bits))
    push(0, term)
    while len(bits) % 8 != 0:
        bits.append(0)
    data_bytes = []
    for i in range(0, len(bits), 8):
        byte = 0
        for b in bits[i : i + 8]:
            byte = (byte << 1) | b
        data_bytes.append(byte)
    pad_cycle = [0xEC, 0x11]
    idx = 0
    while len(data_bytes) < data_cw:
        data_bytes.append(pad_cycle[idx % 2])
        idx += 1

    # Split into blocks and compute RS error-correction codewords
    blocks_data: list[list[int]] = []
    blocks_ec: list[list[int]] = []
    offset = 0
    for _ in range(g1_b):
        blk = data_bytes[offset : offset + g1_d]
        blocks_data.append(blk)
        blocks_ec.append(_rs_remainder(blk, ec_len))
        offset += g1_d
    for _ in range(g2_b):
        blk = data_bytes[offset : offset + g2_d]
        blocks_data.append(blk)
        blocks_ec.append(_rs_remainder(blk, ec_len))
        offset += g2_d

    final_cw: list[int] = []
    max_d = max(len(b) for b in blocks_data)
    for col in range(max_d):
        for blk in blocks_data:
            if col < len(blk):
                final_cw.append(blk[col])
    for col in range(ec_len):
        for ec in blocks_ec:
            final_cw.append(ec[col])

    assert len(final_cw) == total_cw
    return version, size, align_pos, final_cw


def _build_matrix(version: int, size: int, align_pos: list[int], codewords: list[int]) -> list[list[int]]:
    # -1 = unassigned, 0 = white, 1 = black
    grid = [[-1] * size for _ in range(size)]
    func = [[False] * size for _ in range(size)]

    def set_fn(r: int, c: int, val: int) -> None:
        if 0 <= r < size and 0 <= c < size:
            grid[r][c] = val
            func[r][c] = True

    def place_finder(r0: int, c0: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = r0 + dr, c0 + dc
                if not (0 <= rr < size and 0 <= cc < size):
                    continue
                if dr in (-1, 7) or dc in (-1, 7):
                    set_fn(rr, cc, 0)
                elif dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4):
                    set_fn(rr, cc, 1)
                else:
                    set_fn(rr, cc, 0)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    # Alignment patterns
    for r in align_pos:
        for c in align_pos:
            # Skip overlap with 3 finder corners
            if (r == 6 and c == 6) or (r == 6 and c == size - 7) or (r == size - 7 and c == 6):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    val = 1 if (abs(dr) == 2 or abs(dc) == 2 or (dr == 0 and dc == 0)) else 0
                    set_fn(r + dr, c + dc, val)

    # Timing patterns
    for i in range(8, size - 8):
        val = 1 if i % 2 == 0 else 0
        if not func[6][i]:
            set_fn(6, i, val)
        if not func[i][6]:
            set_fn(i, 6, val)

    # Dark module
    set_fn(4 * version + 9, 8, 1)

    # Reserve format info cells
    for i in range(9):
        if not func[8][i]:
            set_fn(8, i, 0)
        if not func[i][8]:
            set_fn(i, 8, 0)
    for i in range(8):
        set_fn(8, size - 1 - i, 0)
        if i < 7:
            set_fn(size - 1 - i, 8, 0)

    # Version info for V >= 7
    if version >= 7:
        vbits = _bch_version(version)
        for i in range(18):
            bit = (vbits >> i) & 1
            a, b = i // 3, size - 11 + (i % 3)
            set_fn(a, b, bit)
            set_fn(b, a, bit)

    # Bit stream of codewords (plus 0 remainder bits for V2..V6? Wait: V2..V6 have 7 remainder bits; V7..V8 have 0; padded safely)
    bit_stream: list[int] = []
    for cw in codewords:
        for shift in range(7, -1, -1):
            bit_stream.append((cw >> shift) & 1)
    bit_stream.extend([0] * 16)

    # Zigzag placement
    bidx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                cc = col + dc
                if not func[r][cc]:
                    grid[r][cc] = bit_stream[bidx]
                    bidx += 1
        col -= 2
        upward = not upward

    # Evaluate 8 mask patterns
    def mask_cond(m: int, r: int, c: int) -> bool:
        if m == 0:
            return (r + c) % 2 == 0
        if m == 1:
            return r % 2 == 0
        if m == 2:
            return c % 3 == 0
        if m == 3:
            return (r + c) % 3 == 0
        if m == 4:
            return (r // 2 + c // 3) % 2 == 0
        if m == 5:
            return (r * c) % 2 + (r * c) % 3 == 0
        if m == 6:
            return ((r * c) % 2 + (r * c) % 3) % 2 == 0
        return ((r + c) % 2 + (r * c) % 3) % 2 == 0

    def apply_format(mat: list[list[int]], mask_id: int) -> None:
        # EC Level M indicator is 00 (2 bits)
        fmt = _bch_format((0b00 << 3) | mask_id)
        for i in range(15):
            bit = (fmt >> (14 - i)) & 1
            # Copy 1: top-left around col 8 / row 8
            if i < 6:
                mat[8][i] = bit
            elif i == 6:
                mat[8][7] = bit
            elif i == 7:
                mat[8][8] = bit
            elif i == 8:
                mat[7][8] = bit
            else:
                mat[14 - i][8] = bit
            # Copy 2: bottom-left col 8 & top-right row 8
            if i < 7:
                mat[size - 1 - i][8] = bit
            else:
                mat[8][size - 15 + i] = bit

    def penalty(mat: list[list[int]]) -> int:
        score = 0
        # Rule 1: 5+ consecutive modules in row or col
        for is_row in (True, False):
            for i in range(size):
                run = 1
                prev = mat[i][0] if is_row else mat[0][i]
                for j in range(1, size):
                    cur = mat[i][j] if is_row else mat[j][i]
                    if cur == prev:
                        run += 1
                    else:
                        if run >= 5:
                            score += 3 + (run - 5)
                        run = 1
                        prev = cur
                if run >= 5:
                    score += 3 + (run - 5)
        # Rule 2: 2x2 blocks
        for r in range(size - 1):
            for c in range(size - 1):
                v = mat[r][c]
                if v == mat[r][c + 1] == mat[r + 1][c] == mat[r + 1][c + 1]:
                    score += 3
        # Rule 3: 1011101 preceded or followed by 0000
        pat1 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0]
        pat2 = [0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1]
        for i in range(size):
            row = mat[i]
            col_arr = [mat[r][i] for r in range(size)]
            for arr in (row, col_arr):
                for j in range(size - 10):
                    sl = arr[j : j + 11]
                    if sl == pat1 or sl == pat2:
                        score += 40
        # Rule 4: proportion of dark modules
        dark = sum(sum(r) for r in mat)
        pct = dark * 100.0 / (size * size)
        prev5 = int(abs(pct - 50) // 5) * 10
        score += prev5
        return score

    best_mat = None
    best_score = 10**9
    for m in range(8):
        cand = [row[:] for row in grid]
        for r in range(size):
            for c in range(size):
                if not func[r][c] and mask_cond(m, r, c):
                    cand[r][c] ^= 1
        apply_format(cand, m)
        sc = penalty(cand)
        if sc < best_score:
            best_score = sc
            best_mat = cand

    assert best_mat is not None
    return best_mat


def encode_qr(url: str) -> list[list[int]]:
    version, size, align_pos, cw = _encode_bytes_m(url)
    return _build_matrix(version, size, align_pos, cw)


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    names = ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"] if bold else ["segoeui.ttf", "arial.ttf", "calibri.ttf"]
    for name in names:
        p = Path("C:/Windows/Fonts") / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def render_qr_card(url: str, title: str, subtitle: str, badge: str, out_path: Path) -> None:
    mat = encode_qr(url)
    n = len(mat)
    W, H = 980, 1180
    img = Image.new("RGB", (W, H), "#f7fafc")
    d = ImageDraw.Draw(img)

    # Card shell
    d.rounded_rectangle([24, 24, W - 24, H - 24], radius=24, fill="#ffffff", outline="#cbd5e1", width=3)
    d.rounded_rectangle([24, 24, W - 24, 152], radius=24, fill="#10263f")
    d.rectangle([24, 110, W - 24, 152], fill="#10263f")
    d.rectangle([24, 146, W - 24, 152], fill="#087e83")

    d.text((54, 46), title, fill="#ffffff", font=_font(34, True))
    d.text((54, 96), subtitle, fill="#bfe7e9", font=_font(22, False))

    # Pill badge
    d.rounded_rectangle([54, 178, 465, 224], radius=14, fill="#e6f5f5", outline="#087e83", width=2)
    d.text((74, 187), badge, fill="#08595d", font=_font(22, True))

    # Crisp QR box with >= 4 modules white quiet zone
    qr_box_size = 700
    quiet_modules = 4
    total_mod = n + 2 * quiet_modules
    mod_px = qr_box_size // total_mod
    actual_qr_px = mod_px * total_mod
    qx = (W - actual_qr_px) // 2
    qy = 250

    d.rounded_rectangle(
        [qx - 18, qy - 18, qx + actual_qr_px + 18, qy + actual_qr_px + 18],
        radius=16,
        fill="#ffffff",
        outline="#94a3b8",
        width=2,
    )
    for r in range(n):
        for c in range(n):
            if mat[r][c]:
                x0 = qx + (quiet_modules + c) * mod_px
                y0 = qy + (quiet_modules + r) * mod_px
                d.rectangle([x0, y0, x0 + mod_px - 1, y0 + mod_px - 1], fill="#10263f")

    # Footer URL label (wrapped cleanly if long)
    fy = qy + actual_qr_px + 42
    d.rounded_rectangle([54, fy, W - 54, H - 52], radius=14, fill="#f1f5f9", outline="#cbd5e1", width=2)
    d.text((74, fy + 16), "Direct Mobile Route (ISO/IEC 18004 ECC-M Verified):", fill="#475569", font=_font(20, True))
    if len(url) <= 58:
        d.text((74, fy + 52), url, fill="#0f172a", font=_font(24, True))
    else:
        split_at = url.rfind("/", 0, 56) + 1
        d.text((74, fy + 48), url[:split_at], fill="#0f172a", font=_font(21, True))
        d.text((74, fy + 78), url[split_at:], fill="#0f172a", font=_font(21, True))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def verify_qr_with_cv2(path: Path, expected_url: str) -> str:
    import cv2

    detector = cv2.QRCodeDetector()
    frame = cv2.imread(str(path))
    data, bbox, _ = detector.detectAndDecode(frame)
    if data != expected_url:
        raise RuntimeError(f"QR verification failed for {path.name}: expected {expected_url!r}, got {data!r}")
    return data


def main() -> None:
    targets = [
        (
            "https://marg.24070579.workers.dev/field",
            "MARG Mobile Field Workspaces",
            "Scan -> Open Active Workspace -> Capture & Sync Geo-Tagged Photo",
            "Workspace-Aware Field Entry",
            ASSETS_DIR / "qr_field_workspaces.png",
        ),
        (
            "https://marg.24070579.workers.dev/projects",
            "MARG Corridor Workspace Portfolio",
            "Scan -> Sign In / Pick Corridor -> Open Per-Workspace Phone QR",
            "Multi-Workspace Entry: /projects",
            ASSETS_DIR / "qr_projects_portfolio.png",
        ),
    ]
    stale = ASSETS_DIR / "qr_field_demo_capture.png"
    if stale.exists():
        stale.unlink()
    for url, title, sub, badge, out_path in targets:
        render_qr_card(url, title, sub, badge, out_path)
        decoded = verify_qr_with_cv2(out_path, url)
        print(f"OK {out_path.name}: decoded exact URL -> {decoded}")


if __name__ == "__main__":
    main()

// Pure TypeScript ISO/IEC 18004 Byte-mode QR Code matrix generator (ECC Level M, Versions 1..9).

type VersionSpec = readonly [
  version: number,
  size: number,
  totalCw: number,
  dataCw: number,
  ecLen: number,
  g1Blocks: number,
  g1Data: number,
  g2Blocks: number,
  g2Data: number,
  align: readonly number[],
]

const VERSION_M: readonly VersionSpec[] = [
  [1, 21, 26, 16, 10, 1, 16, 0, 0, []],
  [2, 25, 44, 28, 16, 1, 28, 0, 0, [6, 18]],
  [3, 29, 70, 44, 26, 1, 44, 0, 0, [6, 22]],
  [4, 33, 100, 64, 18, 2, 32, 0, 0, [6, 26]],
  [5, 37, 134, 86, 24, 2, 43, 0, 0, [6, 30]],
  [6, 41, 172, 108, 16, 4, 27, 0, 0, [6, 34]],
  [7, 45, 196, 124, 18, 4, 31, 0, 0, [6, 22, 38]],
  [8, 49, 242, 154, 22, 2, 38, 2, 39, [6, 24, 42]],
  [9, 53, 292, 182, 22, 3, 36, 2, 37, [6, 26, 46]],
]

const GF_EXP = new Uint8Array(512)
const GF_LOG = new Uint8Array(256)
{
  let x = 1
  for (let i = 0; i < 255; i++) {
    GF_EXP[i] = x
    GF_LOG[x] = i
    x <<= 1
    if (x & 0x100) x ^= 0x11d
  }
  for (let i = 255; i < 512; i++) GF_EXP[i] = GF_EXP[i - 255]
}

function gfMul(a: number, b: number): number {
  return a === 0 || b === 0 ? 0 : GF_EXP[GF_LOG[a] + GF_LOG[b]]
}

function rsRemainder(data: number[], degree: number): number[] {
  let gen = [1]
  for (let i = 0; i < degree; i++) {
    const next = new Array<number>(gen.length + 1).fill(0)
    const alphaI = GF_EXP[i]
    for (let j = 0; j < gen.length; j++) {
      next[j] ^= gen[j]
      next[j + 1] ^= gfMul(gen[j], alphaI)
    }
    gen = next
  }
  const res = [...data, ...new Array<number>(degree).fill(0)]
  for (let i = 0; i < data.length; i++) {
    const coef = res[i]
    if (coef !== 0) {
      for (let j = 1; j < gen.length; j++) res[i + j] ^= gfMul(gen[j], coef)
    }
  }
  return res.slice(data.length)
}

function bchFormat(data5: number): number {
  let rem = data5 << 10
  for (let bit = 14; bit >= 10; bit--) {
    if (rem & (1 << bit)) rem ^= 0x537 << (bit - 10)
  }
  return ((data5 << 10) | rem) ^ 0x5412
}

function bchVersion(version: number): number {
  let rem = version << 12
  for (let bit = 17; bit >= 12; bit--) {
    if (rem & (1 << bit)) rem ^= 0x1f25 << (bit - 12)
  }
  return (version << 12) | rem
}

export function qrMatrix(text: string): boolean[][] {
  const bytes = new TextEncoder().encode(text)
  const spec = VERSION_M.find(([, , , dataCw]) => bytes.length <= Math.floor((dataCw * 8 - 12) / 8))
  if (!spec) throw new Error('QR payload exceeds supported length')

  const [version, size, , dataCw, ecLen, g1Blocks, g1Data, g2Blocks, g2Data, align] = spec
  const bits: number[] = []
  const push = (val: number, width: number) => {
    for (let s = width - 1; s >= 0; s--) bits.push((val >> s) & 1)
  }
  push(0b0100, 4)
  push(bytes.length, 8)
  for (const b of bytes) push(b, 8)
  push(0, Math.min(4, dataCw * 8 - bits.length))
  while (bits.length % 8 !== 0) bits.push(0)

  const dataBytes: number[] = []
  for (let i = 0; i < bits.length; i += 8) {
    let cw = 0
    for (let j = 0; j < 8; j++) cw = (cw << 1) | bits[i + j]
    dataBytes.push(cw)
  }
  for (let idx = 0; dataBytes.length < dataCw; idx++) dataBytes.push(idx % 2 === 0 ? 0xec : 0x11)

  const blocksData: number[][] = []
  const blocksEc: number[][] = []
  let offset = 0
  for (let i = 0; i < g1Blocks; i++) {
    const blk = dataBytes.slice(offset, offset + g1Data)
    blocksData.push(blk)
    blocksEc.push(rsRemainder(blk, ecLen))
    offset += g1Data
  }
  for (let i = 0; i < g2Blocks; i++) {
    const blk = dataBytes.slice(offset, offset + g2Data)
    blocksData.push(blk)
    blocksEc.push(rsRemainder(blk, ecLen))
    offset += g2Data
  }

  const codewords: number[] = []
  const maxD = Math.max(...blocksData.map(b => b.length))
  for (let col = 0; col < maxD; col++) {
    for (const blk of blocksData) if (col < blk.length) codewords.push(blk[col])
  }
  for (let col = 0; col < ecLen; col++) {
    for (const ec of blocksEc) codewords.push(ec[col])
  }

  const grid = Array.from({ length: size }, () => new Array<number>(size).fill(0))
  const func = Array.from({ length: size }, () => new Array<boolean>(size).fill(false))
  const setFn = (r: number, c: number, val: number) => {
    if (r >= 0 && r < size && c >= 0 && c < size) {
      grid[r][c] = val
      func[r][c] = true
    }
  }
  const placeFinder = (r0: number, c0: number) => {
    for (let dr = -1; dr <= 7; dr++) {
      for (let dc = -1; dc <= 7; dc++) {
        const val = dr === -1 || dr === 7 || dc === -1 || dc === 7
          ? 0
          : dr === 0 || dr === 6 || dc === 0 || dc === 6 || (dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4)
            ? 1 : 0
        setFn(r0 + dr, c0 + dc, val)
      }
    }
  }
  placeFinder(0, 0)
  placeFinder(0, size - 7)
  placeFinder(size - 7, 0)

  for (const r of align) {
    for (const c of align) {
      if ((r === 6 && c === 6) || (r === 6 && c === size - 7) || (r === size - 7 && c === 6)) continue
      for (let dr = -2; dr <= 2; dr++) {
        for (let dc = -2; dc <= 2; dc++) {
          setFn(r + dr, c + dc, Math.abs(dr) === 2 || Math.abs(dc) === 2 || (dr === 0 && dc === 0) ? 1 : 0)
        }
      }
    }
  }

  for (let i = 8; i < size - 8; i++) {
    const val = i % 2 === 0 ? 1 : 0
    if (!func[6][i]) setFn(6, i, val)
    if (!func[i][6]) setFn(i, 6, val)
  }
  setFn(4 * version + 9, 8, 1)

  for (let i = 0; i < 9; i++) {
    if (!func[8][i]) setFn(8, i, 0)
    if (!func[i][8]) setFn(i, 8, 0)
  }
  for (let i = 0; i < 8; i++) {
    setFn(8, size - 1 - i, 0)
    if (i < 7) setFn(size - 1 - i, 8, 0)
  }
  if (version >= 7) {
    const vbits = bchVersion(version)
    for (let i = 0; i < 18; i++) {
      const bit = (vbits >> i) & 1
      const a = Math.floor(i / 3)
      const b = size - 11 + (i % 3)
      setFn(a, b, bit)
      setFn(b, a, bit)
    }
  }

  const stream: number[] = []
  for (const cw of codewords) for (let s = 7; s >= 0; s--) stream.push((cw >> s) & 1)
  for (let i = 0; i < 16; i++) stream.push(0)

  let bidx = 0
  let upward = true
  for (let col = size - 1; col > 0; col -= 2) {
    if (col === 6) col -= 1
    for (let step = 0; step < size; step++) {
      const r = upward ? size - 1 - step : step
      for (const dc of [0, -1]) {
        const cc = col + dc
        if (!func[r][cc]) grid[r][cc] = stream[bidx++]
      }
    }
    upward = !upward
  }

  const maskCond = (m: number, r: number, c: number) => {
    if (m === 0) return (r + c) % 2 === 0
    if (m === 1) return r % 2 === 0
    if (m === 2) return c % 3 === 0
    if (m === 3) return (r + c) % 3 === 0
    if (m === 4) return (Math.floor(r / 2) + Math.floor(c / 3)) % 2 === 0
    if (m === 5) return ((r * c) % 2) + ((r * c) % 3) === 0
    if (m === 6) return (((r * c) % 2) + ((r * c) % 3)) % 2 === 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 === 0
  }

  let best: number[][] | null = null
  let bestScore = Infinity
  for (let m = 0; m < 8; m++) {
    const cand = grid.map((row, r) => row.map((v, c) => (!func[r][c] && maskCond(m, r, c) ? v ^ 1 : v)))
    const fmt = bchFormat(m)
    for (let i = 0; i < 15; i++) {
      const bit = (fmt >> (14 - i)) & 1
      if (i < 6) cand[8][i] = bit
      else if (i === 6) cand[8][7] = bit
      else if (i === 7) cand[8][8] = bit
      else if (i === 8) cand[7][8] = bit
      else cand[14 - i][8] = bit
      if (i < 7) cand[size - 1 - i][8] = bit
      else cand[8][size - 15 + i] = bit
    }
    let score = 0
    let dark = 0
    for (let i = 0; i < size; i++) {
      let rowRun = 1
      let colRun = 1
      for (let j = 1; j < size; j++) {
        rowRun = cand[i][j] === cand[i][j - 1] ? rowRun + 1 : (rowRun >= 5 && (score += rowRun - 2), 1)
        colRun = cand[j][i] === cand[j - 1][i] ? colRun + 1 : (colRun >= 5 && (score += colRun - 2), 1)
      }
      if (rowRun >= 5) score += rowRun - 2
      if (colRun >= 5) score += colRun - 2
      for (let j = 0; j < size; j++) dark += cand[i][j]
    }
    for (let r = 0; r < size - 1; r++) {
      for (let c = 0; c < size - 1; c++) {
        if (cand[r][c] === cand[r][c + 1] && cand[r][c] === cand[r + 1][c] && cand[r][c] === cand[r + 1][c + 1]) score += 3
      }
    }
    score += Math.floor(Math.abs((dark * 100) / (size * size) - 50) / 5) * 10
    if (score < bestScore) {
      bestScore = score
      best = cand
    }
  }
  return best!.map(row => row.map(v => v === 1))
}

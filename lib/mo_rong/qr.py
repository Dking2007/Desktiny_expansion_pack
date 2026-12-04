# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""QR codes (ISO/IEC 18004) as SVG, for labels a plugin prints: byte mode, error correction M, versions 1 to 10
(up to 213 bytes, enough for a web address). Standard library only."""

from __future__ import annotations

# Version -> (error correction codewords per block, data codewords of each block), level M.
BLOCKS = {1: (10, [16]), 2: (16, [28]), 3: (26, [44]), 4: (18, [32] * 2), 5: (24, [43] * 2), 6: (16, [27] * 4), 7: (18, [31] * 4),
          8: (22, [38] * 2 + [39] * 2), 9: (22, [36] * 3 + [37] * 2), 10: (26, [43] * 4 + [44])}  # fmt: skip
ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}
MASKS = [
    lambda r, c: (r + c) % 2 == 0, lambda r, c: r % 2 == 0, lambda r, c: c % 3 == 0, lambda r, c: (r + c) % 3 == 0,
    lambda r, c: (r // 2 + c // 3) % 2 == 0, lambda r, c: r * c % 2 + r * c % 3 == 0,
    lambda r, c: (r * c % 2 + r * c % 3) % 2 == 0, lambda r, c: ((r + c) % 2 + r * c % 3) % 2 == 0,
]  # fmt: skip

EXP, LOG = [1] * 512, [0] * 256
for _i in range(1, 512):
    EXP[_i] = (EXP[_i - 1] << 1) ^ (0x11D if EXP[_i - 1] & 0x80 else 0)
for _i in range(255):
    LOG[EXP[_i]] = _i


def _times(a: int, b: int) -> int:
    return EXP[LOG[a] + LOG[b]] if a and b else 0


def _correction(data: list[int], count: int) -> list[int]:
    """Reed-Solomon: the remainder of data · x^count by the generator polynomial."""
    generator = [1]
    for i in range(count):
        generator = [a ^ _times(b, EXP[i]) for a, b in zip([*generator, 0], [0, *generator], strict=True)]
    rest = data + [0] * count
    for i in range(len(data)):
        lead = rest[i]
        for j, g in enumerate(generator):
            rest[i + j] ^= _times(g, lead)
    return rest[-count:]


def _bch(value: int, generator: int, bits: int) -> int:
    rest = value << bits
    while rest.bit_length() > bits:
        rest ^= generator << (rest.bit_length() - bits - 1)
    return value << bits | rest


def _codewords(data: bytes, version: int) -> list[int]:
    count, blocks = BLOCKS[version]
    total = sum(blocks) * 8
    length = 8 if version < 10 else 16
    bits = "0100" + format(len(data), f"0{length}b") + "".join(format(b, "08b") for b in data)
    bits += "0" * min(4, total - len(bits))
    bits += "0" * (-len(bits) % 8)
    words = [int(bits[i : i + 8], 2) for i in range(0, len(bits), 8)]
    words += [0xEC if i % 2 == 0 else 0x11 for i in range(sum(blocks) - len(words))]
    parts, at = [], 0
    for size in blocks:
        parts.append(words[at : at + size])
        at += size
    checks = [_correction(part, count) for part in parts]
    return [p[i] for i in range(max(blocks)) for p in parts if i < len(p)] + [c[i] for i in range(count) for c in checks]


def _penalty(m: list[list[int]]) -> int:
    size, score = len(m), 0
    for lines in (m, [list(column) for column in zip(*m, strict=True)]):
        for line in lines:
            text = "".join(map(str, line))
            score += sum(len(run) - 2 for run in text.replace("01", "0 1").replace("10", "1 0").split() if len(run) >= 5)
            score += 40 * sum(text[i : i + 11] in ("10111010000", "00001011101") for i in range(size - 10))
    score += 3 * sum(m[r][c] == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1] for r in range(size - 1) for c in range(size - 1))
    dark = sum(map(sum, m)) * 100 / size**2
    return score + 10 * int(abs(dark - 50) // 5)


def matrix(text: str) -> list[list[int]]:
    """The modules of the smallest code holding `text` (1 dark, 0 light), without the quiet zone."""
    data = text.encode()
    version = next((v for v, (_, blocks) in BLOCKS.items() if len(data) <= sum(blocks) - (2 if v < 10 else 3)), None)
    if not version:
        raise ValueError("Nội dung quá dài cho mã QR (tối đa 213 byte).")
    size = 17 + 4 * version
    grid: list[list[int | None]] = [[None] * size for _ in range(size)]

    def square(row: int, col: int, reach: int, dark):
        for r in range(max(0, row - reach), min(size, row + reach + 1)):
            for c in range(max(0, col - reach), min(size, col + reach + 1)):
                grid[r][c] = int(dark(max(abs(r - row), abs(c - col))))

    for row, col in ((3, 3), (3, size - 4), (size - 4, 3)):
        square(row, col, 4, lambda d: d not in (2, 4))
    for row in ALIGN[version]:
        for col in ALIGN[version]:
            if grid[row][col] is None:
                square(row, col, 2, lambda d: d != 1)
    for i in range(8, size - 8):
        grid[6][i] = grid[i][6] = int(i % 2 == 0)
    grid[size - 8][8] = 1
    if version >= 7:
        info = _bch(version, 0x1F25, 12)
        for i in range(18):
            grid[i // 3][size - 11 + i % 3] = grid[size - 11 + i % 3][i // 3] = info >> i & 1
    # Where the 15 format bits go, twice; filled per mask below.
    first = [(8, i) for i in (0, 1, 2, 3, 4, 5, 7, 8)] + [(i, 8) for i in (7, 5, 4, 3, 2, 1, 0)]
    second = [(size - 1 - i, 8) for i in range(7)] + [(8, size - 8 + i) for i in range(8)]
    for r, c in first + second:
        grid[r][c] = 0
    free = [[cell is None for cell in row] for row in grid]
    bits = iter("".join(format(word, "08b") for word in _codewords(data, version)))
    up = True
    for right in [c for c in range(size - 1, 6, -2)] + [5, 3, 1]:
        for r in range(size - 1, -1, -1) if up else range(size):
            for c in (right, right - 1):
                if free[r][c]:
                    grid[r][c] = int(next(bits, "0"))
        up = not up
    best = None
    for number, mask in enumerate(MASKS):
        m = [[cell ^ int(free[r][c] and mask(r, c)) for c, cell in enumerate(row)] for r, row in enumerate(grid)]
        form = _bch(number, 0x537, 10) ^ 0x5412  # level M is 00
        for i, ((r1, c1), (r2, c2)) in enumerate(zip(first, second, strict=True)):
            m[r1][c1] = m[r2][c2] = form >> (14 - i) & 1
        score = _penalty(m)
        if best is None or score < best[0]:
            best = (score, m)
    return best[1]


def svg(text: str) -> str:
    """The code as an SVG picture: black on white, with the four-module quiet zone scanners need."""
    m = matrix(text)
    size = len(m) + 8
    path = "".join(f"M{c + 4} {r + 4}h1v1h-1z" for r, row in enumerate(m) for c, dark in enumerate(row) if dark)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" shape-rendering="crispEdges">'
            f'<rect width="{size}" height="{size}" fill="#fff"/><path d="{path}" fill="#000"/></svg>')  # fmt: skip

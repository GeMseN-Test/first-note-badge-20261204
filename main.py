#!/usr/bin/env python3
"""FIRST NOTE badge presentation — frame a profile screenshot into /output/entry.png.

Reads screenshot.png (PNG, as saved by Chrome) + optional crop.json from the
directory this file lives in, and writes a 1024x1024 PNG, at most 1 MiB.

Layout (follows the framing plan: stamp dominant, details legible):
  * crop.json {"stamp": {...}} only -> Concept C: one tight crop of the
    Detail Passport panel, resized to fill the 1024x1024 card.
  * crop.json {"stamp": {...}, "details": {...}} -> Concept A (preferred):
    stamp crop fills the top ~60% of the card, a 1px divider, then the
    details strip (name + Prelude Pass number + 8-note melody) fills the
    bottom zone at full card width.
  * No crop.json -> whole screenshot fitted inside the card (nothing cut).
  Rects are fractions of the source image: {"x":0.0,"y":0.0,"w":1.0,"h":1.0}.
  A 40px charcoal matte + 2px hairline frames the card.

Pure standard library: PNG decode/encode written by hand (zlib + struct),
so the program runs in the grader sandbox with no network and no packages.
Input must be PNG; a JPEG input exits with a clear error telling the fixer
to save the screenshot as PNG.
"""

import json
import os
import struct
import sys
import zlib
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT_PATH = Path("/output/entry.png")
SIZE = 1024
MATTE = 40            # matte frame around the card, px
CARD = SIZE - 2 * MATTE
HAIRLINE = (45, 48, 54)      # #2D3036 inner hairline
MATTE_RGB = (20, 21, 24)     # #141518 charcoal matte
MAX_BYTES = 1_048_576


# ---------------------------------------------------------------- PNG decode
def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png(data):
    """Return (width, height, rows) with rows as list of bytes, RGB 8-bit."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    pos = 8
    w = h = None
    bit_depth = color_type = None
    interlace = 0
    palette = None
    idat = bytearray()
    trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if ctype == b"IHDR":
            w, h, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(
                ">IIBBBBB", chunk)
        elif ctype == b"PLTE":
            palette = [tuple(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
        elif ctype == b"tRNS":
            trns = chunk
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break
        pos += 12 + length
    if w is None:
        raise ValueError("PNG has no IHDR")
    if bit_depth != 8:
        raise ValueError(f"unsupported PNG bit depth {bit_depth} (need 8)")
    if interlace != 0:
        raise ValueError("interlaced PNG not supported; save a non-interlaced PNG")
    if color_type not in (0, 2, 3, 4, 6):
        raise ValueError(f"unsupported PNG color type {color_type}")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    raw = zlib.decompress(bytes(idat))
    stride = w * channels
    rows = []
    prev = bytearray(stride)
    p = 0
    for _ in range(h):
        f = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if f == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif f == 3:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif f == 4:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                line[i] = (line[i] + _paeth(a, b, c)) & 0xFF
        elif f != 0:
            raise ValueError(f"unknown PNG filter {f}")
        prev = line
        rows.append(bytes(line))
    # Convert every row to RGB bytes.
    rgb_rows = []
    for line in rows:
        out = bytearray(w * 3)
        if color_type == 2:
            out[:] = line
        elif color_type == 6:
            for i in range(w):
                r, g, b, a = line[4 * i:4 * i + 4]
                if a == 0:
                    out[3 * i:3 * i + 3] = b"\xff\xff\xff"
                elif a == 255:
                    out[3 * i:3 * i + 3] = bytes((r, g, b))
                else:
                    out[3 * i] = (r * a + 255 * (255 - a)) // 255
                    out[3 * i + 1] = (g * a + 255 * (255 - a)) // 255
                    out[3 * i + 2] = (b * a + 255 * (255 - a)) // 255
        elif color_type == 0:
            for i in range(w):
                v = line[i]
                out[3 * i:3 * i + 3] = bytes((v, v, v))
        elif color_type == 4:
            for i in range(w):
                v, a = line[2 * i], line[2 * i + 1]
                if a == 0:
                    out[3 * i:3 * i + 3] = b"\xff\xff\xff"
                elif a == 255:
                    out[3 * i:3 * i + 3] = bytes((v, v, v))
                else:
                    vv = (v * a + 255 * (255 - a)) // 255
                    out[3 * i:3 * i + 3] = bytes((vv, vv, vv))
        elif color_type == 3:
            for i in range(w):
                idx = line[i]
                out[3 * i:3 * i + 3] = bytes(palette[idx])
        rgb_rows.append(bytes(out))
    return w, h, rgb_rows


# ---------------------------------------------------------------- PNG encode
def _chunk(ctype, payload):
    out = struct.pack(">I", len(payload)) + ctype + payload
    out += struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF)
    return out


def encode_png_rgb(w, h, rows):
    """rows: list of RGB bytes per row. Returns PNG bytes (filter 0)."""
    raw = bytearray()
    for row in rows:
        raw.append(0)
        raw += row
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


def encode_png_palette(w, h, indices, palette):
    """indices: list of bytes rows; palette: list of (r,g,b)."""
    raw = bytearray()
    for row in indices:
        raw.append(0)
        raw += row
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0)
    plte = b"".join(bytes(p) for p in palette)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"PLTE", plte)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


# ---------------------------------------------------------------- resize
def crop_pixels(w, h, rows, rect):
    """Crop by fractional rect -> (cw, ch, cropped rows)."""
    x0 = max(0, int(rect["x"] * w))
    y0 = max(0, int(rect["y"] * h))
    x1 = min(w, int((rect["x"] + rect["w"]) * w))
    y1 = min(h, int((rect["y"] + rect["h"]) * h))
    if x1 <= x0 or y1 <= y0:
        raise ValueError(f"empty crop rect {rect}")
    return x1 - x0, y1 - y0, [row[3 * x0:3 * x1] for row in rows[y0:y1]]


def resize_contain(sw, sh, rows, tw, th):
    """Scale to fit inside tw x th (keeps aspect), returns (w,h,rows) centred
    on a matte-coloured canvas of tw x th. Area-average downscale, bilinear
    upscale."""
    scale = min(tw / sw, th / sh)
    dw = max(1, int(round(sw * scale)))
    dh = max(1, int(round(sh * scale)))
    scaled = _resize(sw, sh, rows, dw, dh)
    canvas = [bytearray(MATTE_RGB * tw) for _ in range(th)]
    oy = (th - dh) // 2
    ox = (tw - dw) // 2
    for y in range(dh):
        canvas[oy + y][3 * ox:3 * ox + 3 * dw] = scaled[y]
    return tw, th, [bytes(r) for r in canvas]


def _resize(sw, sh, rows, dw, dh):
    if dw == sw and dh == sh:
        return rows
    out = []
    if dw <= sw and dh <= sh:
        # Area average.
        for y in range(dh):
            y0 = y * sh // dh
            y1 = max(y0 + 1, (y + 1) * sh // dh)
            line = bytearray(dw * 3)
            for x in range(dw):
                x0 = x * sw // dw
                x1 = max(x0 + 1, (x + 1) * sw // dw)
                rs = gs = bs = n = 0
                for yy in range(y0, y1):
                    row = rows[yy]
                    for xx in range(x0, x1):
                        rs += row[3 * xx]
                        gs += row[3 * xx + 1]
                        bs += row[3 * xx + 2]
                        n += 1
                line[3 * x] = rs // n
                line[3 * x + 1] = gs // n
                line[3 * x + 2] = bs // n
            out.append(bytes(line))
    else:
        # Bilinear.
        for y in range(dh):
            fy = (y + 0.5) * sh / dh - 0.5
            y0 = max(0, min(sh - 1, int(fy)))
            y1 = min(sh - 1, y0 + 1)
            wy = max(0.0, min(1.0, fy - y0))
            line = bytearray(dw * 3)
            for x in range(dw):
                fx = (x + 0.5) * sw / dw - 0.5
                x0 = max(0, min(sw - 1, int(fx)))
                x1 = min(sw - 1, x0 + 1)
                wx = max(0.0, min(1.0, fx - x0))
                for c in range(3):
                    a = rows[y0][3 * x0 + c]
                    b = rows[y0][3 * x1 + c]
                    cc = rows[y1][3 * x0 + c]
                    d = rows[y1][3 * x1 + c]
                    v = (a * (1 - wx) * (1 - wy) + b * wx * (1 - wy)
                         + cc * (1 - wx) * wy + d * wx * wy)
                    line[3 * x + c] = int(v + 0.5)
            out.append(bytes(line))
    return out


# ---------------------------------------------------------------- palette fallback
def _median_cut(rows, w, h, max_colors):
    """Median-cut quantisation -> (palette, index rows)."""
    pixels = []
    for row in rows:
        for i in range(0, len(row), 3):
            pixels.append((row[i], row[i + 1], row[i + 2]))
    boxes = [pixels]
    while len(boxes) < max_colors:
        # Split the box with the largest channel range.
        best, best_range = None, -1
        for b in boxes:
            if len(b) < 2:
                continue
            for c in range(3):
                vals = [p[c] for p in b]
                r = max(vals) - min(vals)
                if r > best_range:
                    best, best_range, best_ch = b, r, c
        if best is None:
            break
        best.sort(key=lambda p: p[best_ch])
        mid = len(best) // 2
        boxes.remove(best)
        boxes.append(best[:mid])
        boxes.append(best[mid:])
    palette = []
    for b in boxes:
        n = len(b)
        palette.append((sum(p[0] for p in b) // n,
                        sum(p[1] for p in b) // n,
                        sum(p[2] for p in b) // n))
    # Nearest-colour index per pixel (palette is small; brute force is fine).
    index_rows = []
    for row in rows:
        idx = bytearray(w)
        for i in range(w):
            r, g, b = row[3 * i], row[3 * i + 1], row[3 * i + 2]
            best_j, best_d = 0, 1 << 62
            for j, (pr, pg, pb) in enumerate(palette):
                d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
                if d < best_d:
                    best_j, best_d = j, d
            idx[i] = best_j
        index_rows.append(bytes(idx))
    return palette, index_rows


def encode_under_limit(w, h, rows):
    """Encode RGB PNG; if over 1 MiB, fall back to palette PNGs."""
    blob = encode_png_rgb(w, h, rows)
    if len(blob) <= MAX_BYTES:
        return blob, "rgb"
    for colors in (256, 128):
        palette, indices = _median_cut(rows, w, h, colors)
        blob = encode_png_palette(w, h, indices, palette)
        if len(blob) <= MAX_BYTES:
            return blob, f"palette-{colors}"
    raise ValueError(f"entry still over 1 MiB after palette fallback ({len(blob)} bytes)")


# ---------------------------------------------------------------- compose
def _hairline(rows):
    """Draw a 2px hairline rectangle around the card area (in-place)."""
    x0, y0 = MATTE, MATTE
    x1, y1 = MATTE + CARD - 1, MATTE + CARD - 1
    for y in (y0, y0 + 1, y1 - 1, y1):
        for x in range(x0, x1 + 1):
            rows[y][3 * x:3 * x + 3] = bytes(HAIRLINE)
    for y in range(y0, y1 + 1):
        for x in (x0, x0 + 1, x1 - 1, x1):
            rows[y][3 * x:3 * x + 3] = bytes(HAIRLINE)


def compose(w, h, rows, crop):
    """Build the 1024x1024 card. Returns RGB rows."""
    canvas = [bytearray(MATTE_RGB * SIZE) for _ in range(SIZE)]
    if crop and "stamp" in crop and "details" in crop:
        # Concept A: stamp top (~60%), divider, details strip bottom.
        stamp_w, stamp_h, stamp_rows = crop_pixels(w, h, rows, crop["stamp"])
        det_w, det_h, det_rows = crop_pixels(w, h, rows, crop["details"])
        divider_y = MATTE + int(CARD * 0.60)
        stamp_zone_h = divider_y - MATTE
        det_zone_h = MATTE + CARD - divider_y - 1
        _, _, stamp_fit = resize_contain(stamp_w, stamp_h, stamp_rows, CARD, stamp_zone_h)
        _, _, det_fit = resize_contain(det_w, det_h, det_rows, CARD, det_zone_h)
        for y in range(stamp_zone_h):
            canvas[MATTE + y][3 * MATTE:3 * MATTE + 3 * CARD] = stamp_fit[y]
        for x in range(MATTE, MATTE + CARD):
            canvas[divider_y][3 * x:3 * x + 3] = bytes(HAIRLINE)
        for y in range(det_zone_h):
            canvas[divider_y + 1 + y][3 * MATTE:3 * MATTE + 3 * CARD] = det_fit[y]
    elif crop and "stamp" in crop:
        # Concept C: single tight crop fills the card.
        cw, ch, crows = crop_pixels(w, h, rows, crop["stamp"])
        _, _, fit = resize_contain(cw, ch, crows, CARD, CARD)
        for y in range(CARD):
            canvas[MATTE + y][3 * MATTE:3 * MATTE + 3 * CARD] = fit[y]
    else:
        # No crop.json: whole screenshot fitted, nothing cut.
        _, _, fit = resize_contain(w, h, rows, CARD, CARD)
        for y in range(CARD):
            canvas[MATTE + y][3 * MATTE:3 * MATTE + 3 * CARD] = fit[y]
    _hairline(canvas)
    return [bytes(r) for r in canvas]


def main():
    shot = BASE / "screenshot.png"
    if not shot.exists():
        print("ERROR: screenshot.png not found next to main.py — the fixer must "
              "save the profile screenshot as PNG in the repo root.", file=sys.stderr)
        return 2
    try:
        with open(shot, "rb") as f:
            data = f.read()
        if data[:8] == b"\xff\xd8\xff\xe0" or data[:3] == b"\xff\xd8\xff":
            print("ERROR: screenshot is JPEG, not PNG — save the screenshot as "
                  "PNG (Chrome screenshots are PNG by default).", file=sys.stderr)
            return 2
        w, h, rows = decode_png(data)
    except Exception as e:
        print(f"ERROR: cannot read screenshot.png: {e}", file=sys.stderr)
        return 2
    crop = None
    crop_file = BASE / "crop.json"
    if crop_file.exists():
        try:
            crop = json.loads(crop_file.read_text())
        except Exception as e:
            print(f"ERROR: crop.json is not valid JSON: {e}", file=sys.stderr)
            return 2
    if crop is not None:
        # Rects are fractions of the source image (measured from the real
        # screenshot by pixel scan: stamp = the FIRST NOTE circle, details =
        # melody staff + identity rows). Reject nonsense early so a bad
        # crop.json fails loudly instead of silently framing the wrong part.
        for _rect_name, _rect in crop.items():
            for _k in ("x", "y", "w", "h"):
                if _k not in _rect or not 0.0 <= float(_rect[_k]) <= 1.0:
                    print(f"ERROR: crop.json rect '{_rect_name}' has bad {_k}={_rect.get(_k)}",
                          file=sys.stderr)
                    return 2
            if float(_rect["w"]) <= 0 or float(_rect["h"]) <= 0:
                print(f"ERROR: crop.json rect '{_rect_name}' has empty size",
                      file=sys.stderr)
                return 2
    try:
        out_rows = compose(w, h, rows, crop)
        blob, mode = encode_under_limit(SIZE, SIZE, out_rows)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "wb") as f:
        f.write(blob)
    os.chmod(OUT_PATH, 0o644)
    mode_txt = "stamp+details (Concept A)" if crop and "details" in crop else (
        "single crop (Concept C)" if crop else "whole screenshot (no crop.json)")
    print(f"input {w}x{h} ({len(data)} bytes) -> {OUT_PATH} "
          f"{SIZE}x{SIZE} {len(blob)} bytes [{mode}, {mode_txt}]")
    assert len(blob) <= MAX_BYTES and len(out_rows) == SIZE
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

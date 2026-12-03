#!/usr/bin/env python3
"""Pure-Python 32-bit RGBA iOS 27 Liquid Glass texture renderer and Tk loader.

Zero external dependencies beyond Python 3 stdlib (math, struct, zlib, pathlib).
Loads precomputed high-DPI 32-bit RGBA PNG assets from linux/assets/ in <50 ms
with lazy interactive-state preloading and transparent procedural fallback.
"""

import base64
import math
import struct
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

try:
    import tkinter as tk
except ImportError:  # pragma: no cover - allows headless non-Tk checks
    tk = None

ASSETS_DIR = Path(__file__).resolve().parent / 'assets'

# Palette
BG_HEX = '#060913'
BG_RGB = (6, 9, 19)
ENTRY_BG_HEX = '#0B1222'
ENTRY_BG_RGB = (11, 18, 34)
ORB_COLORS = {
    'blue': (0, 122, 255),     # #007AFF
    'indigo': (94, 92, 230),   # #5E5CE6
    'cyan': (0, 212, 255),     # #00D4FF
    'purple': (191, 90, 242),  # #BF5AF2
    'pink': (255, 107, 139),   # #FF6B8B
}

# Logical @1x geometry (700x520 window, 628x448 glass card with R=32px)
WINDOW_W = 700
WINDOW_H = 520
CARD_X = 36
CARD_Y = 36
CARD_W = 628
CARD_H = 448
CARD_RADIUS = 32
CARD_PAD = 24  # Shadow margin around card in card.png

PATHBAR_X = 70
PATHBAR_Y = 186
PATHBAR_W = 434
PATHBAR_H = 46
PATHBAR_RADIUS = 16
PATHBAR_PAD = 8

BROWSE_X = 516
BROWSE_Y = 186
BROWSE_W = 114
BROWSE_H = 46
BROWSE_RADIUS = 23
BROWSE_PAD = 10

STATUS_X = 70
STATUS_Y = 250
STATUS_W = 560
STATUS_H = 74
STATUS_RADIUS = 18
STATUS_PAD = 8

INSTALL_X = 70
INSTALL_Y = 352
INSTALL_W = 272
INSTALL_H = 56
BTN_RADIUS = 28
BTN_PAD = 12

RESTORE_X = 358
RESTORE_Y = 352
RESTORE_W = 272
RESTORE_H = 56

INITIAL_ASSET_NAMES = (
    'backdrop',
    'card',
    'pathbar_normal',
    'status_panel',
    'btn_install_normal',
    'btn_restore_normal',
    'btn_browse_normal',
)

INTERACTIVE_ASSET_NAMES = (
    'pathbar_focus',
    'btn_install_hover',
    'btn_install_pressed',
    'btn_install_disabled',
    'btn_restore_hover',
    'btn_restore_pressed',
    'btn_restore_disabled',
    'btn_browse_hover',
    'btn_browse_pressed',
    'btn_browse_disabled',
)

ASSET_NAMES = INITIAL_ASSET_NAMES + INTERACTIVE_ASSET_NAMES


def _clamp255(value: float) -> int:
    if value <= 0.0:
        return 0
    if value >= 255.0:
        return 255
    return int(value + 0.5)


def _clamp01(value: float) -> float:
    if value <= 0.0:
        return 0.0
    if value >= 1.0:
        return 1.0
    return value


def encode_png_rgba(width: int, height: int, rgba: Union[bytes, bytearray], compress_level: int = 9) -> bytes:
    """Encode raw 32-bit RGBA bytes into a valid 32-bit PNG using pure stdlib zlib+struct."""
    stride = width * 4
    expected = stride * height
    if len(rgba) != expected:
        raise ValueError(f'RGBA buffer length {len(rgba)} != {expected}')

    # PNG Filter Type 2 (Up) improves deflate ratio on vertical/radial gradients.
    raw = bytearray((stride + 1) * height)
    mv = memoryview(rgba)
    for y in range(height):
        src = y * stride
        dst = y * (stride + 1)
        if y == 0:
            raw[dst] = 0
            raw[dst + 1:dst + 1 + stride] = mv[src:src + stride]
        else:
            raw[dst] = 2
            prev = src - stride
            row_cur = mv[src:src + stride]
            row_prev = mv[prev:prev + stride]
            out_off = dst + 1
            for i in range(stride):
                raw[out_off + i] = (row_cur[i] - row_prev[i]) & 0xFF

    compressed = zlib.compress(raw, level=compress_level)

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag)
        crc = zlib.crc32(payload, crc) & 0xFFFFFFFF
        return struct.pack('>I', len(payload)) + tag + payload + struct.pack('>I', crc)

    ihdr = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    return (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', ihdr)
        + chunk(b'IDAT', compressed)
        + chunk(b'IEND', b'')
    )


def read_png_info(data: bytes) -> Dict[str, int]:
    """Validate a PNG byte stream and return IHDR metadata."""
    if len(data) < 33 or data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('Invalid PNG signature')
    length, tag = struct.unpack_from('>I4s', data, 8)
    if tag != b'IHDR' or length != 13:
        raise ValueError('Invalid PNG IHDR chunk')
    width, height, bit_depth, color_type, comp, flt, interlace = struct.unpack_from('>IIBBBBB', data, 16)
    expected_crc = struct.unpack_from('>I', data, 29)[0]
    actual_crc = zlib.crc32(data[12:29]) & 0xFFFFFFFF
    if actual_crc != expected_crc:
        raise ValueError('PNG IHDR CRC mismatch')
    return {
        'width': width,
        'height': height,
        'bit_depth': bit_depth,
        'color_type': color_type,
        'compression': comp,
        'filter': flt,
        'interlace': interlace,
    }


def _rounded_rect_sdf(x: float, y: float, cx: float, cy: float, hx: float, hy: float, r: float):
    """Return (signed_distance, nx, ny, corner_weight) for a rounded rectangle."""
    dx = x - cx
    dy = y - cy
    sx = 1.0 if dx >= 0.0 else -1.0
    sy = 1.0 if dy >= 0.0 else -1.0
    qx = abs(dx) - (hx - r)
    qy = abs(dy) - (hy - r)

    if qx > 0.0 and qy > 0.0:
        dist_corner = math.hypot(qx, qy)
        d = dist_corner - r
        if dist_corner > 1e-6:
            inv = 1.0 / dist_corner
            nx = sx * qx * inv
            ny = sy * qy * inv
        else:
            nx, ny = sx * 0.70710678, sy * 0.70710678
        corner = 1.0
    elif qx > qy:
        d = qx - r
        nx = sx
        ny = 0.0
        corner = _clamp01(1.0 + qy / max(r, 1.0)) * 0.35
    else:
        d = qy - r
        nx = 0.0
        ny = sy
        corner = _clamp01(1.0 + qx / max(r, 1.0)) * 0.35

    return d, nx, ny, corner


def _render_aurora_field(w: int, h: int) -> Tuple[List[float], List[float], List[float]]:
    """Compute smooth high-dynamic-range aurora mesh RGB channels over #060913."""
    n = w * h
    rf = [float(BG_RGB[0])] * n
    gf = [float(BG_RGB[1])] * n
    bf = [float(BG_RGB[2])] * n

    # Vibrant aurora mesh orbs positioned to shine both outside and refracted along the card rim
    orbs = [
        (0.10, 0.14, 0.36, 0.33, ORB_COLORS['blue'], 0.98, -0.35),
        (0.88, 0.13, 0.34, 0.30, ORB_COLORS['cyan'], 0.94, 0.42),
        (0.20, 0.62, 0.38, 0.36, ORB_COLORS['indigo'], 0.80, 0.25),
        (0.87, 0.82, 0.37, 0.34, ORB_COLORS['purple'], 0.92, -0.30),
        (0.45, 0.92, 0.34, 0.27, ORB_COLORS['pink'], 0.70, 0.15),
        # Internal diagonal aurora ribbon refracted inside the card
        (0.54, 0.38, 0.40, 0.24, ORB_COLORS['blue'], 0.30, -0.45),
        (0.68, 0.56, 0.28, 0.22, ORB_COLORS['cyan'], 0.24, 0.30),
    ]

    inv_w = 1.0 / max(w - 1, 1)
    inv_h = 1.0 / max(h - 1, 1)
    xs = [x * inv_w for x in range(w)]
    ys = [y * inv_h for y in range(h)]

    orb_pre = []
    for cx, cy, rx, ry, col, strength, ang in orbs:
        ca = math.cos(ang)
        sa = math.sin(ang)
        irx2 = 1.0 / (rx * rx)
        iry2 = 1.0 / (ry * ry)
        orb_pre.append((cx, cy, ca, sa, irx2, iry2, col[0] * strength, col[1] * strength, col[2] * strength))

    exp = math.exp
    for y in range(h):
        ny = ys[y]
        row = y * w
        for x in range(w):
            dx_x = xs[x]
            # Subtle vignette keeping #060913 rich in deep corners
            vx = (dx_x - 0.5) * 1.15
            vy = (ny - 0.5) * 1.15
            vignette = max(0.52, 1.0 - 0.45 * (vx * vx + vy * vy))

            ar = 0.0
            ag = 0.0
            ab = 0.0
            for cx, cy, ca, sa, irx2, iry2, cr, cg, cb in orb_pre:
                px = dx_x - cx
                py = ny - cy
                ux = px * ca + py * sa
                vy_r = -px * sa + py * ca
                q = ux * ux * irx2 + vy_r * vy_r * iry2
                if q < 5.5:
                    w_orb = exp(-1.75 * q)
                    ar += cr * w_orb
                    ag += cg * w_orb
                    ab += cb * w_orb

            tr = BG_RGB[0] + ar * vignette * (1.0 - BG_RGB[0] / 255.0)
            tg = BG_RGB[1] + ag * vignette * (1.0 - BG_RGB[1] / 255.0)
            tb = BG_RGB[2] + ab * vignette * (1.0 - BG_RGB[2] / 255.0)

            if tr > 215.0:
                tr = 215.0 + 40.0 * (1.0 - exp(-(tr - 215.0) / 80.0))
            if tg > 215.0:
                tg = 215.0 + 40.0 * (1.0 - exp(-(tg - 215.0) / 80.0))
            if tb > 225.0:
                tb = 225.0 + 30.0 * (1.0 - exp(-(tb - 225.0) / 70.0))

            idx = row + x
            rf[idx] = tr
            gf[idx] = tg
            bf[idx] = tb

    return rf, gf, bf


def _box_blur_1d_h(src: List[float], w: int, h: int, radius: int) -> List[float]:
    dst = [0.0] * (w * h)
    win = 2 * radius + 1
    inv = 1.0 / win
    for y in range(h):
        row = y * w
        acc = src[row] * (radius + 1)
        for dx in range(1, radius + 1):
            acc += src[row + min(dx, w - 1)]
        for x in range(w):
            dst[row + x] = acc * inv
            x_add = x + radius + 1
            x_sub = x - radius
            acc += src[row + (x_add if x_add < w else w - 1)]
            acc -= src[row + (x_sub if x_sub >= 0 else 0)]
    return dst


def _box_blur_1d_v(src: List[float], w: int, h: int, radius: int) -> List[float]:
    dst = [0.0] * (w * h)
    win = 2 * radius + 1
    inv = 1.0 / win
    for x in range(w):
        acc = src[x] * (radius + 1)
        for dy in range(1, radius + 1):
            acc += src[min(dy, h - 1) * w + x]
        for y in range(h):
            dst[y * w + x] = acc * inv
            y_add = y + radius + 1
            y_sub = y - radius
            acc += src[(y_add if y_add < h else h - 1) * w + x]
            acc -= src[(y_sub if y_sub >= 0 else 0) * w + x]
    return dst


def _frost_blur(ch: List[float], w: int, h: int, radius: int, passes: int = 3) -> List[float]:
    cur = ch
    for _ in range(passes):
        cur = _box_blur_1d_h(cur, w, h, radius)
        cur = _box_blur_1d_v(cur, w, h, radius)
    return cur


def _sample_bilinear(ch: List[float], w: int, h: int, x: float, y: float) -> float:
    if x <= 0.0:
        x0 = x1 = 0
        fx = 0.0
    elif x >= w - 1:
        x0 = x1 = w - 1
        fx = 0.0
    else:
        x0 = int(x)
        x1 = x0 + 1
        fx = x - x0

    if y <= 0.0:
        y0 = y1 = 0
        fy = 0.0
    elif y >= h - 1:
        y0 = y1 = h - 1
        fy = 0.0
    else:
        y0 = int(y)
        y1 = y0 + 1
        fy = y - y0

    r0 = y0 * w
    r1 = y1 * w
    top = ch[r0 + x0] * (1.0 - fx) + ch[r0 + x1] * fx
    bot = ch[r1 + x0] * (1.0 - fx) + ch[r1 + x1] * fx
    return top * (1.0 - fy) + bot * fy


def _fields_to_rgba(rf: List[float], gf: List[float], bf: List[float], w: int, h: int) -> bytearray:
    """Convert float RGB fields to 32-bit RGBA with 4x4 ordered dithering."""
    bayer4 = (
        (-0.4375, 0.0625, -0.3125, 0.1875),
        (0.3125, -0.1875, 0.4375, -0.0625),
        (-0.2500, 0.2500, -0.3750, 0.1250),
        (0.5000, 0.0000, 0.3750, -0.1250),
    )
    out = bytearray(w * h * 4)
    idx = 0
    for y in range(h):
        brow = bayer4[y & 3]
        row = y * w
        for x in range(w):
            dith = brow[x & 3]
            p = row + x
            out[idx] = _clamp255(rf[p] + dith)
            out[idx + 1] = _clamp255(gf[p] + dith)
            out[idx + 2] = _clamp255(bf[p] + dith)
            out[idx + 3] = 255
            idx += 4
    return out


def _render_glass_card(
    scale: int,
    sharp_rgb: Tuple[List[float], List[float], List[float]],
    frost_rgb: Tuple[List[float], List[float], List[float]],
) -> bytes:
    """Render the R=32px Liquid Glass card with optical edge refraction, RGB CA,
    multi-pass frosted translucent fill, 135-deg specular rim, and subtle dark inner border."""
    s = float(scale)
    pad = CARD_PAD * scale
    cw = CARD_W * scale
    ch = CARD_H * scale
    w = cw + 2 * pad
    h = ch + 2 * pad
    r = CARD_RADIUS * s

    win_w = WINDOW_W * scale
    win_h = WINDOW_H * scale
    ox = (CARD_X - CARD_PAD) * scale
    oy = (CARD_Y - CARD_PAD) * scale

    cx = w * 0.5
    cy = h * 0.5
    hx = cw * 0.5
    hy = ch * 0.5

    sr, sg, sb = sharp_rgb
    fr, fg, fb = frost_rgb

    bevel_w = 16.0 * s
    rim_outer = 0.7 * s
    rim_inner = -2.2 * s
    inner_groove_lo = -3.8 * s
    inner_groove_hi = -1.4 * s
    shadow_offset_y = 9.0 * s
    shadow_spread = 22.0 * s

    aa_offs = (-0.25, 0.25)

    out = bytearray(w * h * 4)
    idx = 0
    for y in range(h):
        wy = oy + y
        y_rel = _clamp01((y - pad) / max(ch, 1))
        top_sheen = math.exp(-5.0 * y_rel) * 16.0
        for x in range(w):
            wx = ox + x
            d, nx, ny, corner = _rounded_rect_sdf(x + 0.5, y + 0.5, cx, cy, hx, hy, r)

            if d > 1.5 * s:
                ds, _, _, _ = _rounded_rect_sdf(x + 0.5, y + 0.5 - shadow_offset_y, cx, cy, hx, hy, r)
                if ds < shadow_spread:
                    t_sh = 1.0 - _clamp01(ds / shadow_spread)
                    sh_alpha = int(138.0 * (t_sh ** 2.3))
                    if sh_alpha > 0:
                        out[idx] = 2
                        out[idx + 1] = 4
                        out[idx + 2] = 12
                        out[idx + 3] = sh_alpha
                idx += 4
                continue

            if -1.5 * s < d <= 1.5 * s:
                cov = 0.0
                for sy_off in aa_offs:
                    for sx_off in aa_offs:
                        da, _, _, _ = _rounded_rect_sdf(x + 0.5 + sx_off, y + 0.5 + sy_off, cx, cy, hx, hy, r)
                        if da <= 0.0:
                            cov += 0.25
                        elif da < 0.75:
                            cov += 0.25 * (1.0 - da / 0.75)
            else:
                cov = 1.0

            sx_pos = min(max(wx, 0.0), win_w - 1.0)
            sy_pos = min(max(wy, 0.0), win_h - 1.0)
            base_r = fr[int(sy_pos) * win_w + int(sx_pos)]
            base_g = fg[int(sy_pos) * win_w + int(sx_pos)]
            base_b = fb[int(sy_pos) * win_w + int(sx_pos)]

            # Optical edge refraction bevel & RGB chromatic aberration along curved edges
            if d > -bevel_w:
                u = _clamp01(1.0 + d / bevel_w)
                lens = u * u
                refract_dist = 22.0 * s * lens
                disp = (2.8 + 4.8 * corner) * s * (u ** 1.55)

                rx = sx_pos - nx * refract_dist
                ry = sy_pos - ny * refract_dist

                rr_sharp = _sample_bilinear(sr, win_w, win_h, rx + disp * nx, ry + disp * ny)
                rg_sharp = _sample_bilinear(sg, win_w, win_h, rx, ry)
                rb_sharp = _sample_bilinear(sb, win_w, win_h, rx - disp * nx, ry - disp * ny)

                rr_frost = _sample_bilinear(fr, win_w, win_h, rx + disp * nx * 0.65, ry + disp * ny * 0.65)
                rg_frost = _sample_bilinear(fg, win_w, win_h, rx, ry)
                rb_frost = _sample_bilinear(fb, win_w, win_h, rx - disp * nx * 0.65, ry - disp * ny * 0.65)

                sharp_mix = 0.28 + 0.56 * lens
                ref_r = rr_frost * (1.0 - sharp_mix) + rr_sharp * sharp_mix
                ref_g = rg_frost * (1.0 - sharp_mix) + rg_sharp * sharp_mix
                ref_b = rb_frost * (1.0 - sharp_mix) + rb_sharp * sharp_mix

                # Prismatic dispersion along curved R=32px edges
                ca_curve = (0.28 + 0.72 * corner) * (u ** 2.0)
                phase = nx * 0.707 + ny * 0.707
                ref_r += ca_curve * (34.0 * max(0.0, -phase) + 10.0)
                ref_g += ca_curve * 12.0 * (1.0 - abs(phase))
                ref_b += ca_curve * (38.0 * max(0.0, phase) + 12.0)

                bevel_blend = 0.76 * lens
                base_r = base_r * (1.0 - bevel_blend) + ref_r * bevel_blend
                base_g = base_g * (1.0 - bevel_blend) + ref_g * bevel_blend
                base_b = base_b * (1.0 - bevel_blend) + ref_b * bevel_blend

            # Dark smoked frosted glass interior for optimal crisp white text contrast
            glass_r = base_r * 0.38 + 10.0 + top_sheen * 0.80
            glass_g = base_g * 0.40 + 15.0 + top_sheen * 0.92
            glass_b = base_b * 0.46 + 29.0 + top_sheen * 1.15

            # Subtle dark inner border groove inside the glass rim
            if inner_groove_lo <= d <= inner_groove_hi:
                groove_mid = 0.5 * (inner_groove_lo + inner_groove_hi)
                groove_w = 0.5 * (inner_groove_hi - inner_groove_lo)
                g_t = 1.0 - abs(d - groove_mid) / max(groove_w, 1e-6)
                darken = 1.0 - 0.36 * (g_t ** 1.35)
                glass_r *= darken
                glass_g *= darken
                glass_b *= darken

            # Crisp 135-deg specular rim highlight (top-left catchlight + subtle bottom-right bounce)
            if rim_inner <= d <= rim_outer:
                rim_mid = -0.55 * s
                rim_half = 1.25 * s
                rim_prof = _clamp01(1.0 - abs(d - rim_mid) / rim_half) ** 1.45
                dot_tl = max(0.0, nx * (-0.70710678) + ny * (-0.70710678))
                dot_br = max(0.0, nx * 0.70710678 + ny * 0.70710678)
                spec = 0.14 + 0.90 * (dot_tl ** 1.6) + 0.30 * (dot_br ** 2.2)

                add_s = rim_prof * spec
                glass_r += add_s * 208.0
                glass_g += add_s * 228.0
                glass_b += add_s * 255.0

            if cov < 1.0:
                ds, _, _, _ = _rounded_rect_sdf(x + 0.5, y + 0.5 - shadow_offset_y, cx, cy, hx, hy, r)
                t_sh = 1.0 - _clamp01(max(ds, 0.0) / shadow_spread)
                sh_a = 138.0 * (t_sh ** 2.3) * (1.0 - cov)
                glass_a = 244.0 * cov
                tot_a = glass_a + sh_a
                if tot_a > 0.0:
                    out_r = (glass_r * glass_a + 2.0 * sh_a) / tot_a
                    out_g = (glass_g * glass_a + 4.0 * sh_a) / tot_a
                    out_b = (glass_b * glass_a + 12.0 * sh_a) / tot_a
                else:
                    out_r = out_g = out_b = 0.0
                alpha = tot_a
            else:
                out_r, out_g, out_b = glass_r, glass_g, glass_b
                alpha = 244.0

            out[idx] = _clamp255(out_r)
            out[idx + 1] = _clamp255(out_g)
            out[idx + 2] = _clamp255(out_b)
            out[idx + 3] = _clamp255(alpha)
            idx += 4

    return encode_png_rgba(w, h, out)


def _render_pill_button(
    scale: int,
    w_log: int,
    h_log: int,
    radius_log: int,
    pad_log: int,
    variant: str,
    state: str,
) -> bytes:
    """Render 32-bit RGBA Liquid Glass pill button texture."""
    s = float(scale)
    pad = pad_log * scale
    bw = w_log * scale
    bh = h_log * scale
    w = bw + 2 * pad
    h = bh + 2 * pad
    r = radius_log * s

    cx = w * 0.5
    cy = h * 0.5
    hx = bw * 0.5
    hy = bh * 0.5

    if variant == 'install':
        c_left = (0, 118, 255)
        c_right = (0, 204, 255)
        glow_rgb = (0, 162, 255)
        rim_boost = 1.05
        base_alpha = 238.0
    elif variant == 'restore':
        c_left = (32, 42, 72)
        c_right = (60, 52, 102)
        glow_rgb = (118, 102, 240)
        rim_boost = 0.88
        base_alpha = 228.0
    else:  # browse
        c_left = (24, 36, 62)
        c_right = (34, 58, 96)
        glow_rgb = (0, 185, 255)
        rim_boost = 0.85
        base_alpha = 224.0

    state_gain = 1.0
    glow_alpha = 60.0
    y_shift = 0.0
    if state == 'hover':
        state_gain = 1.18
        glow_alpha = 98.0
        rim_boost *= 1.15
    elif state == 'pressed':
        state_gain = 0.84
        glow_alpha = 30.0
        y_shift = 1.0 * s
        rim_boost *= 0.72
    elif state == 'disabled':
        state_gain = 0.52
        glow_alpha = 14.0
        rim_boost *= 0.42
        base_alpha = 175.0
        c_left = (28, 34, 50)
        c_right = (34, 40, 58)

    aa_offs = (-0.25, 0.25)
    out = bytearray(w * h * 4)
    idx = 0
    shadow_spread = pad * 0.92
    rim_outer = 0.65 * s
    rim_inner = -1.9 * s

    for y in range(h):
        yv = _clamp01((y - pad - y_shift) / max(bh, 1))
        dome_gloss = math.exp(-4.6 * yv) * (36.0 if variant == 'install' else 22.0)
        if state == 'pressed':
            dome_gloss *= 0.45
        elif state == 'disabled':
            dome_gloss *= 0.22
        for x in range(w):
            xv = _clamp01((x - pad) / max(bw, 1))
            d, nx, ny, corner = _rounded_rect_sdf(x + 0.5, y + 0.5 - y_shift, cx, cy, hx, hy, r)

            if d > 1.5 * s:
                ds, _, _, _ = _rounded_rect_sdf(x + 0.5, y + 0.5 - 2.5 * s - y_shift, cx, cy, hx, hy, r)
                if ds < shadow_spread:
                    t_sh = 1.0 - _clamp01(ds / max(shadow_spread, 1.0))
                    a_sh = int(glow_alpha * (t_sh ** 2.4))
                    if a_sh > 0:
                        out[idx] = glow_rgb[0] // 3
                        out[idx + 1] = glow_rgb[1] // 3
                        out[idx + 2] = glow_rgb[2] // 2
                        out[idx + 3] = a_sh
                idx += 4
                continue

            if -1.5 * s < d <= 1.5 * s:
                cov = 0.0
                for sy_off in aa_offs:
                    for sx_off in aa_offs:
                        da, _, _, _ = _rounded_rect_sdf(x + 0.5 + sx_off, y + 0.5 + sy_off - y_shift, cx, cy, hx, hy, r)
                        if da <= 0.0:
                            cov += 0.25
                        elif da < 0.75:
                            cov += 0.25 * (1.0 - da / 0.75)
            else:
                cov = 1.0

            diag = _clamp01(0.68 * xv + 0.32 * yv)
            cr = (c_left[0] * (1.0 - diag) + c_right[0] * diag) * state_gain + dome_gloss
            cg = (c_left[1] * (1.0 - diag) + c_right[1] * diag) * state_gain + dome_gloss
            cb = (c_left[2] * (1.0 - diag) + c_right[2] * diag) * state_gain + dome_gloss * 1.1

            if d > -7.0 * s:
                u = _clamp01(1.0 + d / (7.0 * s))
                bevel_lum = (u ** 2.0) * (22.0 if variant == 'install' else 18.0) * state_gain
                cr += bevel_lum + corner * (u ** 2.0) * 16.0 * max(0.0, -nx)
                cg += bevel_lum * 1.08
                cb += bevel_lum * 1.2 + corner * (u ** 2.0) * 20.0 * max(0.0, nx)

            # Subtle dark inner border groove (lighter on vibrant blue pill)
            if -2.5 * s <= d <= -1.1 * s:
                g_t = 1.0 - abs(d + 1.8 * s) / (0.7 * s)
                strength = 0.16 if variant == 'install' else 0.26
                dark = 1.0 - strength * max(0.0, g_t)
                cr *= dark
                cg *= dark
                cb *= dark

            if rim_inner <= d <= rim_outer:
                rim_prof = _clamp01(1.0 - abs(d + 0.45 * s) / (1.05 * s)) ** 1.35
                dot_tl = max(0.0, nx * (-0.70710678) + ny * (-0.70710678))
                dot_br = max(0.0, nx * 0.70710678 + ny * 0.70710678)
                spec = (0.16 + 0.84 * (dot_tl ** 1.5) + 0.26 * (dot_br ** 2.1)) * rim_boost
                add_s = rim_prof * spec
                cr += add_s * 212.0
                cg += add_s * 232.0
                cb += add_s * 255.0

            if cov < 1.0:
                ds, _, _, _ = _rounded_rect_sdf(x + 0.5, y + 0.5 - 2.5 * s - y_shift, cx, cy, hx, hy, r)
                t_sh = 1.0 - _clamp01(max(ds, 0.0) / max(shadow_spread, 1.0))
                sh_a = glow_alpha * (t_sh ** 2.4) * (1.0 - cov)
                ga = base_alpha * cov
                tot = ga + sh_a
                if tot > 0.0:
                    cr = (cr * ga + (glow_rgb[0] // 3) * sh_a) / tot
                    cg = (cg * ga + (glow_rgb[1] // 3) * sh_a) / tot
                    cb = (cb * ga + (glow_rgb[2] // 2) * sh_a) / tot
                alpha = tot
            else:
                alpha = base_alpha

            out[idx] = _clamp255(cr)
            out[idx + 1] = _clamp255(cg)
            out[idx + 2] = _clamp255(cb)
            out[idx + 3] = _clamp255(alpha)
            idx += 4

    return encode_png_rgba(w, h, out)


def _render_recessed_panel(
    scale: int,
    w_log: int,
    h_log: int,
    radius_log: int,
    pad_log: int,
    focused: bool = False,
    style: str = 'pathbar',
) -> bytes:
    """Render recessed glass path bar or status panel in 32-bit RGBA."""
    s = float(scale)
    pad = pad_log * scale
    bw = w_log * scale
    bh = h_log * scale
    w = bw + 2 * pad
    h = bh + 2 * pad
    r = radius_log * s

    cx = w * 0.5
    cy = h * 0.5
    hx = bw * 0.5
    hy = bh * 0.5

    if style == 'pathbar':
        base_r, base_g, base_b = float(ENTRY_BG_RGB[0]), float(ENTRY_BG_RGB[1]), float(ENTRY_BG_RGB[2])
        alpha_val = 245.0
    else:
        base_r, base_g, base_b = 14.0, 22.0, 42.0
        alpha_val = 212.0

    aa_offs = (-0.25, 0.25)
    out = bytearray(w * h * 4)
    idx = 0
    glow_spread = pad * 0.9

    for y in range(h):
        for x in range(w):
            d, nx, ny, _ = _rounded_rect_sdf(x + 0.5, y + 0.5, cx, cy, hx, hy, r)

            if d > 1.2 * s:
                if focused and d < glow_spread:
                    tg = 1.0 - _clamp01(d / max(glow_spread, 1.0))
                    a_g = int(95.0 * (tg ** 2.2))
                    if a_g > 0:
                        out[idx] = 0
                        out[idx + 1] = 185
                        out[idx + 2] = 255
                        out[idx + 3] = a_g
                idx += 4
                continue

            if -1.2 * s < d <= 1.2 * s:
                cov = 0.0
                for sy_off in aa_offs:
                    for sx_off in aa_offs:
                        da, _, _, _ = _rounded_rect_sdf(x + 0.5 + sx_off, y + 0.5 + sy_off, cx, cy, hx, hy, r)
                        if da <= 0.0:
                            cov += 0.25
                        elif da < 0.75:
                            cov += 0.25 * (1.0 - da / 0.75)
            else:
                cov = 1.0

            cr, cg, cb = base_r, base_g, base_b

            if -6.0 * s <= d <= 0.0:
                depth = _clamp01(1.0 + d / (6.0 * s))
                top_sh = max(0.0, -ny) * (depth ** 1.6)
                bot_catch = max(0.0, ny) * (depth ** 2.2)
                cr = cr * (1.0 - 0.52 * top_sh) + bot_catch * 26.0
                cg = cg * (1.0 - 0.50 * top_sh) + bot_catch * 36.0
                cb = cb * (1.0 - 0.45 * top_sh) + bot_catch * 54.0

            if -1.8 * s <= d <= 0.8 * s:
                rim_t = _clamp01(1.0 - abs(d + 0.35 * s) / (1.1 * s)) ** 1.3
                if focused:
                    cr += rim_t * 15.0
                    cg += rim_t * 175.0
                    cb += rim_t * 245.0
                else:
                    dot_br = max(0.0, nx * 0.70710678 + ny * 0.70710678)
                    spec = 0.22 + 0.55 * (dot_br ** 1.6)
                    cr += rim_t * spec * 110.0
                    cg += rim_t * spec * 135.0
                    cb += rim_t * spec * 185.0

            out[idx] = _clamp255(cr)
            out[idx + 1] = _clamp255(cg)
            out[idx + 2] = _clamp255(cb)
            out[idx + 3] = _clamp255(alpha_val * cov)
            idx += 4

    return encode_png_rgba(w, h, out)


def render_single_asset(name: str, scale: int) -> bytes:
    """Render an individual asset cleanly (used for lazy procedural fallback)."""
    if name == 'pathbar_normal':
        return _render_recessed_panel(scale, PATHBAR_W, PATHBAR_H, PATHBAR_RADIUS, PATHBAR_PAD, False, 'pathbar')
    if name == 'pathbar_focus':
        return _render_recessed_panel(scale, PATHBAR_W, PATHBAR_H, PATHBAR_RADIUS, PATHBAR_PAD, True, 'pathbar')
    if name == 'status_panel':
        return _render_recessed_panel(scale, STATUS_W, STATUS_H, STATUS_RADIUS, STATUS_PAD, False, 'status')
    if name.startswith('btn_'):
        _, variant, state = name.split('_')
        if variant == 'install':
            return _render_pill_button(scale, INSTALL_W, INSTALL_H, BTN_RADIUS, BTN_PAD, 'install', state)
        if variant == 'restore':
            return _render_pill_button(scale, RESTORE_W, RESTORE_H, BTN_RADIUS, BTN_PAD, 'restore', state)
        if variant == 'browse':
            return _render_pill_button(scale, BROWSE_W, BROWSE_H, BROWSE_RADIUS, BROWSE_PAD, 'browse', state)
    raise KeyError(f'Unknown standalone asset: {name}')


def render_scale_assets(scale: int) -> Dict[str, bytes]:
    """Generate all 32-bit RGBA PNG assets for a given integer DPI scale (1 or 2)."""
    w = WINDOW_W * scale
    h = WINDOW_H * scale
    sharp_rgb = _render_aurora_field(w, h)
    frost_radius = max(12, 18 * scale)
    frost_rgb = (
        _frost_blur(sharp_rgb[0], w, h, frost_radius, passes=3),
        _frost_blur(sharp_rgb[1], w, h, frost_radius, passes=3),
        _frost_blur(sharp_rgb[2], w, h, frost_radius, passes=3),
    )

    assets: Dict[str, bytes] = {
        'backdrop': encode_png_rgba(w, h, _fields_to_rgba(*sharp_rgb, w, h)),
        'card': _render_glass_card(scale, sharp_rgb, frost_rgb),
    }
    for name in ASSET_NAMES:
        if name not in assets:
            assets[name] = render_single_asset(name, scale)
    return assets


def generate_assets(output_dir: Optional[Path] = None, scales: Tuple[int, ...] = (1, 2)) -> Dict[int, Dict[str, bytes]]:
    """Generate (and optionally save) all high-DPI Liquid Glass PNG assets."""
    result: Dict[int, Dict[str, bytes]] = {}
    for scale in scales:
        rendered = render_scale_assets(scale)
        result[scale] = rendered
        if output_dir is not None:
            scale_dir = Path(output_dir) / f'{scale}x'
            scale_dir.mkdir(parents=True, exist_ok=True)
            for name, png_bytes in rendered.items():
                (scale_dir / f'{name}.png').write_bytes(png_bytes)
    return result


def detect_scale(root) -> int:
    """Detect whether @1x or @2x HiDPI textures best match current display DPI."""
    try:
        dpi = float(root.winfo_fpixels('1i'))
        if dpi >= 144.0:
            return 2
    except Exception:
        pass
    return 1


class GlassAssets:
    def __init__(self, scale: int, photos: Dict[str, object], source: str, root: object, scale_dir: Path):
        self.scale = scale
        self.photos = photos
        self.source = source
        self.root = root
        self.scale_dir = scale_dir

    def s(self, value: float) -> int:
        return int(round(value * self.scale))

    def get(self, name: str):
        """Return PhotoImage for `name`, lazily loading interactive state on demand."""
        photo = self.photos.get(name)
        if photo is not None:
            return photo
        if tk is None:
            raise RuntimeError('tkinter is required to instantiate PhotoImage assets')
        path = self.scale_dir / f'{name}.png'
        if path.is_file():
            photo = tk.PhotoImage(master=self.root, file=str(path))
        else:
            photo = tk.PhotoImage(master=self.root, data=base64.b64encode(render_single_asset(name, self.scale)))
        self.photos[name] = photo
        return photo

    def preload_interactive(self) -> None:
        """Load remaining hover/pressed/disabled states after first paint."""
        for name in INTERACTIVE_ASSET_NAMES:
            if name not in self.photos:
                self.get(name)


def load_glass_assets(
    root,
    scale: Optional[int] = None,
    assets_dir: Optional[Path] = None,
    preload_all: bool = False,
) -> GlassAssets:
    """Load initial visible PNG assets (<50 ms) with lazy interactive preload."""
    if tk is None:
        raise RuntimeError('tkinter is required to instantiate PhotoImage assets')
    chosen_scale = scale if scale in (1, 2) else detect_scale(root)
    base_dir = Path(assets_dir) if assets_dir is not None else ASSETS_DIR
    scale_dir = base_dir / f'{chosen_scale}x'

    names = ASSET_NAMES if preload_all else INITIAL_ASSET_NAMES
    photos: Dict[str, object] = {}
    if all((scale_dir / f'{name}.png').is_file() for name in names):
        for name in names:
            photos[name] = tk.PhotoImage(master=root, file=str(scale_dir / f'{name}.png'))
        return GlassAssets(scale=chosen_scale, photos=photos, source='disk', root=root, scale_dir=scale_dir)

    generated = render_scale_assets(chosen_scale)
    for name in ASSET_NAMES:
        photos[name] = tk.PhotoImage(master=root, data=base64.b64encode(generated[name]))
    return GlassAssets(scale=chosen_scale, photos=photos, source='generated', root=root, scale_dir=scale_dir)


def pick_linux_sans_font(root=None) -> str:
    """Select cleanest installed sans-serif font family on Linux/Tk."""
    preferred = ('Inter', 'Ubuntu', 'Noto Sans', 'Cantarell', 'DejaVu Sans', 'Segoe UI', 'sans-serif')
    try:
        from tkinter import font as tkfont
        available = {name.lower(): name for name in tkfont.families(root)}
        for candidate in preferred:
            if candidate.lower() in available:
                return available[candidate.lower()]
    except Exception:
        pass
    return 'sans-serif'


if __name__ == '__main__':
    import time
    t0 = time.perf_counter()
    generated = generate_assets(ASSETS_DIR, scales=(1, 2))
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    for sc, items in generated.items():
        total_kb = sum(len(b) for b in items.values()) / 1024.0
        print(f'Scale {sc}x: {len(items)} assets, {total_kb:.1f} KB total')
    print(f'Generated all assets in {elapsed_ms:.1f} ms -> {ASSETS_DIR}')

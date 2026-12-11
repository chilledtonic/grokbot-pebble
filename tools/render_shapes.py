#!/usr/bin/env python3
"""Rasterize open-bot-avatar silhouettes into crisp Pebble PNGs.

Geometry is the library's gallery and starter examples (MIT, Dominik Scholz),
plus vocabulary silhouettes written to the same contract: one clockwise path
in a 0 0 100 100 box and a pair of pill eyes (4 by 11 units at scale 1).
Pixels are only black, white, or transparent. No antialiasing.
"""

import json
import math
import os
import re
import shutil
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB_SRC = os.environ.get('AVATAR_SRC', '/tmp/src-read/open-bot-avatar')
OUT_DIR = os.path.join(ROOT, 'resources', 'images', 'shapes')
LIB_DIR = os.path.join(ROOT, 'resources', 'shapes', 'library')
EYE_W = 4.0
EYE_H = 11.0
BOOST = 1.45

# Vocabulary the watch looks up. Paths follow the avatar contract. Pumpkin is
# the library ghost: open-bot-avatar has no pumpkin.
VOCAB = [
    {
        'id': 'blob', 'name': 'Blob',
        'body': {'path': 'M50 16C68 16 82 28 82 48C82 72 68 86 50 86C32 86 18 72 18 48C18 28 32 16 50 16Z'},
        'eyes': {'x': 50, 'y': 48, 'spacing': 16, 'scale': 1.2},
    },
    {
        'id': 'pebble', 'name': 'Pebble',
        'body': {'path': 'M50 18C72 16 86 30 84 50C82 74 68 88 46 86C24 84 12 66 16 44C20 24 32 18 50 18Z'},
        'eyes': {'x': 50, 'y': 48, 'spacing': 16, 'scale': 1.15},
    },
    {
        'id': 'bean', 'name': 'Bean',
        'body': {'path': 'M40 16C58 12 78 22 82 42C86 64 74 86 52 88C30 90 14 74 16 52C18 32 26 20 40 16Z'},
        'eyes': {'x': 48, 'y': 48, 'spacing': 14, 'scale': 1.1},
    },
    {
        'id': 'squircle', 'name': 'Squircle',
        'body': {'path': 'M32 16H68C82 16 86 22 86 36V64C86 80 80 86 64 86H36C20 86 14 80 14 64V36C14 20 20 16 32 16Z'},
        'eyes': {'x': 50, 'y': 48, 'spacing': 16, 'scale': 1.15},
    },
    {
        'id': 'tablet', 'name': 'Tablet',
        'body': {'path': 'M22 30H78C88 30 92 36 92 46V58C92 68 86 74 76 74H24C14 74 8 68 8 58V46C8 36 14 30 22 30Z'},
        'eyes': {'x': 50, 'y': 52, 'spacing': 18, 'scale': 1.05},
    },
    {
        'id': 'capsule', 'name': 'Capsule',
        'body': {'path': 'M34 28H66A22 22 0 0 1 66 72H34A22 22 0 0 1 34 28Z'},
        'eyes': {'x': 50, 'y': 50, 'spacing': 16, 'scale': 1.1},
    },
    {
        'id': 'cylinder', 'name': 'Cylinder',
        'body': {'path': 'M30 24H70C82 24 86 32 86 40V74C86 84 76 88 64 88H36C24 88 14 84 14 74V40C14 32 18 24 30 24Z'},
        'eyes': {'x': 50, 'y': 54, 'spacing': 16, 'scale': 1.1},
    },
    {
        'id': 'hex', 'name': 'Hex',
        'body': {'path': 'M50 12L84 32L84 68L50 88L16 68L16 32Z'},
        'eyes': {'x': 50, 'y': 48, 'spacing': 16, 'scale': 1.1},
    },
    {
        'id': 'gem', 'name': 'Gem',
        'body': {'path': 'M50 12L86 38L70 88H30L14 38Z'},
        'eyes': {'x': 50, 'y': 50, 'spacing': 14, 'scale': 1.05},
    },
    {
        'id': 'crystal', 'name': 'Crystal',
        'body': {'path': 'M50 8L74 40L64 90H36L26 40Z'},
        'eyes': {'x': 50, 'y': 52, 'spacing': 12, 'scale': 1.0},
    },
    {
        'id': 'wedge', 'name': 'Wedge',
        'body': {'path': 'M16 80L50 16L84 80Z'},
        'eyes': {'x': 50, 'y': 60, 'spacing': 14, 'scale': 1.0},
    },
    {
        'id': 'dome', 'name': 'Dome',
        'body': {'path': 'M16 62C16 32 30 14 50 14C70 14 84 32 84 62V78C84 86 74 90 50 90C26 90 16 86 16 78Z'},
        'eyes': {'x': 50, 'y': 50, 'spacing': 16, 'scale': 1.15},
    },
    {
        'id': 'arch', 'name': 'Arch',
        'body': {'path': 'M18 86V50C18 28 32 14 50 14C68 14 82 28 82 50V86H64V54C64 42 58 36 50 36C42 36 36 42 36 54V86Z'},
        'eyes': {'x': 50, 'y': 44, 'spacing': 12, 'scale': 0.9},
    },
    {
        'id': 'teardrop', 'name': 'Teardrop',
        'body': {'path': 'M50 12C74 36 86 54 86 68C86 84 70 90 50 90C30 90 14 84 14 68C14 54 26 36 50 12Z'},
        'eyes': {'x': 50, 'y': 64, 'spacing': 16, 'scale': 1.15},
    },
    {
        'id': 'leaf', 'name': 'Leaf',
        'body': {'path': 'M50 14C72 30 88 50 78 72C68 90 54 90 50 82C46 90 32 90 22 72C12 50 28 30 50 14Z'},
        'eyes': {'x': 50, 'y': 52, 'spacing': 12, 'scale': 1.0},
    },
    {
        'id': 'square', 'name': 'Square',
        'body': {'path': 'M20 20H80V80H20Z'},
        'eyes': {'x': 50, 'y': 46, 'spacing': 16, 'scale': 1.15},
    },
    {
        'id': 'sparkle', 'name': 'Sparkle',
        'body': {'path': 'M50 8L60 40L92 50L60 60L50 92L40 60L8 50L40 40Z'},
        'eyes': {'x': 50, 'y': 50, 'spacing': 10, 'scale': 0.75},
    },
    {
        'id': 'clover', 'name': 'Clover',
        'body': {'path': 'M50 34C44 16 26 16 22 32C18 46 32 52 46 46C32 56 18 70 28 82C38 92 50 82 50 70C50 82 62 92 72 82C82 70 68 56 54 46C68 52 82 46 78 32C74 16 56 16 50 34Z'},
        'eyes': {'x': 50, 'y': 48, 'spacing': 12, 'scale': 0.9},
    },
    {
        'id': 'flower', 'name': 'Flower',
        'body': {'path': 'M50 20C56 8 72 10 74 24C88 20 98 34 88 46C100 56 94 72 78 70C82 86 66 94 54 82C48 96 32 94 30 78C14 86 4 70 16 58C4 48 12 32 28 36C22 20 38 10 50 20Z'},
        'eyes': {'x': 50, 'y': 50, 'spacing': 12, 'scale': 0.9},
    },
    {
        'id': 'heart', 'name': 'Heart',
        'body': {'path': 'M50 84C18 62 12 44 20 32C28 20 42 24 50 38C58 24 72 20 80 32C88 44 82 62 50 84Z'},
        'eyes': {'x': 50, 'y': 44, 'spacing': 14, 'scale': 1.05},
    },
    {
        'id': 'house', 'name': 'House',
        'body': {'path': 'M50 14L88 48V86H12V48Z'},
        'eyes': {'x': 50, 'y': 58, 'spacing': 16, 'scale': 1.1},
    },
    {
        'id': 'turkey', 'name': 'Turkey',
        'body': {'path': 'M50 70C34 70 24 58 24 46C24 34 34 24 50 24C66 24 76 34 76 46C76 58 66 70 50 70Z'
                 'M18 40C10 28 14 14 28 12C22 22 24 34 32 40Z'
                 'M82 40C90 28 86 14 72 12C78 22 76 34 68 40Z'
                 'M50 78C40 86 36 90 42 90C48 90 50 84 50 78C50 84 52 90 58 90C64 90 60 86 50 78Z'},
        'eyes': {'x': 50, 'y': 46, 'spacing': 14, 'scale': 1.0},
    },
]


def tokenize(d):
    if re.search(r'[^MmLlHhVvCcSsQqTtAaZz0-9.,eE+\-\s]', d):
        raise ValueError('bad path char')
    out = []
    i = 0
    num = re.compile(r'[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?')
    while i < len(d):
        c = d[i]
        if c in 'MmLlHhVvCcSsQqTtAaZz':
            out.append(c)
            i += 1
        elif c in ' \t\r\n,':
            i += 1
        else:
            m = num.match(d, i)
            if not m:
                raise ValueError('bad number at ' + d[i:i + 12])
            out.append(float(m.group(0)))
            i = m.end()
    return out


ARGN = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'C': 6, 'S': 4, 'Q': 4, 'T': 2, 'A': 7, 'Z': 0}


def parse_path(d):
    tokens = tokenize(d)
    segs = []
    i = 0
    cx = cy = sx = sy = 0.0
    cmd = ''
    prev_c = None
    prev_q = None
    while i < len(tokens):
        t = tokens[i]
        if isinstance(t, str):
            cmd = t
            i += 1
            if cmd in 'Zz':
                segs.append(('Z',))
                cx, cy = sx, sy
                prev_c = prev_q = None
                continue
        up = cmd.upper()
        rel = cmd != up
        n = ARGN[up]
        args = tokens[i:i + n]
        if len(args) < n or any(isinstance(a, str) for a in args):
            raise ValueError('short ' + cmd)
        i += n
        ox, oy = (cx, cy) if rel else (0.0, 0.0)
        next_c = next_q = None
        if up == 'M':
            cx, cy = args[0] + ox, args[1] + oy
            sx, sy = cx, cy
            segs.append(('M', cx, cy))
            cmd = 'l' if rel else 'L'
        elif up == 'L':
            cx, cy = args[0] + ox, args[1] + oy
            segs.append(('L', cx, cy))
        elif up == 'H':
            cx = args[0] + ox
            segs.append(('L', cx, cy))
        elif up == 'V':
            cy = args[0] + oy
            segs.append(('L', cx, cy))
        elif up == 'C':
            x1, y1, x2, y2, x, y = [args[k] + (ox if k % 2 == 0 else oy) for k in range(6)]
            segs.append(('C', x1, y1, x2, y2, x, y))
            next_c = (x2, y2)
            cx, cy = x, y
        elif up == 'S':
            x1 = 2 * cx - prev_c[0] if prev_c else cx
            y1 = 2 * cy - prev_c[1] if prev_c else cy
            x2, y2, x, y = args[0] + ox, args[1] + oy, args[2] + ox, args[3] + oy
            segs.append(('C', x1, y1, x2, y2, x, y))
            next_c = (x2, y2)
            cx, cy = x, y
        elif up == 'Q':
            x1, y1, x, y = args[0] + ox, args[1] + oy, args[2] + ox, args[3] + oy
            segs.append(('Q', x1, y1, x, y))
            next_q = (x1, y1)
            cx, cy = x, y
        elif up == 'T':
            x1 = 2 * cx - prev_q[0] if prev_q else cx
            y1 = 2 * cy - prev_q[1] if prev_q else cy
            x, y = args[0] + ox, args[1] + oy
            segs.append(('Q', x1, y1, x, y))
            next_q = (x1, y1)
            cx, cy = x, y
        elif up == 'A':
            rx, ry, rot, large, sweep, x, y = args
            x += ox
            y += oy
            segs.append(('A', rx, ry, rot, int(large), int(sweep), x, y, cx, cy))
            cx, cy = x, y
        prev_c, prev_q = next_c, next_q
    return segs


def sample_arc(x0, y0, rx, ry, rot, large, sweep, x, y):
    if rx == 0 or ry == 0 or (x0 == x and y0 == y):
        return [(x, y)]
    phi = math.radians(rot)
    cos, sin = math.cos(phi), math.sin(phi)
    dx, dy = (x0 - x) / 2, (y0 - y) / 2
    x1p = cos * dx + sin * dy
    y1p = -sin * dx + cos * dy
    rx, ry = abs(rx), abs(ry)
    lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry)
    if lam > 1:
        k = math.sqrt(lam)
        rx *= k
        ry *= k
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    coef = math.sqrt(max(0.0, num / den))
    if large == sweep:
        coef = -coef
    cxp = coef * rx * y1p / ry
    cyp = -coef * ry * x1p / rx
    cx = cos * cxp - sin * cyp + (x0 + x) / 2
    cy = sin * cxp + cos * cyp + (y0 + y) / 2

    def ang(ux, uy, vx, vy):
        return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)

    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    if sweep and dt < 0:
        dt += 2 * math.pi
    steps = max(8, min(64, int(abs(dt) / 0.18) + 1))
    pts = []
    for k in range(1, steps + 1):
        t = t1 + dt * k / steps
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cos * ex - sin * ey + cx, sin * ex + cos * ey + cy))
    return pts


def flatten(segs):
    polys = []
    cur = []
    px = py = 0.0
    for s in segs:
        if s[0] == 'M':
            if len(cur) >= 3:
                polys.append(cur)
            cur = [(s[1], s[2])]
            px, py = s[1], s[2]
        elif s[0] == 'L':
            cur.append((s[1], s[2]))
            px, py = s[1], s[2]
        elif s[0] == 'C':
            x1, y1, x2, y2, x, y = s[1:]
            m = max(math.hypot(px - 2 * x1 + x2, py - 2 * y1 + y2), math.hypot(x1 - 2 * x2 + x, y1 - 2 * y2 + y))
            n = min(24, max(2, int(math.sqrt(m / 0.4)) + 1))
            for k in range(1, n + 1):
                t = k / n
                u = 1 - t
                cur.append((
                    u * u * u * px + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * x,
                    u * u * u * py + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y,
                ))
            px, py = x, y
        elif s[0] == 'Q':
            x1, y1, x, y = s[1:]
            n = min(16, max(2, int(math.sqrt(math.hypot(px - 2 * x1 + x, py - 2 * y1 + y) / 0.5)) + 1))
            for k in range(1, n + 1):
                t = k / n
                u = 1 - t
                cur.append((u * u * px + 2 * u * t * x1 + t * t * x, u * u * py + 2 * u * t * y1 + t * t * y))
            px, py = x, y
        elif s[0] == 'A':
            rx, ry, rot, large, sweep, x, y, x0, y0 = s[1:]
            cur.extend(sample_arc(x0, y0, rx, ry, rot, large, sweep, x, y))
            px, py = x, y
        elif s[0] == 'Z':
            if len(cur) >= 3:
                polys.append(cur)
            cur = []
    if len(cur) >= 3:
        polys.append(cur)
    return polys


def winding(polys, x, y):
    w = 0
    for poly in polys:
        j = len(poly) - 1
        for i in range(len(poly)):
            xi, yi = poly[i]
            xj, yj = poly[j]
            if (yi > y) != (yj > y):
                xcross = (xj - xi) * (y - yi) / (yj - yi + 0.0) + xi
                if x < xcross:
                    w += 1 if yi < yj else -1
            j = i
    return w


def in_stadium(px, py, cx, cy, w, h):
    hw, hh = w / 2.0, h / 2.0
    r = min(hw, hh)
    if abs(px - cx) > hw or abs(py - cy) > hh:
        return False
    # Capsule taller than wide: two circles and a rectangle between.
    if h >= w:
        cy1, cy2 = cy - (hh - r), cy + (hh - r)
        if cy1 <= py <= cy2 and abs(px - cx) <= r:
            return True
        return (px - cx) ** 2 + (py - cy1) ** 2 <= r * r or (px - cx) ** 2 + (py - cy2) ** 2 <= r * r
    cx1, cx2 = cx - (hw - r), cx + (hw - r)
    if cx1 <= px <= cx2 and abs(py - cy) <= r:
        return True
    return (px - cx1) ** 2 + (py - cy) ** 2 <= r * r or (px - cx2) ** 2 + (py - cy) ** 2 <= r * r


def eye_size(defn, size):
    e = defn['eyes']
    w = EYE_W * e['scale'] * BOOST / 100.0 * size
    h = EYE_H * e['scale'] * BOOST / 100.0 * size
    gap = e['spacing'] / 100.0 * size
    if size <= 30:
        # A 4-unit eye is about one pixel at 20px. Keep a tall pill that still
        # sits between the two centers from the definition.
        max_w = max(1.6, gap - 0.8)
        w = min(max(w, 2.0), max_w)
        h = max(h, w * (EYE_H / EYE_W))
    return w, h


def render(defn, size):
    polys = flatten(parse_path(defn['body']['path']))
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    pix = img.load()
    e = defn['eyes']
    ew, eh = eye_size(defn, size)
    gap = e['spacing'] / 100.0 * size
    ecx = e['x'] / 100.0 * size
    ecy = e['y'] / 100.0 * size
    centers = (ecx - gap / 2.0, ecx + gap / 2.0)
    for y in range(size):
        for x in range(size):
            # Pixel center, viewBox units.
            vx = (x + 0.5) / size * 100.0
            vy = (y + 0.5) / size * 100.0
            if winding(polys, vx, vy) == 0:
                continue
            px, py = x + 0.5, y + 0.5
            eye = in_stadium(px, py, centers[0], ecy, ew, eh) or in_stadium(px, py, centers[1], ecy, ew, eh)
            pix[x, y] = (255, 255, 255, 255) if eye else (0, 0, 0, 255)
    return img


def invert(img):
    out = Image.new('RGBA', img.size, (0, 0, 0, 0))
    src, dst = img.load(), out.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = src[x, y]
            if a == 0:
                continue
            dst[x, y] = (0, 0, 0, 255) if r > 128 else (255, 255, 255, 255)
    return out


def res_id(shape_id, kind):
    return 'SHAPE_' + shape_id.upper().replace('-', '_') + '_' + kind


def load_library():
    os.makedirs(LIB_DIR, exist_ok=True)
    found = []
    gallery = os.path.join(LIB_SRC, 'gallery')
    for name in sorted(os.listdir(gallery)):
        if not name.endswith('.json'):
            continue
        data = json.load(open(os.path.join(gallery, name)))
        if not isinstance(data, dict) or 'body' not in data:
            continue
        shutil.copy(os.path.join(gallery, name), os.path.join(LIB_DIR, name))
        found.append(data)
    text = open(os.path.join(LIB_SRC, 'packages', 'core', 'src', 'examples.ts')).read()
    examples = []
    for m in re.finditer(r"id: '([^']+)'", text):
        chunk = text[m.start():m.start() + 1800]
        path_at = chunk.find('path:')
        eyes_at = chunk.find('eyes:')
        if path_at < 0 or eyes_at < 0:
            continue
        path = ''.join(re.findall(r"'([^']*)'", chunk[path_at:eyes_at]))
        eyes_src = chunk[eyes_at:eyes_at + 200]
        nums = dict(re.findall(r'(x|y|spacing|scale):\s*([0-9.]+)', eyes_src))
        name_m = re.search(r"name: '([^']+)'", chunk)
        item = {
            'version': 1,
            'id': m.group(1),
            'name': name_m.group(1) if name_m else m.group(1),
            'body': {'path': path},
            'eyes': {k: float(nums[k]) for k in ('x', 'y', 'spacing', 'scale')},
        }
        examples.append(item)
        json.dump(item, open(os.path.join(LIB_DIR, item['id'] + '.json'), 'w'), indent=2)
        json.dump(item, open(os.path.join(LIB_DIR, item['id'] + '.json'), 'w'))
    return found, examples


def arrow(direction):
    img = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    pix = img.load()
    # A 7-pixel chevron, two pixels thick, white.
    rows = [2, 3, 4, 5, 6, 7, 8]
    for i, y in enumerate(rows if direction == 'up' else list(reversed(rows))):
        span = i if direction == 'up' else i
        # rebuild simply
    pts = []
    for i in range(7):
        y = 3 + i
        inset = i if direction == 'down' else 6 - i
        for t in range(2):
            pts.append((4 + inset, y + t if direction == 'up' else y))
            pts.append((11 - inset, y + t if direction == 'up' else y))
    # cleaner geometry
    img = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    pix = img.load()
    for i in range(6):
        y = (4 + i) if direction == 'down' else (10 - i)
        left = 3 + i
        right = 12 - i
        for dx in (0,):
            if 0 <= left < 16 and 0 <= y < 16:
                pix[left, y] = (255, 255, 255, 255)
                if y + 1 < 16:
                    pix[left, y + 1] = (255, 255, 255, 255)
            if 0 <= right < 16 and 0 <= y < 16:
                pix[right, y] = (255, 255, 255, 255)
                if y + 1 < 16:
                    pix[right, y + 1] = (255, 255, 255, 255)
    return img


def zoom(img, scale):
    return img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST)


def contact(shapes, alts, old_heart):
    cell_w, cell_h = 210, 150
    cols = 6
    rows = math.ceil(len(shapes) / cols) + 2
    sheet = Image.new('RGB', (cols * cell_w, rows * cell_h + 40), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((8, 8), 'open-bot-avatar shapes. Small is 20px at 4x. Large is 88px. Menu row is 25px at 4x.', fill=(0, 0, 0))
    for i, (sid, sm, lg, note) in enumerate(shapes):
        c, r = i % cols, i // cols
        x, y = c * cell_w + 8, 36 + r * cell_h
        sheet.paste(zoom(sm, 4), (x, y), zoom(sm, 4))
        sheet.paste(lg, (x + 96, y), lg)
        label = sid + (('  ' + note) if note else '')
        draw.text((x, y + 100), label[:28], fill=(0, 0, 0))
    base = 36 + math.ceil(len(shapes) / cols) * cell_h
    draw.text((8, base), 'Menu icon alternatives. Controller is the one in the launcher.', fill=(0, 0, 0))
    for i, (sid, icon, chosen) in enumerate(alts):
        x = 8 + i * 120
        y = base + 24
        sheet.paste(zoom(icon, 4), (x, y), zoom(icon, 4))
        draw.text((x, y + 110), ('MENU ' if chosen else '') + sid, fill=(0, 0, 0))
    if old_heart is not None:
        x = 8 + len(alts) * 120
        y = base + 24
        oh = old_heart.resize((100, 90), Image.Resampling.NEAREST)
        sheet.paste(oh, (x, y), oh)
        draw.text((x, y + 110), 'old Ari heart', fill=(0, 0, 0))
    return sheet


def main():
    gallery, examples = load_library()
    by_id = {}
    for item in gallery + examples + VOCAB:
        by_id[item['id']] = item
    # Pumpkin uses the ghost silhouette. The library has no pumpkin.
    ghost = by_id['ghost']
    by_id['pumpkin'] = {
        'id': 'pumpkin', 'name': 'Pumpkin',
        'body': ghost['body'], 'eyes': ghost['eyes'],
        'note': 'ghost',
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    order = []
    for item in gallery + examples:
        if item['id'] not in order:
            order.append(item['id'])
    for item in VOCAB:
        if item['id'] not in order:
            order.append(item['id'])
    if 'pumpkin' not in order:
        order.append('pumpkin')

    media = []
    rows = []
    rendered = {}
    for sid in order:
        defn = by_id[sid]
        sm = render(defn, 20)
        lg = render(defn, 88)
        inv = invert(sm)
        menu = render(defn, 25) if sid in ('controller', 'ghost', 'chat', 'pebble', 'mug', 'blob', 'heart') else None
        for kind, img in (('SM', sm), ('LG', lg), ('INV', inv)):
            fn = 'shape_%s_%s.png' % (sid.replace('-', '_'), kind.lower())
            img.save(os.path.join(OUT_DIR, fn))
            media.append({
                'type': 'bitmap',
                'name': res_id(sid, kind),
                'file': 'images/shapes/' + fn,
            })
        rendered[sid] = (sm, lg, menu)
        note = 'uses ghost' if sid == 'pumpkin' else ''
        rows.append((sid, sm, lg, note))
        print(sid, 'ok')

    # Launcher icon: controller, the first starter and the editor's sample.
    menu_img = rendered['controller'][2]
    menu_img.save(os.path.join(ROOT, 'resources', 'images', 'menu_icon.png'))
    menu_img.save(os.path.join(ROOT, 'resources', 'images', 'menu_icon~bw.png'))
    arrow('up').save(os.path.join(ROOT, 'resources', 'images', 'action_up.png'))
    arrow('down').save(os.path.join(ROOT, 'resources', 'images', 'action_down.png'))
    media.append({'type': 'bitmap', 'name': 'ACTION_UP', 'file': 'images/action_up.png'})
    media.append({'type': 'bitmap', 'name': 'ACTION_DOWN', 'file': 'images/action_down.png'})

    pkg_path = os.path.join(ROOT, 'package.json')
    pkg = json.load(open(pkg_path))
    keep = []
    drop_names = {'SPRITE_IDLE', 'SPRITE_TALK', 'SPRITE_WAVE', 'SPRITE_LISTEN',
                  'SPRITE_IDLE_BIG', 'SPRITE_TALK_BIG', 'SPRITE_WAVE_BIG', 'SPRITE_LISTEN_BIG',
                  'ACTION_PROMPTS'}
    for item in pkg['pebble']['resources']['media']:
        if item.get('name') in drop_names:
            continue
        keep.append(item)
    # Replace a previous shapes run.
    keep = [item for item in keep if not str(item.get('name', '')).startswith('SHAPE_')
            and item.get('name') not in ('ACTION_UP', 'ACTION_DOWN')]
    pkg['pebble']['resources']['media'] = keep + media
    json.dump(pkg, open(pkg_path, 'w'), indent=2)
    open(pkg_path, 'a').write('\n')

    header = ['#pragma once', '#include <pebble.h>', 'typedef enum { SHAPE_SM = 0, SHAPE_LG = 1, SHAPE_INV = 2 } ShapeKind;',
              'uint32_t shape_resource(const char *name, ShapeKind kind);', '']
    lines = ['#include "shapes.auto.h"', '#include <string.h>', 'typedef struct { const char *name; uint32_t sm, lg, inv; } ShapeArt;',
             'static const ShapeArt s_shapes[] = {']
    for sid in order:
        lines.append('  { "%s", RESOURCE_ID_%s, RESOURCE_ID_%s, RESOURCE_ID_%s },' % (
            sid, res_id(sid, 'SM'), res_id(sid, 'LG'), res_id(sid, 'INV')))
    lines += [
        '};',
        'uint32_t shape_resource(const char *name, ShapeKind kind) {',
        '  if (!name) return 0;',
        '  for (unsigned i = 0; i < sizeof(s_shapes) / sizeof(s_shapes[0]); i++) {',
        '    if (strcmp(s_shapes[i].name, name) != 0) continue;',
        '    if (kind == SHAPE_LG) return s_shapes[i].lg;',
        '    if (kind == SHAPE_INV) return s_shapes[i].inv;',
        '    return s_shapes[i].sm;',
        '  }',
        '  return 0;',
        '}',
        '',
    ]
    open(os.path.join(ROOT, 'src', 'c', 'shapes.auto.h'), 'w').write('\n'.join(header))
    open(os.path.join(ROOT, 'src', 'c', 'shapes.auto.c'), 'w').write('\n'.join(lines))

    old = None
    old_path = os.path.join(ROOT, 'resources', 'images', 'sprite_idle.png')
    if os.path.exists(old_path):
        old = Image.open(old_path).convert('RGBA')
    alts = []
    for sid in ('controller', 'ghost', 'chat', 'pebble', 'mug', 'blob', 'heart'):
        alts.append((sid, rendered[sid][2], sid == 'controller'))
    sheet = contact(rows, alts, old)
    os.makedirs('/opt/cursor/artifacts', exist_ok=True)
    sheet.save('/opt/cursor/artifacts/grokbot-shapes.png')
    print('shapes', len(order), 'sheet', sheet.size)


if __name__ == '__main__':
    main()

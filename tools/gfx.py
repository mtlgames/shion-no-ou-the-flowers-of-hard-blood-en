"""Redraws the Japanese graphics text in English, from recipes in gfx/<group>.json, on the dump's own art.

    python -X utf8 tools/gfx.py GROUP ... [--only SCREEN ...]   check, then work/gfx/out/GROUP/<screen>.png (English),
                                     jp/<screen>.png (original) and sheet.png (both, side by side, zoomed)
    python -X utf8 tools/gfx.py --all [--quiet]   every group: errors only (the build does the same)
    python -X utf8 tools/gfx.py --show SCREEN ... [--grid]   originals alone, to work/gfx/out/show/, zoomed 4x; --grid rules
                                     every 16 px for reading coordinates

A group file is {"defaults": {STYLE: {..}}, "screens": {SCREEN: SPEC}}; gfx/styles.json holds the shared styles.
SCREEN is
    name        the picture of data/name.NSCR
    name#5      cell 5 of data/name.NCER (sprites; the picture is the cell's own bounding box)
    name!       data/name.NCGR as a sheet, for tiles the code picks by number
SPEC is a list of steps, run in order (a string SPEC "=other" repeats another screen's steps):
    {"clear": [x, y, w, h], "fill": F}   F: "#rrggbb" | "key" (transparent) | "inpaint" (rebuild from the surroundings)
             | "row" (each row takes the colour just left of the rect; "rowr": right of it)
             | "merge:a,b" (with "ink": take each pixel from the first of these screens whose own lettering doesn't
             cover it, inpaint the rest: for screens that share a background) | "@screen" (the same area of another original screen) | "@screen:x,y" (from x,y there)
             | "@screen*0.67" (the same area of another original screen, darkened)
             with "ink": ["#fff", ..], "tol": 60, "grow": 2, only pixels near these colours are replaced
    {"text": "...", "box": [x, y, w, h], "style": STYLE, ..}   \n breaks lines; any style key can be given here too
    {"button": "Back", "at": [x, y], "w": 64}   a brushed-metal button whose picture starts at x, y (w wide, 24 high):
             takes its old label off and writes the new one; "pad": 25 keeps the label right of a sprite the game
             draws over the button's left (the piece on the promotion buttons)
Style keys: font ("vwf" = the game text's pixel font, or a file in fonts/), size, scale (vwf only), fill, outline
[[colour, px], ..] innermost first, align left|center|right, valign top|middle|bottom, leading, xscale, tracking,
rotate (degrees, anticlockwise), aa (false: hard edges), shadow [colour, dx, dy], wrap (true: fill the box width).
Text that leaves its box, colours aside, is an error. Colours become the nearest one in the picture's palette.
"""
import argparse
import functools
import json
import re
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import nitro
import vwf

ROOT = Path(__file__).resolve().parents[1]
WORKERS = 6
GFX = ROOT / "gfx"
OUT = ROOT / "work/gfx/out"
FONTS = ROOT / "fonts"

# Palette of a file that has none of its own (the one the game loads for that screen).
PALETTES = {
    "animf": "ban", "button": "menu", "chara": "bg00", "kifubg": "tmenu", "kifudata": "tmenu", "kifutext": "tmenu",
    "koma": "ban", "mentu": "tmenu", "optcur": "option2","seiseki": "monmenu", "stuff": "ending", "vsdata": "vs",
    "menub": "menu", "tmenu2": "tmenu", "opb": "opb0", "wasu": "wasu",
    **{f"vs{n}{half}": "vs" for n in range(11) for half in ("u", "d", "ux", "dx")},
}
# Tiles of a screen that isn't named after its tiles.
TILES = {
    **{f"menu{i}": "menu" for i in range(1, 5)}, **{f"menub{i}": "menub" for i in range(1, 5)},
    **{f"button{s}": "button" for s in ("1 1b 2 2b 2c 3 3b 3c 4 4b 5 6 7").split()},
    **{f"opb{i}b": f"opb{i}" for i in range(4)}, **{f"seiseki{i}": "seiseki" for i in (2, 3, 4)},
    "titleb": "title", "title2b": "title2", "tmenub": "tmenu", "tmenu2b": "tmenu2", "kmenu2": "kmenu",
    "option2b": "option2", "ban1": "ban", "ban2": "ban", "kkachi2": "kkachi", "vsmode2": "vsmode",
    "galleryb": "gallery",
}


# The game writes names, digits and moves into these tiles by number, so their maps must stay as they are. In kmenu it
# greys a finished lesson's label by changing palette slot 2 to 0x4C in the tiles at the label's place (0x02012164).
LIVE = {"mentu", "seiseki", "vsdata", "kifudata", "kmenu"}  # mentu, seiseki: also labels no map shows ("mentu!")
# Maps that no longer fit their tiles (they show scrambled pictures). The game loads neither.
DEAD = {"menu", "kmenu2"}


class GfxError(ValueError):
    pass


@functools.lru_cache(None)
def palette(name):
    files, stem = nitro.files(), name
    if stem + ".NCLR" not in files:
        stem = PALETTES.get(name) or PALETTES.get(re.sub(r"\d+$", "", name))
        if not stem:
            raise GfxError(f"{name}: no palette known (tools/gfx.py PALETTES)")
    return nitro.palette(files[stem + ".NCLR"])


@functools.lru_cache(None)
def ncgr(name):
    return nitro.Ncgr(nitro.files()[name + ".NCGR"])


def tiles_of(screen):
    return TILES.get(screen, re.split("[#!]", screen)[0])


def family(tiles):
    """Every screen drawn with these tiles."""
    names = {k[:-5] for k in nitro.files() if k.endswith(".NSCR")} - DEAD
    return sorted(s for s in names if tiles_of(s) == tiles)


def cell_layout(screen):
    """(width, height, [(x, y, w, h, first tile, hflip, vflip)]) of a sprite cell, x and y from its bounding box."""
    name, index = screen.split("#")
    cells, shift = nitro.cells(nitro.files()[name + ".NCER"])
    objs = cells[int(index)]
    x0, y0 = min(o[0] for o in objs), min(o[1] for o in objs)
    w = max(o[0] + o[2] for o in objs) - x0
    h = max(o[1] + o[3] for o in objs) - y0
    # 8bpp sprites: the stored number counts 32 << shift bytes, a tile is 64
    return w, h, [(o[0] - x0, o[1] - y0, o[2], o[3], (o[4] << shift) // 2, o[5], o[6]) for o in objs]


@functools.lru_cache(None)
def original(screen):
    """The screen as an array of palette indices (read-only)."""
    tiles = ncgr(tiles_of(screen))
    if screen.endswith("!"):
        out = tiles.sheet().copy()
    elif "#" in screen:
        w, h, objs = cell_layout(screen)
        out = np.zeros((h, w), np.uint8)
        for x, y, ow, oh, first, hf, vf in reversed(objs):
            part = tiles.tiles[first:first + ow * oh // 64].reshape(oh // 8, ow // 8, 8, 8).swapaxes(1, 2).reshape(oh, ow)
            part = part[:, ::-1] if hf else part
            part = part[::-1] if vf else part
            view = out[y:y + oh, x:x + ow]
            view[part > 0] = part[part > 0]
    else:
        out = nitro.Nscr(nitro.files()[screen + ".NSCR"]).draw(tiles)
    out.flags.writeable = False
    return out


def rgb(colour):
    c = colour.lstrip("#")
    c = "".join(2 * d for d in c) if len(c) == 3 else c
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


def nearest(pixels, pal):
    """Palette index for each RGB pixel; index 0 (transparent) is never picked."""
    flat = pixels.reshape(-1, 3)
    uniq, back = np.unique(np.round(flat).astype(int), axis=0, return_inverse=True)
    weight = np.array([3, 5, 2])
    best = np.empty(len(uniq), np.uint8)
    for i in range(0, len(uniq), 2048):
        d = ((uniq[i:i + 2048, None] - pal[None, 1:].astype(int)) ** 2 * weight).sum(2)
        best[i:i + 2048] = d.argmin(1) + 1
    return best[back.reshape(-1)].reshape(pixels.shape[:2])


def dilate(cover, px):
    out = cover.copy()
    r = int(np.ceil(px))
    padded = np.pad(cover, r)
    h, w = cover.shape
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if (dx or dy) and np.hypot(dx, dy) <= px + 0.45:
                out = np.maximum(out, padded[r + dy:r + dy + h, r + dx:r + dx + w])
    return out


@functools.lru_cache(None)
def truetype(name, size):
    path = FONTS / name
    if not path.exists():
        raise GfxError(f"no font {name} in fonts/")
    return ImageFont.truetype(str(path), size)


def measure(line, st):
    if st["font"] == "vwf":
        return max(vwf.width(line) - 1, 0) * st.get("scale", 1) + st.get("tracking", 0) * max(len(line) - 1, 0)
    return truetype(st["font"], st["size"]).getlength(line) * st.get("xscale", 1) + st.get("tracking", 0) * max(len(line) - 1, 0)


def wrap(text, st, width):
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            trial = f"{line} {word}".strip()
            if line and measure(trial, st) > width:
                out.append(line)
                line = word
            else:
                line = trial
        out.append(line)
    return out


def draw_line(line, st):
    """(coverage 0..1 of one line, baseline row, left bearing column)."""
    track = st.get("tracking", 0)
    if st["font"] == "vwf":
        scale, x = st.get("scale", 1), 0
        out = np.zeros((16, vwf.width(line) + track * len(line) + 4), float)
        for char in line:
            code = vwf.CODE.get(vwf.FULLWIDTH.get(char, char))
            if code is None:
                raise GfxError(f"no glyph for {char!r} in the pixel font")
            _, adv, bits = vwf.FONT[code]
            for y, row in enumerate(bits):
                for b in range(16):
                    if row >> (15 - b) & 1 and x + b < out.shape[1]:
                        out[y, x + b] = 1
            x += adv + track
        return out.repeat(scale, 0).repeat(scale, 1), (vwf.CELL_TOP + 9) * scale, 0
    f = truetype(st["font"], st["size"])
    pad, asc, desc = st["size"], *f.getmetrics()
    w = int(f.getlength(line) + track * len(line)) + 2 * pad
    im = Image.new("L", (w, asc + desc + 2 * pad))
    d = ImageDraw.Draw(im)
    d.fontmode = "L" if st.get("aa", True) else "1"
    if track:
        x = pad
        for char in line:
            d.text((x, pad), char, 255, font=f)
            x += f.getlength(char) + track
    else:
        d.text((pad, pad), line, 255, font=f)
    xs = st.get("xscale", 1)
    if xs != 1:
        im = im.resize((max(1, round(w * xs)), im.height), Image.LANCZOS)
    return np.asarray(im, float) / 255, pad + asc, round(pad * xs)


def cap_height(st):
    if st["font"] == "vwf":
        return 9 * st.get("scale", 1)
    box = truetype(st["font"], st["size"]).getbbox("H")
    return box[3] - box[1]


def text_layer(step, st, shape):
    """[(RGB, coverage)] painted bottom to top, each the size of the screen."""
    x, y, w, h = step["box"]
    text = step["text"]
    lines = wrap(text, st, w) if st.get("wrap") else text.split("\n")
    cap = cap_height(st)
    leading = st.get("leading") or round((st.get("size") or 12 * st.get("scale", 1)) * 1.15)
    block = cap + leading * (len(lines) - 1)
    top = {"top": y, "middle": y + (h - block) / 2, "bottom": y + h - block}[st.get("valign", "middle")]
    margin = 64
    cover = np.zeros((shape[0] + 2 * margin, shape[1] + 2 * margin))
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        ink, base, bearing = draw_line(line, st)
        width = measure(line, st)
        rim = sum(px for _, px in st.get("outline", []))
        left = {"left": x + rim, "center": x + (w - width) / 2, "right": x + w - width - rim}[st.get("align", "center")]
        px, py = round(left) - bearing + margin, round(top + cap + i * leading) - base + margin
        if px < 0 or py < 0 or px + ink.shape[1] > cover.shape[1] or py + ink.shape[0] > cover.shape[0]:
            keep = ink.any(0).nonzero()[0]
            ink, px = ink[:, keep[0]:keep[-1] + 1], px + keep[0]
            if px < 0 or py < 0 or px + ink.shape[1] > cover.shape[1] or py + ink.shape[0] > cover.shape[0]:
                raise GfxError(f"{line!r}: {width:.0f} px wide, far outside its box")
        view = cover[py:py + ink.shape[0], px:px + ink.shape[1]]
        np.maximum(view, ink, out=view)
    if st.get("rotate"):
        im = Image.fromarray((cover * 255).astype(np.uint8))
        cover = np.asarray(im.rotate(st["rotate"], Image.BICUBIC, center=(margin + x + w / 2, margin + y + h / 2)), float) / 255
    layers, grown = [], cover
    for colour, px in st.get("outline", []):
        grown = dilate(grown, px)
        layers.insert(0, (rgb(colour), grown))
    if st.get("shadow"):
        colour, dx, dy = st["shadow"]
        layers.insert(0, (rgb(colour), np.roll(grown, (dy, dx), (0, 1))))
    layers.append((rgb(st.get("fill", "#fff")), cover))
    everything = np.maximum.reduce([c for _, c in layers]) > 0.35
    rows, cols = everything.any(1).nonzero()[0] - margin, everything.any(0).nonzero()[0] - margin
    if len(rows):
        over = {"left": x - cols[0], "right": cols[-1] + 1 - x - w, "top": y - rows[0], "bottom": rows[-1] + 1 - y - h}
        over = {k: int(v) for k, v in over.items() if v > 0}
        if over:
            raise GfxError(f"{text!r} leaves its box: {over} px (drawn at {cols[0]},{rows[0]}, "
                           f"{cols[-1] + 1 - cols[0]}x{rows[-1] + 1 - rows[0]})")
    return [(c, a[margin:-margin, margin:-margin]) for c, a in layers]


@functools.lru_cache(None)
def blank_button(w):
    """RGB of the metal under a button's label: per pixel, the median of the buttons whose label doesn't cover it.
    Every button gets the same metal, so the buttons keep sharing tiles."""
    import cv2
    places = {64: [("button2", 97, y) for y in range(16, 161, 24)] + [("button3b", 97, y) for y in range(40, 137, 24)],
              80: [("button1", 88, 32), ("button1", 88, 56)]}[w]
    pal, parts = palette("button"), []
    for screen, x, y in places:
        part = pal[original(screen)[y + 2:y + 20, x + 4:x + w - 9]].astype(float)
        ink = np.minimum(np.abs(part - 255).max(2), part.max(2)) < 24
        part[dilate(ink.astype(float), 1) > 0] = np.nan
        parts.append(part)
    stack = np.stack(parts)
    never = np.isnan(stack[..., 0]).all(0)
    stack[:, never] = 0
    metal = np.nanmedian(stack, 0)
    return cv2.inpaint(metal.astype(np.uint8), never.astype(np.uint8), 3, cv2.INPAINT_TELEA).astype(float)


@functools.lru_cache(None)
def metal_palette():
    """The button palette with only the colours the original buttons' metal uses. "To Be Continued" shows the same
    buttons with another palette, where the other entries turn purple or black."""
    pal, used = palette("button"), set()
    for screen, ys in (("button2", range(16, 161, 24)), ("button3b", range(40, 137, 24))):
        for y in ys:
            part = original(screen)[y + 2:y + 20, 101:152]
            rgb_ = pal[part].astype(float)
            ink = np.minimum(np.abs(rgb_ - 255).max(2), rgb_.max(2)) < 24
            used |= set(np.unique(part[~(dilate(ink.astype(float), 1) > 0)]).tolist())
    only = pal.astype(int).copy()
    only[[i for i in range(len(pal)) if i not in used]] = 10 ** 4  # never the nearest
    return only


def clear(step, idx, pal):
    x, y, w, h = step["clear"]
    if x < 0 or y < 0 or y + h > idx.shape[0] or x + w > idx.shape[1]:
        raise GfxError(f"clear {step['clear']} leaves the {idx.shape[1]}x{idx.shape[0]} picture")
    if "metal" in step:
        idx[y:y + h, x:x + w] = nearest(step["metal"], metal_palette() if pal is palette("button") else pal)
        return
    rect = np.zeros(idx.shape, bool)
    rect[y:y + h, x:x + w] = True

    def inked(picture):
        if not step.get("ink"):
            return rect
        near = np.zeros(idx.shape, bool)
        for colour in step["ink"]:
            near |= np.sqrt(((pal[picture].astype(float) - rgb(colour)) ** 2).sum(2)) <= step.get("tol", 60)
        return rect & (dilate((near & rect & (picture > 0)).astype(float), step.get("grow", 2)) > 0)

    area = inked(idx)
    fill = step["fill"]
    if fill.startswith("merge:"):
        for name in fill[6:].split(","):
            other = original(name)
            shown = area & ~inked(other)
            idx[shown] = other[shown]
            area &= ~shown
        fill = "inpaint"
    if fill == "key":
        idx[area] = 0
    elif fill == "inpaint":
        import cv2
        bgr = pal[idx][:, :, ::-1].astype(np.uint8)
        done = cv2.inpaint(bgr, area.astype(np.uint8), step.get("radius", 3), cv2.INPAINT_TELEA)[:, :, ::-1]
        idx[area] = nearest(done.astype(float), pal)[area]
    elif fill in ("row", "rowr"):
        side = idx[:, x - 1] if fill == "row" else idx[:, x + w]
        idx[area] = np.broadcast_to(side[:, None], idx.shape)[area]
    elif fill.startswith("@") and "*" in fill:
        name, dim = fill[1:].split("*")
        shade = palette(tiles_of(name))[original(name)].astype(float) * float(dim)
        idx[area] = nearest(shade, pal)[area]
    elif fill.startswith("@"):
        name, _, at = fill[1:].partition(":")
        src = original(name)
        sx, sy = map(int, at.split(",")) if at else (x, y)
        part = np.zeros_like(idx)
        part[y:y + h, x:x + w] = src[sy:sy + h, sx:sx + w]
        idx[area] = part[area]
    else:
        idx[area] = nearest(rgb(fill)[None, None], pal)[0, 0]


def redraw(screen, steps, defaults):
    idx, pal = original(screen).copy(), palette(tiles_of(screen))
    plain = []
    for step in steps:
        if "button" in step:
            x, y = step["at"]
            w = step.get("w", 64)
            inner = [x + 4, y + 2, w - 13, 18]
            pad = step.get("pad", 0)
            plain += [{"clear": inner, "metal": blank_button(w)},
                      {"text": step["button"], "box": [inner[0] + pad, inner[1], inner[2] - pad, inner[3]], "style": "button"}]
        else:
            plain.append(step)
    for step in plain:
        if "clear" in step:
            clear(step, idx, pal)
        else:
            st = {**defaults.get(step.get("style", ""), {}), **step}
            if step.get("style") and step["style"] not in defaults:
                raise GfxError(f"no style {step['style']!r}")
            for colour, cover in text_layer(step, st, idx.shape):
                on = cover > 0.06
                blend = np.where(idx == 0, 1.0 * (cover >= 0.5), cover)[..., None]
                on &= blend[..., 0] > 0
                mixed = pal[idx] * (1 - blend) + colour * blend
                idx[on] = nearest(mixed[on][:, None], pal)[:, 0]
    return idx


def groups(names=None):
    """{group: (defaults, {screen: steps})}"""
    out, styles = {}, json.loads((GFX / "styles.json").read_text(encoding="utf-8"))
    for path in sorted(GFX.glob("*.json")):
        if path.stem == "styles" or names and path.stem not in names:
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        screens = doc.get("screens", {})  # credits.json has "lines" instead: store_lines()
        steps = {s: screens[v[1:]] if isinstance(v, str) else v for s, v in screens.items()}
        out[path.stem] = ({**styles, **doc.get("defaults", {})}, steps)
    missing = set(names or ()) - set(out)
    if missing:
        raise GfxError(f"no gfx/{sorted(missing)[0]}.json")
    return out


ALIKE = 9  # RMS colour difference at which two background tiles may become one


def turned(part, flip):
    part = part[:, ::-1] if flip & 0x400 else part
    return part[::-1] if flip & 0x800 else part


def placed(nscr, idx):
    """[(tile number, (row, column, flip bits), picture the tile must hold)] of a screen."""
    out = []
    for y, x in np.ndindex(nscr.map.shape):
        v = int(nscr.map[y, x])
        part = turned(idx[y * 8:y * 8 + 8, x * 8:x * 8 + 8], v & 0xC00)
        out.append((v & 0x3FF, (y, x, v & 0xC00), part.tobytes()))
    return out


def merge_alike(tiles, new, room, untouched=()):
    """When the screens need more tiles than the file has, near-identical tiles (grain of the metal, a photo's noise)
    become the same tile, the most alike first. The tiles of untouched screens never change."""
    def cells(idx):
        for y, x in np.ndindex(idx.shape[0] // 8, idx.shape[1] // 8):
            yield idx[y * 8:y * 8 + 8, x * 8:x * 8 + 8]

    keep = {c.tobytes() for s in untouched for c in cells(new[s])}

    own = every = sorted({c.tobytes() for idx in new.values() for c in cells(idx)})
    spare = len(every) - room + 2  # a flipped place can need one more
    if spare <= 2:
        return
    pal = palette(tiles).astype(np.float32)
    raw = np.frombuffer(b"".join(every), np.uint8).reshape(-1, 64)
    colour = pal[raw].reshape(len(every), -1)
    clear_px = raw == 0
    pairs = []
    for i in range(len(own)):
        d = np.sqrt(((colour[i + 1:] - colour[i]) ** 2).mean(1))
        d[(clear_px[i + 1:] != clear_px[i]).any(1)] = 1e9
        pairs += [(d[j], i, i + 1 + j) for j in np.flatnonzero(d <= ALIKE)]
    becomes = {}
    for _, i, j in sorted(pairs):
        if spare <= 0:
            break
        if every[i] in keep:
            i, j = j, i
        if every[i] not in keep and i not in becomes and j not in becomes and i not in becomes.values():
            becomes[i] = j
            spare -= 1
    swap = {every[i]: raw[j].reshape(8, 8) for i, j in becomes.items()}
    for idx in new.values():
        for c in cells(idx):
            other = swap.get(c.tobytes())
            if other is not None:
                c[:] = other


def store_screens(tiles, new):
    """{file name: bytes}: the edited screens of one NCGR, in the tiles and maps the originals use. A screen without a
    recipe keeps its picture: a tile it shares with an edited one is never changed under it. A tile keeps its number
    when every place that shows it agrees on the picture; otherwise the place gets a tile nothing uses any more."""
    if tiles in LIVE:
        return store_live(tiles, new)
    g = nitro.Ncgr(nitro.files()[tiles + ".NCGR"])
    maps = {s: nitro.Nscr(nitro.files()[s + ".NSCR"]) for s in family(tiles)}
    tile = [t.tobytes() for t in g.tiles]
    untouched = [s for s in maps if s not in new]
    new = {s: (new[s] if s in new else original(s)).copy() for s in maps}
    shown = {n for s, m in maps.items() for n, _, _ in placed(m, new[s])}
    merge_alike(tiles, new, len(tile), untouched)
    places = [(n, s, at, part) for s, m in maps.items() for n, at, part in placed(m, new[s])]
    index, taken = {}, set()
    for same in (True, False):  # unchanged tiles keep their number first, then a new picture takes over its own place's
        for n, _, _, part in places:
            if n < len(tile) and n not in taken and part not in index and (tile[n] == part) >= same:
                index[part] = n
                taken.add(n)
    free = [n for n in range(len(tile)) if n not in taken]
    free.sort(key=lambda n: n not in shown)  # tiles no screen ever showed come last
    for _, s, (y, x, flip), part in places:
        if part not in index:
            if not free:
                raise GfxError(f"{tiles}: out of tiles ({len(tile)}, {len({p for *_, p in places})} wanted); "
                               "reuse backgrounds or shrink the text")
            index[part] = free.pop(0)
        maps[s].map[y, x] = int(maps[s].map[y, x]) & 0xFC00 | index[part]
    for part, n in index.items():
        tile[n] = part
    g.tiles = np.frombuffer(b"".join(tile), np.uint8).reshape(-1, 8, 8).copy()
    for s, idx in new.items():
        if not np.array_equal(maps[s].draw(g), idx):
            raise GfxError(f"{s}: stored picture differs from the drawn one")
    out = {tiles + ".NCGR": g.save()}
    out.update({s + ".NSCR": m.save() for s, m in maps.items()})
    return out


def store_live(tiles, new):
    """Screens whose tiles the code writes by number: the map stays, the tiles are edited in place."""
    g = nitro.Ncgr(nitro.files()[tiles + ".NCGR"])
    owner = {}
    for s, idx in new.items():
        m = nitro.Nscr(nitro.files()[s + ".NSCR"])
        for n, (y, x, _), part in placed(m, idx):
            if owner.setdefault(n, (part, s, x, y))[0] != part:
                raise GfxError(f"{s}: column {x}, row {y} shows the same tile as {owner[n][1:]} and they differ: draw only "
                               "where the original has its own tiles")
            g.tiles[n] = np.frombuffer(part, np.uint8).reshape(8, 8)
    return {tiles + ".NCGR": g.save()}


def store_sheet(tiles, new):
    """Sheets and sprite cells: the tiles are edited in place."""
    g = nitro.Ncgr(nitro.files()[tiles + ".NCGR"])
    owner = {}

    def put(n, raw, screen):
        if owner.setdefault(n, (raw, screen))[0] != raw:
            raise GfxError(f"{screen}: tile {n} is shared with {owner[n][1]} and they differ")
        g.tiles[n] = np.frombuffer(raw, np.uint8).reshape(8, 8)

    for s, idx in new.items():
        if s.endswith("!"):
            w = idx.shape[1] // 8
            for y, x in np.ndindex(idx.shape[0] // 8, w):
                put(y * w + x, idx[y * 8:y * 8 + 8, x * 8:x * 8 + 8].tobytes(), s)
            continue
        for x, y, w, h, first, hf, vf in cell_layout(s)[2]:
            part = idx[y:y + h, x:x + w]
            part = part[:, ::-1] if hf else part
            part = part[::-1] if vf else part
            for ty, tx in np.ndindex(h // 8, w // 8):
                put(first + ty * (w // 8) + tx, part[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].tobytes(), s)
    return {tiles + ".NCGR": g.save()}


def store_lines(name, doc):
    """({file: bytes}, [pictures]): a sprite file whose cells are one line of text each (the credits), rebuilt from
    {"cells": NAME, "style": .., "lines": [..]}: every cell gets new sprites, centred on its origin, in the old number of tiles."""
    ncer, g = nitro.files()[name + ".NCER"], nitro.Ncgr(nitro.files()[name + ".NCGR"])
    cells, shift = nitro.cells(ncer)
    lines, st, pal = doc["lines"], doc["style"], palette(name)
    if len(lines) != len(cells):
        raise GfxError(f"{name}: {len(lines)} lines for {len(cells)} cells")
    a, end = nitro.chunk(ncer, b"KBEC")
    table = a + struct.unpack_from("<I", ncer, a + 4)[0]
    heads, objs, pictures, used, placed_at = b"", b"", [], 0, {}
    g.tiles[:] = 0
    for i, line in enumerate(lines):
        room = np.zeros((16, 256), np.uint8)
        for colour, cover in text_layer({"text": line, "box": [0, 0, 256, 16]}, st, room.shape):
            room[cover >= 0.5] = nearest(np.array([[colour]], float), pal)[0, 0]
        cols = room.any(0).nonzero()[0]
        w = -(-(int(cols[-1]) + 1 - int(cols[0])) // 8) * 8
        pic = room[:, cols[0]:cols[0] + w]
        pic = np.pad(pic, ((0, 0), (0, w - pic.shape[1])))
        pictures.append(pic)
        attr = struct.unpack_from("<H", ncer, table + i * 8 + 2)[0]
        if line not in placed_at:
            block, x, count = b"", 0, 0
            while x < w:
                size = next(s for s in (32, 16, 8) if s <= w - x)
                part = pic[:, x:x + size]
                n = size // 4
                if used + n > len(g.tiles):
                    raise GfxError(f"{name}: out of tiles at line {i}")
                g.tiles[used:used + n] = part.reshape(2, 8, size // 8, 8).swapaxes(1, 2).reshape(n, 8, 8)
                shape, dim = {32: (1, 2), 16: (0, 1), 8: (2, 0)}[size]
                block += struct.pack("<HHH", shape << 14 | 0x2000, dim << 14 | (x - w // 2) & 0x1FF, used * 2 >> shift)
                used, x, count = used + n, x + size, count + 1
            placed_at[line] = len(objs), count
            objs += block
        at, count = placed_at[line]
        heads += struct.pack("<HHI", count, attr | 31, at)
    body = heads + objs
    body += bytes(-len(body) % 4)
    out = bytearray(ncer[:table] + body + ncer[end:])
    struct.pack_into("<I", out, a - 4, table - a + 8 + len(body))
    struct.pack_into("<I", out, 8, len(out))
    return {name + ".NCGR": g.save(), name + ".NCER": bytes(out)}, pictures, used


def try_redraw(job):
    """(picture, None) or (None, error)"""
    try:
        return redraw(*job), None
    except (GfxError, KeyError) as e:
        return None, str(e) if isinstance(e, GfxError) else "missing " + str(e)


def redraw_all(jobs):
    """try_redraw of every job, in order. A picture only depends on its recipe and the originals: WORKERS processes."""
    if len(jobs) < 4 * WORKERS:
        return [try_redraw(job) for job in jobs]
    with ProcessPoolExecutor(WORKERS) as pool:
        return list(pool.map(try_redraw, jobs, chunksize=4))


def build(names=None, only=None):
    """({file name: bytes}, {(group, screen): indices}, [errors])"""
    drawn, errors, sets, seen, jobs = {}, [], {}, {}, []
    for group, (defaults, screens) in groups(names).items():
        for screen, steps in screens.items():
            if only and screen not in only:
                continue
            if screen in seen:
                errors.append(f"{group} {screen}: also in {seen[screen]}")
                continue
            seen[screen] = group
            jobs.append((screen, steps, defaults))
    for (screen, _, _), (idx, error) in zip(jobs, redraw_all(jobs)):
        group = seen[screen]
        if error:
            errors.append(f"{group} {screen}: {error}")
            continue
        drawn[group, screen] = idx
        sets.setdefault((tiles_of(screen), "#" in screen or "!" in screen), {})[screen] = idx
    files = {}
    for (tiles, sheet), new in sets.items():
        try:
            files.update((store_sheet if sheet else store_screens)(tiles, new))
        except GfxError as e:
            errors.append(str(e))
    if not names or "credits" in names:
        doc = json.loads((GFX / "credits.json").read_text(encoding="utf-8"))
        try:
            files.update(store_lines(doc["cells"], doc)[0])
        except GfxError as e:
            errors.append(str(e))
    files = {k: v for k, v in files.items() if v != nitro.files()[k]}
    return files, drawn, errors


def picture(idx, tiles):
    pal = palette(tiles).copy()
    pal[0] = (0, 255, 0)
    return Image.fromarray(pal[idx].astype(np.uint8))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("group", nargs="*")
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--show", nargs="+", default=[])
    ap.add_argument("--grid", action="store_true")
    a = ap.parse_args()
    for s in a.show:
        im = picture(original(s), tiles_of(s))
        zoom = 4 if im.width <= 256 else 2
        im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
        if a.grid:
            d = ImageDraw.Draw(im)
            for v in range(0, im.width, 16 * zoom):
                d.line((v, 0, v, im.height), (255, 0, 0))
                d.text((v + 1, 0), str(v // zoom), (255, 0, 0), stroke_width=1, stroke_fill=(255, 255, 255))
            for v in range(0, im.height, 16 * zoom):
                d.line((0, v, im.width, v), (255, 0, 0))
                d.text((0, v + 1), str(v // zoom), (255, 0, 0), stroke_width=1, stroke_fill=(255, 255, 255))
        (OUT / "show").mkdir(parents=True, exist_ok=True)
        path = OUT / "show" / (s.replace("#", "_").replace("!", "_sheet") + ".png")
        im.save(path)
        print(path.relative_to(ROOT).as_posix(), original(s).shape[::-1])
    if a.show:
        return 0
    files, drawn, errors = build(None if a.all else a.group, a.only)
    for e in errors:
        print("ERROR", e)
    if not a.quiet and not a.all:
        for group in a.group:
            out, rows = OUT / group, []
            (out / "jp").mkdir(parents=True, exist_ok=True)
            for (g, s), idx in drawn.items():
                if g == group:
                    name = s.replace("#", "_").replace("!", "_sheet") + ".png"
                    en, jp = picture(idx, tiles_of(s)), picture(original(s), tiles_of(s))
                    en.save(out / name)
                    jp.save(out / "jp" / name)
                    rows.append((s, jp, en))
            if not rows:
                continue
            zoom = 2 if rows[0][1].width > 64 else 4
            w, h = max(r[1].width for r in rows) * zoom, max(r[1].height for r in rows) * zoom
            cols = max(1, 1100 // (2 * w + 12))
            per = max(1, 1500 // (h + 14)) * cols
            for page in range(0, len(rows), per):
                part = rows[page:page + per]
                sheet = Image.new("RGB", (cols * (2 * w + 12), -(-len(part) // cols) * (h + 14)), (40, 40, 40))
                d = ImageDraw.Draw(sheet)
                for i, (s, jp, en) in enumerate(part):
                    x, y = i % cols * (2 * w + 12), i // cols * (h + 14)
                    d.text((x, y), s, (255, 255, 0))
                    for k, im in enumerate((jp, en)):
                        sheet.paste(im.resize((im.width * zoom, im.height * zoom), Image.NEAREST), (x + k * (w + 4), y + 12))
                path = out / (f"sheet_{page // per + 1}.png" if len(rows) > per else "sheet.png")
                sheet.save(path)
                print(path.relative_to(ROOT).as_posix())
    print(f"{len(drawn)} pictures, {len(files)} files changed, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

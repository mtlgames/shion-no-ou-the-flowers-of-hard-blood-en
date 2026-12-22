"""QA tour runner for Shion no Ou (NDS): boots the ROM across all graphics, menus, chapters, stress saves,
banners, match flows, and credits, producing 2x-zoomed readable contact sheets for visual QA (qa_gate.py + vqa.py).

    python -X utf8 tools/tour.py                 English tour -> work/qa/tour/
    python -X utf8 tools/tour.py --jp            Japanese reference tour -> work/qa/tour_jp/
    python -X utf8 tools/tour.py SCENE ..        re-tour only named scenes (e.g. from qa_gate.py scope)
    python -X utf8 tools/tour.py --force         ignore skip markers and re-run selected scenes
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402
sys.path.append(str(Path(SKILL) / "scripts"))
import pool  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
EMU = str(Path(SKILL) / "scripts/emu.py")
SHEET = str(Path(SKILL) / "scripts/sheet.py")
ROM_EN = ROOT / "build/shion-no-ou_en.nds"
ROM_JP = ROOT / "rom/Shion no Ou - The Flowers of Hard Blood (Japan).nds"

TAPS_MATCH = "120 -" + ";6 a;54 -" * 7  # one more picks up a piece, and X doesn't open the menu then
TOP_CROP = "0,0,256,192"
BOT_CROP = "0,192,256,192"
# 2x zoom, 2 dual-screen tiles per sheet (1024x768): every 8px pixel glyph renders crisp at 16px
DUAL_2X = ["--zoom", "2", "--cols", "2", "--max", "2"]
# 2x zoom single-screen (top or bottom), 4 tiles per sheet (1024x768)
TOP_2X = ["--crop", TOP_CROP, "--zoom", "2", "--cols", "2", "--max", "4"]
BOT_2X = ["--crop", BOT_CROP, "--zoom", "2", "--cols", "2", "--max", "4"]


def single_scene(warp_scene, args, sheets, sav=None, extra_vars=None, extra_scripts=None, debugger=False, pick_frames=None):
    return {
        "kind": "single",
        "warp": warp_scene,
        "args": args,
        "sheets": sheets,
        "sav": sav,
        "vars": extra_vars or [],
        "scripts": extra_scripts or [],
        "debugger": debugger,
        "pick_frames": pick_frames,
    }


def multi_scene(subs, sheet_args):
    """Run several short warps and combine one shot from each into readable contact sheets."""
    return {"kind": "multi", "subs": subs, "sheet_args": sheet_args}


SCENES = {
    # --- Opening, publisher logo, silhouette cards, character cards, logo, title ---
    "opening_1": single_scene(
        None,
        ["--frames", "2720", "--shot-every", "40"],
        [("", DUAL_2X)],
        pick_frames=["f000160.png", "f000440.png", "f001360.png", "f001920.png", "f002680.png"],
    ),
    "opening_2": single_scene(
        None,
        ["--frames", "5700", "--shot-every", "40"],
        [("", DUAL_2X)],
        pick_frames=["f003200.png", "f003680.png", "f003920.png", "f005200.png", "f005640.png"],
    ),

    # --- Main menus, submenus, course select, gallery + opened CG (stress saves: empty, mid, max) ---
    "menus_empty": single_scene(
        "main_menu",
        ["--shot-every", "40", "--route-str",
         "150 -;8 down;40 -;8 down;40 -;8 down;40 -;8 up;40 -;8 up;40 -;8 up;40 -;8 a;80 -;8 a;120 -"],
        [("", ["--from", "120", "--changed", "0.06", *DUAL_2X])],
        sav="work/saves/stress_empty.dsv",
    ),
    "menus_mid": single_scene(
        "main_menu",
        ["--shot-every", "40", "--route-str", "150 -;8 a;120 -"],
        [("", ["--from", "160", "--changed", "0.06", *DUAL_2X])],
        sav="work/saves/stress_mid.dsv",
    ),
    "menus_max": single_scene(
        "main_menu",
        ["--shot-every", "40", "--route-str",
         "150 -;8 a;80 -;8 down;40 -;8 down;40 -;8 a;120 -;8 t32,40;40 -;8 t32,40;120 -"],
        [("", ["--from", "160", "--changed", "0.06", *DUAL_2X])],
        sav="work/saves/stress_max.dsv",
    ),

    # --- Story chapters 1..10, ransom notes (bg19/25), To Be Continued (next), letter (bg42) ---
    "ch01": single_scene(
        "story_ch1",
        ["--frames", "1200", "--mash", "25", "--mash-key", "a", "--shot-every", "60"],
        [("_box", ["--from", "120", "--changed", "0.05", *BOT_2X])],
        extra_vars=["FAST=1"],
    ),
    "ch02_ransom": single_scene(
        "story_ch2",
        ["--frames", "1400", "--mash", "30", "--mash-key", "a", "--shot-every", "60"],
        [("_box", ["--from", "120", "--changed", "0.05", *BOT_2X])],
        extra_vars=["FAST=1"],
    ),
    "ch03_ransom2": single_scene(
        "story_ch3",
        ["--frames", "1400", "--mash", "30", "--mash-key", "a", "--shot-every", "60"],
        [("_box", ["--from", "120", "--changed", "0.05", *BOT_2X])],
        extra_vars=["FAST=1"],
    ),
    "ch04_05": multi_scene(
        [("ch04_card", "story_ch4", ["--frames", "260", "--shot-every", "40"], None, ["FAST=1"], [], False, "f000200.png"),
         ("ch04_dlg", "story_ch4", ["--frames", "600", "--mash", "30", "--mash-key", "a", "--shot-every", "100"], None, ["FAST=1"], [], False, "f000500.png"),
         ("ch05_card", "story_ch5", ["--frames", "260", "--shot-every", "40"], None, ["FAST=1"], [], False, "f000200.png"),
         ("ch05_sketch", "story_ch5", ["--frames", "800", "--mash", "20", "--mash-key", "a", "--shot-every", "80"], None, ["FAST=1"], [], False, "f000640.png")],
        DUAL_2X,
    ),
    "ch06_09": multi_scene(
        [("ch06_card", "story_ch6", ["--frames", "260", "--shot-every", "40"], None, ["FAST=1"], [], False, "f000200.png"),
         ("ch07_card", "story_ch7", ["--frames", "260", "--shot-every", "40"], None, ["FAST=1"], [], False, "f000200.png"),
         ("ch08_card", "story_ch8", ["--frames", "260", "--shot-every", "40"], None, ["FAST=1"], [], False, "f000200.png"),
         ("ch09_card", "story_ch9", ["--frames", "260", "--shot-every", "40"], None, ["FAST=1"], [], False, "f000200.png")],
        DUAL_2X,
    ),
    "ch10_next": multi_scene(
        [("ch10_card", "story_ch10", ["--frames", "260", "--shot-every", "40"], None, ["FAST=1"], [], False, "f000200.png"),
         ("ch10_dlg", "story_ch10", ["--frames", "650", "--mash", "30", "--mash-key", "a", "--shot-every", "100"], None, ["FAST=1"], [], False, "f000600.png"),
         ("ch10_match", "story_ch10_match", ["--frames", "300", "--shot-every", "60"], None, ["FAST=1"], [], False, "f000240.png"),
         ("next_card", "story_ch1", ["--frames", "900", "--mash", "25", "--mash-key", "a", "--shot-every", "20"], None, ["CASE=5", "FAST=1"], [], False, "f000700.png")],
        DUAL_2X,
    ),
    "story_letter": single_scene(
        "story_ch1",
        ["--frames", "4800", "--mash", "16", "--mash-key", "a", "--shot-every", "80"],
        [("_box", ["--from", "3400", "--changed", "0.05", *BOT_2X])],
        extra_vars=["CASE=40", "FAST=1"],
    ),

    # --- Full credits roll (all 77 cells of stuff.NCER, 2x zoomed top screen) ---
    "credits_1": single_scene(
        "credits",
        ["--frames", "1100", "--shot-every", "180"],
        [("", ["--from", "200", "--changed", "0.03", *TOP_2X])],
        extra_vars=["CREDITS_Y=-90"],
    ),
    "credits_2": single_scene(
        "credits",
        ["--frames", "1100", "--shot-every", "180"],
        [("", ["--from", "200", "--changed", "0.03", *TOP_2X])],
        extra_vars=["CREDITS_Y=0x460"],
    ),
    "credits_3": single_scene(
        "credits",
        ["--frames", "1100", "--shot-every", "180"],
        [("", ["--from", "200", "--changed", "0.03", *TOP_2X])],
        extra_vars=["CREDITS_Y=0x8E0"],
    ),

    # --- Tutorial menu, rules, kkachi (Piece Values) ---
    "tutorial_menu": single_scene(
        "tutorial_menu",
        ["--frames", "360", "--shot-every", "120"],
        [("", ["--from", "200", "--changed", "0.03", *DUAL_2X])],
    ),
    "tutorial_done": single_scene(  # every lesson finished: the game greys the labels in place
        "tutorial_menu",
        ["--frames", "360", "--shot-every", "120"],
        [("", ["--from", "200", "--changed", "0.03", *DUAL_2X])],
        sav="work/saves/stress_max.dsv",
    ),
    "tutorial_rule": single_scene(
        "tutorial_rule",
        ["--frames", "1080", "--mash", "40", "--mash-key", "a", "--shot-every", "100"],
        [("_box", ["--from", "160", "--changed", "0.05", *TOP_2X])],
        extra_vars=["LESSON=1", "FAST=1"],
    ),
    "tutorial_kkachi": single_scene(
        "tutorial_practice",
        ["--frames", "900", "--mash", "40", "--mash-key", "a", "--shot-every", "80"],
        [("", ["--from", "160", "--changed", "0.06", *DUAL_2X])],
        extra_vars=["LESSON=13", "FAST=1"],
    ),

    # --- Shogi problems (Easy & Hard, stress max 100% vs empty 0%, description & solution) ---
    "problems_max": single_scene(
        "problems_beg",
        ["--shot-every", "40", "--route-str",
         "150 -;8 a;120 -;8 a;120 -;8 a;120 -;8 x;80 -"],
        [("", ["--from", "120", "--changed", "0.06", *DUAL_2X])],
        sav="work/saves/stress_max.dsv",
    ),
    "problems_sol": single_scene(
        "problems_beg",
        ["--shot-every", "100", "--route-str",
         TAPS_MATCH + ";120 -;8 x;50 -;8 t127,123;40 -;8 t127,123;80 -;8 a;1400 -"],
        [("_box", ["--from", "1100", "--changed", "0.04", *TOP_2X])],
        extra_scripts=["tools/debug/solution.lua"],
        debugger=True,
    ),
    "problems_adv": single_scene(
        "problems_adv",
        ["--shot-every", "50", "--route-str", "150 -;8 a;120 -;8 a;120 -"],
        [("", ["--from", "120", "--changed", "0.06", *DUAL_2X])],
        sav="work/saves/stress_max.dsv",
    ),

    # --- VS Mode menus, handicaps (mentu), records (seiseki stress max 99 vs empty 0) ---
    "vs_menus_max": single_scene(
        "vs_select",
        ["--shot-every", "30", "--route-str",
         "150 -;8 t32,64;50 -;8 t96,64;80 -;"
         "8 t224,52;30 -;8 t224,52;30 -;8 t224,52;30 -;8 t224,52;30 -;8 t224,52;30 -;"
         "8 t224,52;30 -;8 t224,52;30 -;8 t224,52;30 -;8 t224,52;30 -;8 t224,52;30 -;"
         "8 t224,108;30 -;8 t224,108;50 -"],
        [("", ["--from", "130", "--changed", "0.06", *DUAL_2X]),
         ("_handicaps", ["--from", "280", "--crop", "176,216,80,116", "--zoom", "2", "--changed", "0.01", "--cols", "4", "--max", "12"])],
        sav="work/saves/stress_max.dsv",
    ),
    "vs_menus_empty": single_scene(
        "vs_select",
        ["--shot-every", "50", "--route-str", "160 -;8 t32,64;80 -;8 t96,64;80 -"],
        [("", ["--from", "140", "--changed", "0.06", *DUAL_2X])],
        sav="work/saves/stress_empty.dsv",
    ),

    # --- All 8 player stat cards (player0..7) ---
    "player_cards_1": multi_scene(
        [(f"p{i}", "player_card", ["--frames", "240", "--shot-every", "60"], None, [f"CHARA={i}"], [], False, "f000180.png")
         for i in range(1, 5)],
        TOP_2X,
    ),
    "player_cards_2": multi_scene(
        [(f"p{i}", "player_card", ["--frames", "240", "--shot-every", "60"], None, [f"CHARA={i}"], [], False, "f000180.png")
         for i in range(5, 9)],
        TOP_2X,
    ),

    # --- Playable match: furigoma, board (ban a-i), Hint (hintnow+sketch_hint), X menu, Strength, Resign ---
    "match_play": single_scene(
        "vs_select",
        ["--shot-every", "40", "--route-str",
         "150 -;8 t32,64;50 -;8 t96,64;60 -;8 t128,180;30 -;8 t128,180;260 -;8 a;260 -;"
         "8 t96,128;30 -;8 t96,128;60 -;8 b;60 -;"
         "8 y;260 -;8 a;60 -;"
         "8 x;60 -;8 t128,100;30 -;8 t128,100;60 -;8 t128,100;30 -;8 t128,100;60 -;"
         "8 x;60 -;8 t128,28;30 -;8 t128,28;60 -;8 t128,84;30 -;8 t128,84;180 -;8 a;120 -"],
        [("", ["--from", "440", "--changed", "0.06", *DUAL_2X])],
    ),

    # --- Chapter 4's match, opened with Story > Continue: hint, a drop (S*7a), the promotion prompt ---
    # The save: save.py work/saves/base.dsv work/saves/story_ch04.dsv --story-case 11 --text-speed 2
    "match_promo": single_scene(
        "main_menu",
        ["--shot-every", "60", "--route-str",
         "200 -;8 a;160 -;8 a;220 -" + ";6 a;114 -" * 12 + ";6 a;60 -" + ";6 a;114 -" * 10 + ";6 a;60 -;6 a;200 -;"
         "6 y;200 -;6 b;90 -;6 t246,163;60 -;6 t87,14;400 -;6 y;100 -;6 t147,14;60 -;6 t106,14;210 -"],
        [("", ["--from", "3900", "--changed", "0.04", *DUAL_2X])],
        sav="work/saves/story_ch04.dsv",
    ),
    "next_buttons": single_scene(
        "story_ch1",
        ["--shot-every", "60", "--route-str", "60 -" + ";6 a;19 -" * 14 + ";330 -;6 down;60 -"],
        [("", ["--from", "600", "--changed", "0.01", *DUAL_2X])],
        extra_vars=["CASE=5", "FAST=1"],
    ),

    # --- Watched AI match: move list + Game Record (kifubg, kifudata, kifutext, koma#48/49/50) ---
    "match_watch_kifu": single_scene(
        "vs_select",
        ["--shot-every", "90", "--route-str",
         "150 -;8 t32,64;50 -;8 t96,64;60 -;8 t30,180;30 -;8 t30,180;260 -;8 a;3200 -;"
         "8 x;80 -;8 t126,132;30 -;8 t126,132;120 -;8 l;60 -;8 l;60 -"],
        [("", ["--from", "3400", "--changed", "0.03", *DUAL_2X])],
    ),

    # --- All 6 match banners (animf0..5: Game Start!, Check!, Resigns, Checkmate!, Repetition, Impasse) ---
    "banners_animf": multi_scene(
        [(f"animf{i}", "vs_select",
          ["--shot-every", "4", "--route-str", "150 -;8 t32,64;50 -;8 t96,64;60 -;8 t30,180;30 -;8 a;260 -;8 a;160 -"],
          None, [f"BANNER={i}"], [], True, "BEST_BANNER")
         for i in range(6)],
        BOT_2X,
    ),

    # --- Options screen (option, option2, optcur#1..16, #19 Yes/No) & broken save error ---
    "options_save": single_scene(
        "option",
        ["--shot-every", "40", "--route-str",
         "180 -;8 t118,22;25 -;8 t118,22;35 -;8 t118,54;25 -;8 t118,54;35 -;"
         "8 t214,146;25 -;8 t214,146;35 -;8 t52,174;30 -;8 t52,174;90 -"],
        [("", ["--from", "150", "--changed", "0.04", *DUAL_2X])],
    ),
    "save_error": single_scene(
        None,
        ["--frames", "200", "--shot-every", "25"],
        [("", ["--from", "125", "--changed", "0.05", *BOT_2X])],
        sav="work/saves/broken.dsv",
    ),
}


def pick_banner_frame(raw_dir: Path):
    """Find the frame right after BANNER logged where the banner slides across center of bottom screen."""
    log = raw_dir / "log.txt"
    start = 320
    if log.exists():
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("BANNER "):
                parts = line.split()
                if "frame" in parts:
                    start = int(parts[parts.index("frame") + 1]) + 22
                    break
    frames = sorted(p for p in raw_dir.glob("f*.png") if p.stem[1:].isdigit())
    if not frames:
        return None
    return min(frames, key=lambda p: abs(int(p.stem[1:]) - start))


def run_emu(rom: Path, out: Path, warp, args, sav, extra_vars, extra_scripts, debugger):
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True, exist_ok=True)
    cmd = [*PY, EMU, str(rom), "--out", str(out)]
    if debugger:
        cmd.append("--debugger")
    if sav:
        cmd += ["--sav", str(ROOT / sav)]
    if warp:
        cmd += ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{warp}'"]
    for sc in extra_scripts:
        cmd += ["--script", sc]
    for v in extra_vars:
        cmd += ["--var", v]
    cmd += args
    return pool.run_cmd(cmd, out / "emu.log", timeout=240)


def make_sheet(src, out_png: Path, sheet_args):
    for old in out_png.parent.glob(f"{out_png.stem}*.png"):
        tail = old.stem[len(out_png.stem):]
        if tail == "" or (tail.startswith("_") and tail[1:].isdigit()):
            old.unlink(missing_ok=True)
    srcs = [str(s) for s in src] if isinstance(src, list) else [str(src)]
    cmd = [*PY, SHEET, *srcs, *sheet_args, "--out", str(out_png)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print(f"sheet.py failed for {out_png.name}: {r.stdout}\n{r.stderr}")
    return r.returncode


def tour_key(rom: Path, name: str):
    h = hashlib.sha256()
    h.update(str(rom.stat().st_size).encode())
    h.update(str(int(rom.stat().st_mtime)).encode())
    h.update((ROOT / "tools/tour.py").read_bytes())
    h.update((ROOT / "tools/debug/warp.lua").read_bytes())
    h.update(name.encode())
    return h.hexdigest()


def run_tour(names, jp=False, force=False, workers=None):
    rom = ROM_JP if jp else ROM_EN
    if not rom.exists():
        sys.exit(f"ROM not found: {rom}")
    out_sheets = ROOT / ("work/qa/tour_jp" if jp else "work/qa/tour")
    out_raw = ROOT / ("work/qa/tour_jp_raw" if jp else "work/qa/tour_raw")
    out_sheets.mkdir(parents=True, exist_ok=True)
    out_raw.mkdir(parents=True, exist_ok=True)

    broken = ROOT / "work/saves/broken.dsv"
    if not broken.exists():
        import struct
        eeprom = bytes(0x1E8) + struct.pack("<II", 0x12345678, 1) + bytes(0x10)
        footer = (b"|<--Snip above here to create a raw sav by excluding this DeSmuME savedata footer:"
                  + struct.pack("<6I", 1, len(eeprom), 1, 1, len(eeprom), 0) + b"|-DESMUME SAVE-|")
        broken.write_bytes(eeprom + footer)

    def job(name):
        spec = SCENES[name]
        raw = out_raw / name
        if spec["kind"] == "single":
            rc = run_emu(rom, raw, spec["warp"], spec["args"], spec["sav"],
                         spec["vars"], spec["scripts"], spec["debugger"])
            if rc != 0:
                return rc
            src = [raw / f for f in spec["pick_frames"]] if spec.get("pick_frames") else raw
            for suffix, sargs in spec["sheets"]:
                rc = make_sheet(src, out_sheets / f"{name}{suffix}.png", sargs)
                if rc != 0:
                    return rc
            return 0
        else:
            picked = []
            for sub_name, warp, args, sav, evars, escripts, dbg, frame_pick in spec["subs"]:
                sub_raw = raw / sub_name
                rc = run_emu(rom, sub_raw, warp, args, sav, evars, escripts, dbg)
                if rc != 0:
                    return rc
                if frame_pick == "BEST_BANNER":
                    f = pick_banner_frame(sub_raw)
                else:
                    f = sub_raw / frame_pick
                    if not f.exists():
                        frames = sorted(p for p in sub_raw.glob("f*.png") if p.stem[1:].isdigit())
                        f = frames[-1] if frames else None
                if not f or not f.exists():
                    print(f"{name}/{sub_name}: no shot found")
                    return 1
                picked.append(f)
            return make_sheet(picked, out_sheets / f"{name}.png", spec["sheet_args"])

    results = pool.run_pool(
        names, job, workers=workers or 6,
        key=None if force else (lambda n: tour_key(rom, n)),
        marker=lambda n: out_raw / n / "done",
    )
    failed = [n for n, s in results.items() if s.startswith("FAIL")]
    tag = "JP" if jp else "EN"
    print(f"{tag} tour: {sum(s == 'ok' for s in results.values())} ok, "
          f"{sum(s == 'skipped' for s in results.values())} skipped, {len(failed)} failed")
    if failed:
        print("FAILED:", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*", help="scene names to run (default: all)")
    ap.add_argument("--jp", action="store_true", help="run on original Japanese ROM into work/qa/tour_jp/")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    unknown = [s for s in a.scenes if s not in SCENES]
    if unknown:
        sys.exit(f"unknown scenes: {unknown}\nvalid: {sorted(SCENES)}")
    sys.exit(run_tour(a.scenes or sorted(SCENES), jp=a.jp, force=a.force, workers=a.workers))

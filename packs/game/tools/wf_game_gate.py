#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wf_game_gate.py — wfk game profile 门禁脚本（Godot 4 headless + 真机试玩录像）。

被 `workflow.toml` 的 gate 步骤调用：
    {py} tools/wf_game_gate.py project-check
    {py} tools/wf_game_gate.py logic-test --script res://tests/test_runner.gd
    {py} tools/wf_game_gate.py playtest --out out/playtest --frames 45 --width 960 --height 540

约定：
* exit 0 = 通过，exit 1 = 失败；若设置了 $WFK_VERDICT 写 {ok,message,metrics}（wfk 记 verdict=）。
* 产物写 `out/`（gitignore 已含）——门禁要求工作区干净。
* Godot 退出码不可信（脚本 Parse Error 仍 exit 0）——**输出解析才是判据**。

Godot 可执行查找：$GODOT_BIN → <项目>/.wf/godot_bin.txt → E:/Godot/Godot_v*_console.exe → PATH。
"""
from __future__ import annotations

import argparse
import glob as _glob
import json
import os
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def find_godot() -> str | None:
    env = (os.environ.get("GODOT_BIN") or "").strip()
    cands: list[str] = []
    if env:
        cands.append(env)
    pin = ROOT / ".wf" / "godot_bin.txt"
    if pin.is_file():
        cands.append(pin.read_text(encoding="utf-8").strip())
    cands += sorted(_glob.glob("E:/Godot/Godot_v*_console.exe"))
    cands += sorted(_glob.glob("E:/Godot/Godot_v*.exe"))
    for name in ("godot", "godot4"):
        w = _which(name)
        if w:
            cands.append(w)
    for c in cands:
        if c and Path(c).is_file():
            return c
    return None


def _which(name: str) -> str | None:
    import shutil
    return shutil.which(name)


def emit(ok: bool, message: str, metrics: dict | None = None) -> int:
    vp = (os.environ.get("WFK_VERDICT") or "").strip()
    if vp:
        try:
            Path(vp).write_text(json.dumps(
                {"ok": bool(ok), "message": message, "metrics": metrics or {}},
                ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            print(f"[warn] verdict 写入失败：{exc}")
    print(("PASS" if ok else "FAIL") + " — " + message)
    for k, v in (metrics or {}).items():
        print(f"  {k} = {v}")
    return 0 if ok else 1


ERR_PAT = re.compile(r"^(SCRIPT ERROR:|ERROR:|Parse Error|Failed to load|Failed loading)", re.M)


def _run_godot(gd: str, args: list[str], timeout: int) -> tuple[int, str, float]:
    t0 = time.time()
    try:
        r = subprocess.run([gd, *args], cwd=str(ROOT), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        rc, out = r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired as e:
        rc = -1
        out = ((e.stdout or "") + (e.stderr or "")) if isinstance(e.stdout, str) else ""
        out += f"\n[wf_game_gate] 超时（>{timeout}s）"
    return rc, out, time.time() - t0


def _err_lines(out: str) -> list[str]:
    bad = []
    for line in out.splitlines():
        s = line.strip()
        if ERR_PAT.match(s):
            bad.append(s[:200])
    return bad


# ── 媒体（真机试玩录像）────────────────────────────────────────────────────

def _tool(name: str) -> str:
    import shutil
    env = os.environ.get(name.upper())
    if env and Path(env).is_file():
        return env
    w = shutil.which(name)
    if w:
        return w
    for pat in (f"D:/Hermes/tools/ffmpeg-*/bin/{name}.exe",):
        hits = sorted(_glob.glob(pat))
        if hits:
            return hits[-1]
    return name


def _probe(video: Path) -> dict | None:
    r = subprocess.run([_tool("ffprobe"), "-v", "error", "-print_format", "json",
                        "-show_format", "-show_streams", str(video)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except Exception:  # noqa: BLE001
        return None


def _frame_rgb(video: Path, t: float, w: int = 64, h: int = 36) -> bytes:
    r = subprocess.run([_tool("ffmpeg"), "-v", "error", "-ss", f"{t:.3f}", "-i", str(video),
                        "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True)
    return r.stdout or b""


def _stats(buf: bytes) -> tuple[float, float]:
    n = len(buf) // 3
    if n <= 0:
        return (-1.0, -1.0)
    vals = [0.299 * buf[i * 3] + 0.587 * buf[i * 3 + 1] + 0.114 * buf[i * 3 + 2] for i in range(n)]
    mean = sum(vals) / n
    var = sum((v - mean) ** 2 for v in vals) / n
    return mean, var ** 0.5


def _motion(a: bytes, b: bytes) -> float:
    """两帧（同尺寸 rgb24）平均绝对差 0-255。"""
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    return sum(abs(a[i] - b[i]) for i in range(n)) / n


# ── 子命令 ──────────────────────────────────────────────────────────────────

def cmd_version(_args) -> int:
    gd = find_godot()
    if not gd:
        print("godot missing")
        return 1
    try:
        r = subprocess.run([gd, "--version"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
        print("godot " + (r.stdout or r.stderr or "").strip())
    except Exception:  # noqa: BLE001
        print("godot (version error)")
    return 0


def cmd_project_check(args) -> int:
    """加载工程并跑几帧：Godot 的退出码不可信（Parse Error 也 exit 0）→ 解析输出。"""
    gd = find_godot()
    if not gd:
        return emit(False, "找不到 Godot（设 GODOT_BIN 或写 .wf/godot_bin.txt）")
    print(f"$ {gd} --headless --path . --quit-after {args.frames}")
    rc, out, dur = _run_godot(gd, ["--headless", "--path", ".", "--quit-after", str(args.frames)],
                              args.timeout)
    tail = "\n".join(out.strip().splitlines()[-15:])
    print(tail)
    errs = _err_lines(out)
    ok = rc == 0 and not errs
    for e in errs[:10]:
        print("  ERR:", e)
    return emit(ok, f"project-check rc={rc} errors={len(errs)}",
                {"rc": rc, "errors": len(errs), "dur_s": round(dur, 1)})


def cmd_logic_test(args) -> int:
    """headless 跑逻辑测试脚本：rc=0 且输出必须有 TEST 行（防空跑假绿）。"""
    gd = find_godot()
    if not gd:
        return emit(False, "找不到 Godot（设 GODOT_BIN 或写 .wf/godot_bin.txt）")
    script = args.script
    print(f"$ {gd} --headless --path . -s {script}")
    rc, out, dur = _run_godot(gd, ["--headless", "--path", ".", "-s", script], args.timeout)
    print("\n".join(out.strip().splitlines()[-25:]))
    errs = _err_lines(out)
    test_lines = [l for l in out.splitlines() if l.strip().startswith("TEST")]
    m = re.search(r"(\d+)\s*passed", out)
    passed = int(m.group(1)) if m else len([l for l in test_lines if "ok=true" in l])
    failed = len([l for l in test_lines if "ok=false" in l or " FAIL" in l])
    ok = rc == 0 and not errs and len(test_lines) > 0 and failed == 0
    metrics = {"rc": rc, "test_lines": len(test_lines), "passed": passed,
               "failed": failed, "errors": len(errs), "dur_s": round(dur, 1)}
    return emit(ok, f"logic-test rc={rc} lines={len(test_lines)} passed={passed}", metrics)


def cmd_playtest(args) -> int:
    """真机（窗口）跑 N 帧并录成 AVI：证明「画面真的渲染出来了且在动」。"""
    gd = find_godot()
    if not gd:
        return emit(False, "找不到 Godot（设 GODOT_BIN 或写 .wf/godot_bin.txt）")
    outdir = Path(args.out)
    if not outdir.is_absolute():
        outdir = ROOT / outdir
    outdir.mkdir(parents=True, exist_ok=True)
    avi = outdir / "cap.avi"
    if avi.exists():
        try:
            avi.unlink()
        except OSError:
            pass
    cmd = [gd, "--rendering-driver", args.renderer, "--audio-driver", "Dummy",
           "--resolution", f"{args.width}x{args.height}", "--position", "0,0",
           "--path", ".", "--write-movie", str(avi), "--fixed-fps", str(args.fps),
           "--quit-after", str(args.frames)]
    print("$ " + " ".join(cmd))
    rc, out, dur = _run_godot(gd, cmd[1:], args.timeout)
    print("\n".join(out.strip().splitlines()[-12:]))
    errs = _err_lines(out)
    if rc != 0 or errs or not avi.is_file() or avi.stat().st_size < 4096:
        return emit(False, f"playtest 录像失败 rc={rc} errors={len(errs)} file={avi.is_file()}",
                    {"rc": rc, "errors": len(errs), "dur_s": round(dur, 1)})
    info = _probe(avi)
    if not info:
        return emit(False, "录出的 AVI 无法解析")
    fmt = info.get("format") or {}
    streams = info.get("streams") or []
    vs = [s for s in streams if s.get("codec_type") == "video"]
    duration = float(fmt.get("duration") or 0)
    width = int(vs[0].get("width") or 0) if vs else 0
    height = int(vs[0].get("height") or 0) if vs else 0
    metrics = {"rc": rc, "bytes": avi.stat().st_size, "duration_s": round(duration, 2),
               "width": width, "height": height, "dur_s": round(dur, 1)}
    problems: list[str] = []
    exp_dur = args.frames / args.fps
    if abs(duration - exp_dur) > max(0.25, exp_dur * 0.15):
        problems.append(f"录像时长 {duration:.2f}s 偏离预期 {exp_dur:.2f}s")
    if width != args.width or height != args.height:
        problems.append(f"录像分辨率 {width}x{height} != {args.width}x{args.height}")
    t_a, t_b = duration * 0.1, duration * 0.8
    fa, fb = _frame_rgb(avi, t_a), _frame_rgb(avi, t_b)
    ma, sa = _stats(fa)
    mb, sb = _stats(fb)
    motion = _motion(fa, fb)
    metrics.update({"luma_first": round(ma, 1), "std_first": round(sa, 1),
                    "luma_late": round(mb, 1), "std_late": round(sb, 1),
                    "motion": round(motion, 2)})
    if ma < args.min_mean or mb < args.min_mean:
        problems.append(f"采样帧太暗（{ma:.1f}/{mb:.1f} < {args.min_mean}）——疑似黑帧")
    if sa < args.min_std or sb < args.min_std:
        problems.append(f"采样帧太平（std {sa:.1f}/{sb:.1f} < {args.min_std}）")
    if motion < args.min_motion:
        problems.append(f"画面几乎不动（motion {motion:.2f} < {args.min_motion}）——试玩录像可能是静止帧")
    for p in problems:
        print("  FAIL-playtest:", p)
    return emit(not problems, f"playtest frames={args.frames} motion={motion:.2f}", metrics)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="wf_game_gate.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("version").set_defaults(fn=cmd_version)

    p = sub.add_parser("project-check")
    p.add_argument("--frames", type=int, default=5)
    p.add_argument("--timeout", type=int, default=180)
    p.set_defaults(fn=cmd_project_check)

    p = sub.add_parser("logic-test")
    p.add_argument("--script", default="res://tests/test_runner.gd")
    p.add_argument("--timeout", type=int, default=180)
    p.set_defaults(fn=cmd_logic_test)

    p = sub.add_parser("playtest")
    p.add_argument("--out", default="out/playtest")
    p.add_argument("--frames", type=int, default=45)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--height", type=int, default=540)
    p.add_argument("--renderer", default="opengl3")
    p.add_argument("--timeout", type=int, default=240)
    p.add_argument("--min-mean", type=float, default=8.0)
    p.add_argument("--min-std", type=float, default=2.0)
    p.add_argument("--min-motion", type=float, default=0.2)
    p.set_defaults(fn=cmd_playtest)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())

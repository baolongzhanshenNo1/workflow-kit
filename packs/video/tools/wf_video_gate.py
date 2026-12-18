#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wf_video_gate.py — wfk video profile 门禁脚本（HyperFrames + ffprobe/ffmpeg）。

被 `workflow.toml` 的 gate 步骤调用：
    {py} tools/wf_video_gate.py check
    {py} tools/wf_video_gate.py lint
    {py} tools/wf_video_gate.py render --out out/film.mp4 --quality draft
    {py} tools/wf_video_gate.py verify --file out/film.mp4
    {py} tools/wf_video_gate.py frames --file out/film.mp4 --out out/frames --count 6

约定：
* exit 0 = 通过，exit 1 = 失败（wfk 的 gate 还认退出码）。
* 若环境变量 `WFK_VERDICT` 存在：把 {ok, message, metrics} 写成 JSON——wfk 会把它记进
  证据行（verdict= 指针）。`ok: false` 能一票否决「脚本退出 0 但其实没达标」的假绿。
* 所有产物写 `out/`（wfk init 已把 out/ 放进 .gitignore）——工作区保持干净，门禁才肯跑。

HyperFrames CLI 查找顺序：$HYPERFRAMES_CLI → <项目>/.wf/hf_cli.txt → 常见安装位置 → PATH。
ffmpeg/ffprobe 查找：$FFMPEG/$FFPROBE → PATH → D:/Hermes/tools/ffmpeg-*/bin。
"""
from __future__ import annotations

import argparse
import glob as _glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# ── 工具定位 ────────────────────────────────────────────────────────────────

def find_hf_cli() -> list[str] | None:
    """返回可执行的命令前缀（如 ["node", ".../plugin-cli.mjs"]）。找不到返回 None。"""
    env = (os.environ.get("HYPERFRAMES_CLI") or "").strip()
    cands: list[str] = []
    if env:
        cands.extend(shlex.split(env) if (" " in env and not Path(env).exists()) else [env])
    pin = ROOT / ".wf" / "hf_cli.txt"
    if pin.is_file():
        cands.append(pin.read_text(encoding="utf-8").strip())
    cands += [
        "E:/Tools/code-animation/skills/hyperframes/scripts/plugin-cli.mjs",
        "E:/Tools/code-animation/hyperframes/node_modules/.bin/hyperframes.mjs",
    ]
    w = shutil.which("hyperframes")
    if w:
        cands.append(w)
    for c in cands:
        if not c:
            continue
        p = Path(c)
        if p.suffix.lower() in (".mjs", ".js", ".cjs"):
            if p.is_file():
                return ["node", str(p)]
        elif p.is_file() or w == c:
            return [c]
    return None


def _tool(name: str) -> str:
    env = os.environ.get(name.upper())
    if env and Path(env).is_file():
        return env
    w = shutil.which(name)
    if w:
        return w
    pats = [
        f"D:/Hermes/tools/ffmpeg-*/bin/{name}.exe",
        f"C:/Program Files/ffmpeg/bin/{name}.exe",
    ]
    for pat in pats:
        hits = sorted(_glob.glob(pat))
        if hits:
            return hits[-1]
    return name


def _hr(title: str) -> None:
    print(f"── {title} " + "─" * max(0, 60 - len(title)))


def emit(ok: bool, message: str, metrics: dict | None = None) -> int:
    """写 verdict（若 $WFK_VERDICT 存在）+ 打印摘要 + 返回退出码。"""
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


# ── 媒体工具（纯标准库解析）────────────────────────────────────────────────

def _extract_json(text: str):
    lines = text.splitlines()
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].strip() == "{":
            try:
                return json.loads("\n".join(lines[i:]))
            except Exception:  # noqa: BLE001
                continue
    a, b = text.find("{"), text.rfind("}")
    if a >= 0 and b > a:
        try:
            return json.loads(text[a:b + 1])
        except Exception:  # noqa: BLE001
            return None
    return None


def probe(video: Path) -> dict | None:
    r = subprocess.run(
        [_tool("ffprobe"), "-v", "error", "-print_format", "json",
         "-show_format", "-show_streams", str(video)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except Exception:  # noqa: BLE001
        return None


def _fps_of(s: str) -> float:
    if not s:
        return 0.0
    if "/" in s:
        a, b = s.split("/", 1)
        try:
            return float(a) / float(b) if float(b) else 0.0
        except ValueError:
            return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def frame_rgb(video: Path, t: float, w: int = 64, h: int = 36) -> bytes:
    """抽取 t 秒处一帧 → 缩放成 w×h 的 raw rgb24 字节。失败返回 b''。"""
    r = subprocess.run(
        [_tool("ffmpeg"), "-v", "error", "-ss", f"{t:.3f}", "-i", str(video),
         "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-"],
        capture_output=True)
    return r.stdout or b""


def rgb_stats(buf: bytes) -> tuple[float, float]:
    """返回 (平均亮度 0-255, 亮度标准差)。"""
    n = len(buf) // 3
    if n <= 0:
        return (-1.0, -1.0)
    vals = [0.299 * buf[i * 3] + 0.587 * buf[i * 3 + 1] + 0.114 * buf[i * 3 + 2]
            for i in range(n)]
    mean = sum(vals) / n
    var = sum((v - mean) ** 2 for v in vals) / n
    return mean, var ** 0.5


def black_segments(video: Path, pix_th: float = 0.10, d: float = 0.2) -> list[tuple[float, float]]:
    r = subprocess.run(
        [_tool("ffmpeg"), "-hide_banner", "-nostats", "-i", str(video),
         "-vf", f"blackdetect=d={d}:pix_th={pix_th}", "-an", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = []
    for m in re.finditer(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)",
                         r.stderr or ""):
        out.append((float(m.group(1)), float(m.group(2))))
    return out


# ── 子命令 ──────────────────────────────────────────────────────────────────

def cmd_version(_args) -> int:
    """给 [gate] env_fingerprint 用：一行工具链版本。"""
    cli = find_hf_cli()
    hf = "missing"
    if cli:
        try:
            r = subprocess.run([*cli, "--version"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=30)
            hf = (r.stdout or r.stderr or "").strip().splitlines()[-1] if (r.stdout or r.stderr) else "?"
        except Exception:  # noqa: BLE001
            hf = "error"
    ff = subprocess.run([_tool("ffmpeg"), "-version"], capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    ffv = (ff.stdout or "").splitlines()[0] if ff.stdout else "missing"
    print(f"hyperframes {hf} | {ffv}")
    return 0


def cmd_lint(_args) -> int:
    """静态合同扫描（不启浏览器）：确定性、最快的一层。"""
    _hr("video lint: HyperFrames contract (static)")
    files = sorted(ROOT.glob("index.html")) + sorted(ROOT.glob("compositions/**/*.html"))
    if not files:
        return emit(False, "找不到 index.html（video profile 工程根必须有根合成 index.html）")
    banned = [
        (r"\bDate\.now\s*\(", "Date.now() 破坏确定性——用时间线参数"),
        (r"\bMath\.random\s*\(\s*\)", "未播种 Math.random()——用固定种子或写死值"),
        (r"setInterval\s*\(", "setInterval 定时器——改由 timeline 驱动"),
        (r"\bsetTimeout\s*\(", "setTimeout 定时器——改由 timeline 驱动"),
        (r"repeat\s*:\s*-1", "repeat:-1 无限循环"),
    ]
    problems: list[str] = []
    has_timeline = False
    n_clips = 0
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            problems.append(f"{f}: 读取失败 {exc}")
            continue
        rel = f.relative_to(ROOT).as_posix()
        for pat, why in banned:
            if re.search(pat, text):
                problems.append(f"{rel}: 命中禁用模式 {pat!r} —— {why}")
        if "window.__timelines" in text:
            has_timeline = True
        n_clips += len(re.findall(r'class="[^"]*\bclip\b', text))
        # 每个 clip 都应带 data-start 与 data-duration（粗查：数 class=clip 与 data-duration 的数量）
        if f.name == "index.html" and "data-duration" not in text:
            problems.append(f"{rel}: 根合成缺 data-duration（成片长度）")
    if not has_timeline:
        problems.append("没有任何合成注册 window.__timelines[...]（timeline 契约缺失）")
    if n_clips == 0:
        problems.append("没有任何 class=\"clip\" 限时元素")
    status = "FAIL" if problems else "PASS"
    print(f"  files={len(files)} clips={n_clips} timeline={'yes' if has_timeline else 'no'}")
    for p in problems:
        print(f"  [{status}-finding] {p}")
    return emit(not problems, f"static contract lint: {len(problems)} problem(s)",
                {"files": len(files), "clips": n_clips, "problems": len(problems)})


def cmd_check(_args) -> int:
    """HyperFrames 官方 check（lint + 运行时 + 布局采样，启 Chrome）。"""
    _hr("video check: hyperframes check --json")
    cli = find_hf_cli()
    if not cli:
        return emit(False, "找不到 hyperframes CLI（设 HYPERFRAMES_CLI 或写入 .wf/hf_cli.txt）")
    t0 = time.time()
    r = subprocess.run([*cli, "check", "--json"], cwd=str(ROOT), capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=600)
    dur = round(time.time() - t0, 1)
    out = (r.stdout or "") + (r.stderr or "")
    report = _extract_json(out)
    print(out[-1800:] if len(out) > 1800 else out)
    if report is None:
        return emit(False, f"check 无 JSON 输出（rc={r.returncode}）", {"rc": r.returncode, "dur_s": dur})
    lint = report.get("lint") or {}
    runtime = report.get("runtime") or {}
    layout = report.get("layout") or report.get("craft") or {}
    metrics = {
        "rc": r.returncode, "dur_s": dur,
        "lint_errors": lint.get("errorCount", 0), "lint_warnings": lint.get("warningCount", 0),
        "runtime_errors": runtime.get("errorCount", 0), "runtime_warnings": runtime.get("warningCount", 0),
    }
    findings = []
    for block_name, block in (("lint", lint), ("runtime", runtime)):
        for f in (block.get("findings") or []):
            if str(f.get("severity", "")).lower() in ("error", "warning"):
                findings.append(f"{block_name}: {f.get('code', '?')} {f.get('message', '')[:160]}")
    for f in findings[:12]:
        print("  finding:", f)
    ok = r.returncode == 0 and bool(report.get("ok")) and metrics["lint_errors"] == 0 \
        and metrics["runtime_errors"] == 0
    if metrics["lint_warnings"] or metrics["runtime_warnings"]:
        metrics["warnings_total"] = metrics["lint_warnings"] + metrics["runtime_warnings"]
    return emit(ok, f"hyperframes check ok={report.get('ok')} rc={r.returncode}", metrics)


def cmd_render(args) -> int:
    """用 HyperFrames 渲染成片（默认 draft 质量，快）。"""
    _hr("video render: hyperframes render")
    cli = find_hf_cli()
    if not cli:
        return emit(False, "找不到 hyperframes CLI（设 HYPERFRAMES_CLI 或写入 .wf/hf_cli.txt）")
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [*cli, "render", ".", "--output", str(out), "--fps", str(args.fps),
           "--quality", args.quality]
    if args.composition:
        cmd += ["--composition", args.composition]
    if args.quiet:
        cmd += ["--quiet"]
    print("$ " + " ".join(cmd))
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=args.timeout)
    except subprocess.TimeoutExpired:
        return emit(False, f"render 超时（>{args.timeout}s）")
    dur = round(time.time() - t0, 1)
    out_txt = (r.stdout or "") + (r.stderr or "")
    print(out_txt[-2500:] if len(out_txt) > 2500 else out_txt)
    exists = out.is_file() and out.stat().st_size > 0
    size = out.stat().st_size if out.is_file() else 0
    return emit(r.returncode == 0 and exists, f"render rc={r.returncode} file={'yes' if exists else 'NO'}",
                {"rc": r.returncode, "dur_s": dur, "bytes": size})


def cmd_verify(args) -> int:
    """ffprobe/ffmpeg 断言：时长 / 分辨率 / fps / 帧数 / 黑段 / 亮度 / 音频。"""
    _hr("video verify: ffprobe/ffmpeg assertions")
    f = Path(args.file)
    if not f.is_absolute():
        f = ROOT / f
    if not f.is_file():
        return emit(False, f"文件不存在：{f}")
    info = probe(f)
    if not info:
        return emit(False, f"ffprobe 解析失败：{f}")
    fmt = info.get("format") or {}
    streams = info.get("streams") or []
    vstreams = [s for s in streams if s.get("codec_type") == "video"]
    astreams = [s for s in streams if s.get("codec_type") == "audio"]
    if not vstreams:
        return emit(False, "没有视频流")
    v = vstreams[0]
    duration = float(fmt.get("duration") or v.get("duration") or 0)
    width, height = int(v.get("width") or 0), int(v.get("height") or 0)
    fps = _fps_of(str(v.get("avg_frame_rate") or v.get("r_frame_rate") or ""))
    nb_frames = int(v.get("nb_frames") or 0)
    metrics = {"duration_s": round(duration, 2), "width": width, "height": height,
               "fps": round(fps, 2), "frames": nb_frames,
               "size_bytes": int(fmt.get("size") or 0),
               "video_codec": v.get("codec_name", ""), "audio_streams": len(astreams)}
    problems: list[str] = []
    if duration < args.min_duration:
        problems.append(f"时长 {duration:.2f}s < 下限 {args.min_duration}s")
    if duration > args.max_duration:
        problems.append(f"时长 {duration:.2f}s > 上限 {args.max_duration}s")
    if args.width and width != args.width:
        problems.append(f"宽 {width} != {args.width}")
    if args.height and height != args.height:
        problems.append(f"高 {height} != {args.height}")
    if args.fps and abs(fps - args.fps) > args.fps_tol:
        problems.append(f"fps {fps:.2f} 偏离 {args.fps}±{args.fps_tol}")
    if nb_frames and duration > 0 and args.fps:
        exp = duration * args.fps
        if abs(nb_frames - exp) > max(3, exp * 0.03):
            problems.append(f"帧数 {nb_frames} 与 时长×fps≈{exp:.0f} 不符")
    if args.require_audio and not astreams:
        problems.append("要求音轨但没有 audio stream")
    segs = black_segments(f, pix_th=args.black_pix_th)
    inner = [(a, b) for a, b in segs if a > 0.15 and b < duration - 0.15]
    worst = max([b - a for a, b in inner], default=0.0)
    metrics["black_segments"] = len(inner)
    metrics["black_worst_s"] = round(worst, 2)
    if worst > args.max_black:
        problems.append(f"内部黑场 {worst:.2f}s > 允许 {args.max_black}s：{inner[:4]}")
    # 采样亮度/方差（防全黑/全平假绿）
    times = [duration * r for r in (0.1, 0.3, 0.5, 0.7, 0.9)] if duration > 0 else [0]
    lums, stds = [], []
    for t in times:
        buf = frame_rgb(f, t)
        m, s = rgb_stats(buf)
        lums.append(m)
        stds.append(s)
    good = [(m, s) for m, s in zip(lums, stds) if m >= 0]
    if not good:
        problems.append("抽帧失败（ffmpeg 读不出画面）")
    else:
        mn = min(m for m, _ in good)
        ms = min(s for _, s in good)
        metrics["min_mean_luma"] = round(mn, 1)
        metrics["min_std_luma"] = round(ms, 1)
        if mn < args.min_mean:
            problems.append(f"最暗采样帧平均亮度 {mn:.1f} < {args.min_mean}（疑似黑帧）")
        if ms < args.min_std:
            problems.append(f"最平采样帧亮度方差 {ms:.1f} < {args.min_std}（疑似纯色空白帧）")
    for p in problems:
        print("  FAIL-check:", p)
    return emit(not problems, f"media verify: {len(problems)} problem(s)", metrics)


def cmd_frames(args) -> int:
    """抽帧 + 视觉审计（每个采样点：非黑、非平、落 PNG 供人看）。"""
    _hr("video frames: sample + luma audit")
    f = Path(args.file)
    if not f.is_absolute():
        f = ROOT / f
    if not f.is_file():
        return emit(False, f"文件不存在：{f}")
    info = probe(f)
    if not info:
        return emit(False, "ffprobe 解析失败")
    duration = float((info.get("format") or {}).get("duration") or 0)
    if duration <= 0:
        return emit(False, "视频时长为 0")
    outdir = Path(args.out)
    if not outdir.is_absolute():
        outdir = ROOT / outdir
    outdir.mkdir(parents=True, exist_ok=True)
    n = max(1, args.count)
    times = [round(duration * (i + 0.5) / n, 2) for i in range(n)]
    if args.times:
        times = [float(x) for x in args.times.split(",") if x.strip()]
    problems: list[str] = []
    stats = []
    ff = _tool("ffmpeg")
    for i, t in enumerate(times):
        png = outdir / f"f{i:02d}_{t:.2f}s.png"
        r = subprocess.run([ff, "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(f),
                            "-frames:v", "1", str(png)], capture_output=True)
        buf = frame_rgb(f, t)
        m, s = rgb_stats(buf)
        ok_png = png.is_file() and png.stat().st_size > args.min_png_bytes
        stats.append({"t": t, "mean": round(m, 1), "std": round(s, 1),
                      "png": png.name, "png_bytes": png.stat().st_size if png.is_file() else 0})
        if not ok_png:
            problems.append(f"t={t}s 帧 PNG 缺失或过小（{png.name}）")
        if m < args.min_mean:
            problems.append(f"t={t}s 平均亮度 {m:.1f} < {args.min_mean}")
        if s < args.min_std:
            problems.append(f"t={t}s 亮度方差 {s:.1f} < {args.min_std}")
    for st in stats:
        print(f"  t={st['t']:>5}s  luma={st['mean']:>6}  std={st['std']:>5}  png={st['png_bytes']}B")
    for p in problems:
        print("  FAIL-frame:", p)
    return emit(not problems, f"frame audit: {len(problems)} problem(s)",
                {"frames": len(times), "problems": len(problems),
                 "min_mean": min((x["mean"] for x in stats), default=0),
                 "min_std": min((x["std"] for x in stats), default=0)})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="wf_video_gate.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("version").set_defaults(fn=cmd_version)
    sub.add_parser("lint").set_defaults(fn=cmd_lint)
    sub.add_parser("check").set_defaults(fn=cmd_check)

    p = sub.add_parser("render")
    p.add_argument("--out", default="out/film.mp4")
    p.add_argument("--quality", default="draft", choices=["draft", "looks", "delivery", "standard", "high"])
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--composition", default="")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--timeout", type=int, default=900)
    p.set_defaults(fn=cmd_render)

    p = sub.add_parser("verify")
    p.add_argument("--file", default="out/film.mp4")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--fps", type=float, default=30.0)
    p.add_argument("--fps-tol", type=float, default=0.5)
    p.add_argument("--min-duration", type=float, default=1.0)
    p.add_argument("--max-duration", type=float, default=600.0)
    p.add_argument("--max-black", type=float, default=0.6)
    p.add_argument("--black-pix-th", type=float, default=0.10)
    p.add_argument("--min-mean", type=float, default=8.0)
    p.add_argument("--min-std", type=float, default=2.0)
    p.add_argument("--require-audio", action="store_true")
    p.set_defaults(fn=cmd_verify)

    p = sub.add_parser("frames")
    p.add_argument("--file", default="out/film.mp4")
    p.add_argument("--out", default="out/frames")
    p.add_argument("--count", type=int, default=6)
    p.add_argument("--times", default="")
    p.add_argument("--min-mean", type=float, default=8.0)
    p.add_argument("--min-std", type=float, default=2.0)
    p.add_argument("--min-png-bytes", type=int, default=2000)
    p.set_defaults(fn=cmd_frames)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())

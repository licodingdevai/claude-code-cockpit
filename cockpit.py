#!/usr/bin/env python3
"""
Cockpit — animated single-line statusline for Claude Code.
Shows: folder, model, context, 5h + weekly rate limits, git, clock, tokens, $ cost.
Live feel: Braille spinner + pulsing icon brightness (time-based frames).

Input: Claude Code statusLine JSON on stdin.
"""
import sys, json, time, os, subprocess, math

# ---- 256-color ANSI helpers -------------------------------------------------
def c(code): return f"\033[38;5;{code}m"
B   = "\033[1m"
DIM = "\033[2m"
R   = "\033[0m"

GREEN = [22, 28, 34, 40, 46]
AMBER = [94, 136, 178, 214, 220]
RED   = [52, 88, 124, 160, 196]
EMPTY = 236
FULL  = "█"
EMP   = "─"

# Braille spinner frames — advance over time
SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧"

def now_frame():
    """Time-based frame index (changes ~every 125ms)."""
    return int(time.time() * 8)

def pulse(base_codes):
    """A 'heartbeat' color that sweeps back and forth through the ramp."""
    t = (math.sin(time.time() * 2.5) + 1) / 2  # 0..1
    idx = int(round(t * (len(base_codes) - 1)))
    return c(base_codes[idx])

def ramp_for(pct):
    if pct >= 90: return RED
    if pct >= 75: return AMBER
    return GREEN

def bar(pct, width=8):
    try:
        pct = max(0.0, min(100.0, float(pct)))
    except (TypeError, ValueError):
        pct = 0.0
    ramp = ramp_for(pct)
    filled = int(round(pct / 100.0 * width))
    cells = []
    for i in range(width):
        if i < filled:
            frac = i / max(1, width - 1)
            col = ramp[min(len(ramp) - 1, int(frac * (len(ramp) - 1) + 0.5))]
            cells.append(f"{c(col)}{FULL}{R}")
        else:
            cells.append(f"{DIM}{c(EMPTY)}{EMP}{R}")
    return "".join(cells)

def pct_color(pct):
    try: pct = float(pct)
    except (TypeError, ValueError): return c(GREEN[4])
    if pct >= 90: return c(RED[4])
    if pct >= 75: return c(AMBER[4])
    return c(GREEN[4])

def fmt_pct(pct):
    try: return f"{round(float(pct))}%"
    except (TypeError, ValueError): return "--%"

def fmt_reset(epoch):
    try:
        remaining = int(epoch) - int(time.time())
    except (TypeError, ValueError, OverflowError):
        return ""
    if remaining <= 0:
        return "now"
    days, rem = divmod(remaining, 86400)
    hours, rem = divmod(rem, 3600)
    mins = rem // 60
    if days:  return f"{days}d {hours}h"
    if hours: return f"{hours}h {mins}m"
    return f"{max(1, mins)}m"

def git_info(cwd):
    """Return branch, dirty?, ahead, behind — or None if not a git repo."""
    def run(args):
        try:
            return subprocess.run(["git", "-C", cwd] + args,
                                  capture_output=True, text=True, timeout=0.4).stdout.strip()
        except Exception:
            return ""
    branch = run(["rev-parse", "--abbrev-ref", "HEAD"])
    if not branch:
        return None
    dirty = bool(run(["status", "--porcelain"]))
    ahead = behind = 0
    counts = run(["rev-list", "--left-right", "--count", "@{u}...HEAD"])
    if counts:
        try:
            behind, ahead = (int(x) for x in counts.split())
        except ValueError:
            pass
    return {"branch": branch, "dirty": dirty, "ahead": ahead, "behind": behind}

def fmt_tokens(n):
    try: n = int(n)
    except (TypeError, ValueError): return None
    if n >= 1000: return f"{n/1000:.1f}k"
    return str(n)

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}

    cwd = (data.get("workspace") or {}).get("current_dir") or data.get("cwd") or os.getcwd()
    folder = os.path.basename(cwd.rstrip("/")) or "/"
    model = (data.get("model") or {}).get("display_name") or "?"

    ctx = data.get("context_window") or {}
    ctx_pct = ctx.get("used_percentage")
    if ctx_pct is None:
        size = ctx.get("context_window_size") or 0
        used = ctx.get("total_input_tokens") or 0
        ctx_pct = (used / size * 100.0) if size else 0.0
    tokens = fmt_tokens(ctx.get("total_input_tokens"))

    rl = data.get("rate_limits") or {}
    h5 = rl.get("five_hour") or {}
    d7 = rl.get("seven_day") or {}

    cost = data.get("cost") or {}
    usd = cost.get("total_cost_usd")

    spin = SPIN[now_frame() % len(SPIN)]

    L   = c(250)
    SEP = f"{c(240)}  │  {R}"
    RST = c(245)
    RSV = f"{B}{c(252)}"

    parts = []
    # Spinner + folder (folder marker pulses)
    parts.append(f"{pulse(GREEN)}{spin}{R} {pulse([24,31,38,45,51])}{'▸'}{R} {B}{c(48)}{folder}{R}")
    # Context
    parts.append(f"{L}ctx{R} {bar(ctx_pct)} {pct_color(ctx_pct)}{fmt_pct(ctx_pct)}{R}"
                 + (f" {DIM}{c(244)}{tokens}{R}" if tokens else ""))

    if h5:
        h5p, h5r = h5.get("used_percentage"), fmt_reset(h5.get("resets_at"))
        seg = f"{L}5h{R} {bar(h5p)} {pct_color(h5p)}{fmt_pct(h5p)}{R}"
        if h5r: seg += f" {RST}↻{R} {RSV}{h5r}{R}"
        parts.append(seg)
    if d7:
        d7p, d7r = d7.get("used_percentage"), fmt_reset(d7.get("resets_at"))
        seg = f"{L}7d{R} {bar(d7p)} {pct_color(d7p)}{fmt_pct(d7p)}{R}"
        if d7r: seg += f" {RST}↻{R} {RSV}{d7r}{R}"
        parts.append(seg)
    if not h5 and not d7:
        parts.append(f"{c(245)}limits appear after first API response…{R}")

    # Git
    g = git_info(cwd)
    if g:
        col = AMBER[4] if g["dirty"] else GREEN[4]
        mark = "✗" if g["dirty"] else "✓"
        seg = f"{pulse(GREEN if not g['dirty'] else AMBER)}{R}{c(col)}{g['branch']} {mark}{R}"
        sync = ""
        if g["ahead"]:  sync += f" {c(GREEN[4])}↑{g['ahead']}{R}"
        if g["behind"]: sync += f" {c(RED[4])}↓{g['behind']}{R}"
        parts.append(seg + sync)

    # Clock + cost
    clock = time.strftime("%H:%M")
    tail = f"{c(245)}◷{R} {c(252)}{clock}{R}"
    if usd is not None:
        try: tail += f"  {c(244)}$ {B}{c(220)}{float(usd):.2f}{R}"
        except (TypeError, ValueError): pass
    parts.append(tail)

    # Model, pinned far right
    parts.append(f"{c(244)}◆{R} {B}{c(159)}{model}{R}")

    sys.stdout.write(SEP.join(parts))

if __name__ == "__main__":
    main()

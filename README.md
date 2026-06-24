# Claude Code Cockpit

An **animated**, single-line status bar for [Claude Code](https://claude.com/claude-code).
It shows your working folder, active model, context-window usage, 5-hour & weekly
rate limits, git state, clock, token count and an estimated session cost — all in one
line with a live Braille spinner and pulsing, color-ramped segments.

No emoji. No dependencies. Pure Python 3 standard library.

```
⠋ ▸ cockpit │ ctx ███───── 42% 84.0k │ 5h █████─── 67% ↻ 2h 29m │ 7d ██████── 81% ↻ 4d 3h │ main ✓ ↑1 │ ◷ 14:30  $ 3.74 │ ◆ Opus 4.8
```

## Features

- **▸ Working folder** — basename of the current directory (pulsing marker)
- **ctx** — context-window usage with a live green→amber→red bar + token count
- **5h** — 5-hour rate limit usage + time until reset
- **7d** — weekly (7-day) rate limit usage + time until reset
- **git** — branch, clean `✓` / dirty `✗`, and `↑ahead` / `↓behind`
- **◷ clock** + estimated session **$ cost**
- **◆ model** — pinned to the far right
- **Animated** — time-based Braille spinner (`⠋⠙⠹⠸⠼⠴⠦⠧`) and pulsing icon brightness
- **Emoji-free** — only plain Unicode glyphs, renders in any Unicode font (no Nerd Font needed)
- **Zero dependencies** — pure Python 3 standard library

## Install

1. Download the script into your Claude Code config directory:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/licodingdevai/claude-code-cockpit/main/cockpit.py \
     -o ~/.claude/cockpit.py
   ```

2. Point Claude Code at it in `~/.claude/settings.json`:

   ```json
   {
     "statusLine": {
       "type": "command",
       "command": "python3 /Users/you/.claude/cockpit.py"
     }
   }
   ```

3. Restart Claude Code. That's it.

## How it works

Claude Code pipes a JSON payload to the status-line command on stdin on each refresh.
This script reads the fields below and renders one line. Because it runs on every
refresh, it derives the spinner frame and pulse brightness from the current time —
that's what makes it feel animated.

| Field | Used for |
| --- | --- |
| `model.display_name` | Model label |
| `workspace.current_dir` / `cwd` | Working folder + git lookup |
| `context_window.used_percentage` / `total_input_tokens` | Context bar + token count |
| `rate_limits.five_hour.{used_percentage,resets_at}` | 5-hour bar + reset |
| `rate_limits.seven_day.{used_percentage,resets_at}` | Weekly bar + reset |
| `cost.total_cost_usd` | Session cost estimate |

Any missing field degrades gracefully (e.g. rate limits only appear after the first
API response; git/cost segments are hidden when unavailable).

> Note: animation smoothness depends on how often Claude Code refreshes the status
> line — the spinner advances visibly but won't be perfectly fluid. That's a terminal
> limitation; a status line can only emit text + ANSI color, not real video/Lottie.

## Customization

- **Bar width** — change `width=8` in `bar()`.
- **Color ramps** — edit the `GREEN`, `AMBER`, `RED` 256-color lists.
- **Thresholds** — adjust the `90` / `75` cutoffs in `ramp_for()` and `pct_color()`.
- **Spinner** — change the `SPIN` string or the `* 8` speed in `now_frame()`.
- **Pulse speed** — tweak `time.time() * 2.5` in `pulse()`.

## License

MIT

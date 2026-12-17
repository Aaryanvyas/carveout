"""Regenerate the README visuals in docs/assets/readme/.

    uv run --with pillow python scripts/readme_assets.py            # everything
    uv run --with pillow python scripts/readme_assets.py demo.svg   # one asset

- banner-light.svg, banner-dark.svg: the header, written from the templates below.
- demo.svg: real `carveout demo` output from this checkout, one <text> line per output line. The
  frame shows the exact commands; nothing in the output is edited.
- session.svg: an excerpt of the real agent session recorded in docs/assets/readme/session.json
  (see its _note). Words are never changed; every cut is shown as "…".
- ui-first-screen.png: the web UI's first tour step at 1280x800, from `carveout ui` started on a
  free local port (and stopped afterwards), captured with headless Chromium (`CHROMIUM`, default:
  Playwright's cached headless shell, else /snap/bin/chromium). Pillow quantises it.

The README's diagrams are Mermaid blocks in README.md itself.
"""

from __future__ import annotations

import glob
import html
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "assets" / "readme"
MAX_BYTES = 300 * 1024

INK = "#14324f"
INK_900 = "#0d2338"
GOLD = "#b79b52"
GOLD_600 = "#9c8340"
PAPER = "#fbfaf7"
SERIF = "Georgia, 'Times New Roman', serif"
SANS = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'DejaVu Sans Mono', monospace"

# --- banner ----------------------------------------------------------------------------------

BANNER = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" width="1200" \
height="300" role="img" aria-label="carveout: a rulebook your agent checks before it acts">
  <defs><clipPath id="card"><rect width="1200" height="300" rx="18"/></clipPath></defs>
  <g clip-path="url(#card)">
    <rect width="1200" height="300" fill="{bg}"/>
    <rect y="290" width="1200" height="10" fill="{gold}"/>
  </g>
  <rect x="0.5" y="0.5" width="1199" height="299" rx="18" fill="none" stroke="{border}"/>
  <g transform="translate(80, 78)">
    <rect width="128" height="128" rx="24" fill="{mark_bg}"/>
    <g fill="none" stroke="{mark_line}" stroke-width="6" stroke-linecap="round">
      <path d="M28 36 L100 36"/><path d="M28 64 L44 64"/><path d="M28 92 L84 92"/>
    </g>
    <g fill="none" stroke="{gold}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">
      <path d="M60 52 L54 52 L54 76 L60 76"/><path d="M92 52 L98 52 L98 76 L92 76"/>
      <path d="M66 64 L86 64"/>
    </g>
  </g>
  <text x="250" y="138" font-family="{serif}" font-size="76" font-weight="700" \
fill="{title}">carveout</text>
  <text x="252" y="184" font-family="{serif}" font-size="27" fill="{text}">A rulebook your \
agent checks before it acts.</text>
  <text x="252" y="222" font-family="{sans}" font-size="19" fill="{muted}">Allowed, not \
allowed, or ask a person, with the exact clause of the regulation it relied on.</text>
  <text x="252" y="256" font-family="{sans}" font-size="15" font-weight="600" \
fill="{gold_text}" letter-spacing="1.5">UK · EU · US FINANCIAL RULES   ·   DRAFT RULES, NO LEGAL \
REVIEW</text>
</svg>
"""

THEMES = {
    "banner-light.svg": dict(
        bg=PAPER,
        border="#e4e0d6",
        mark_bg=INK,
        mark_line=PAPER,
        title=INK,
        text=INK_900,
        muted="#4a5d70",
        gold_text=GOLD_600,
    ),
    "banner-dark.svg": dict(
        bg=INK_900,
        border="#23415e",
        mark_bg=PAPER,
        mark_line=INK,
        title=PAPER,
        text="#e8e4da",
        muted="#b7c3cf",
        gold_text=GOLD,
    ),
}


def banner(name: str) -> str:
    return BANNER.format(gold=GOLD, serif=SERIF, sans=SANS, **THEMES[name])


# --- terminal output -------------------------------------------------------------------------

DEMO_COMMANDS = [
    "carveout demo --no-certify | head -4",
    "carveout demo --no-certify | grep -E '^[0-9]+\\. |verdict:'",
]
VERDICT_COLOURS = {
    "VIOLATION": "#ff8a80",
    "ESCALATE": "#f4c96b",
    "COMPLIANT": "#7ddc9f",
    "NOT_APPLICABLE": "#b7c3cf",
}


def run_shell(cmd: str) -> str:
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join([str(ROOT / ".venv" / "bin"), env["PATH"]])
    env["COLUMNS"] = "100"
    proc = subprocess.run(
        ["bash", "-c", cmd],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    # No pipefail: `head` closes the pipe early, so the demo itself may exit non-zero.
    if proc.returncode != 0 or not proc.stdout:
        sys.exit(f"{cmd} failed ({proc.returncode}): {proc.stderr}")
    if str(Path.home()) in proc.stdout or str(ROOT) in proc.stdout:
        sys.exit(f"refusing to render a local path in the output of: {cmd}")
    return proc.stdout


def tspan_line(line: str) -> str:
    out = html.escape(line)
    m = re.search(r"verdict: (\w+)", line)
    if m:
        colour = VERDICT_COLOURS.get(m.group(1), PAPER)
        out = out.replace(
            f"verdict: {m.group(1)}",
            f'verdict: <tspan fill="{colour}" font-weight="700">{m.group(1)}</tspan>',
        )
    m = re.match(r"^(\d+\. )(.*?)(\s+\[[\w-]+\])$", line)
    if m:
        out = (
            f'<tspan fill="{GOLD}">{html.escape(m.group(1))}</tspan>'
            f'<tspan fill="#ffffff">{html.escape(m.group(2))}</tspan>'
            f'<tspan fill="#8fa3b8">{html.escape(m.group(3))}</tspan>'
        )
    return out


def demo_svg() -> str:
    rows: list[str] = []
    for cmd in DEMO_COMMANDS:
        rows.append(
            f'<tspan fill="{GOLD}">$</tspan> <tspan fill="#ffffff" font-weight="700">'
            f"{html.escape(cmd)}</tspan>"
        )
        rows += [tspan_line(ln) for ln in run_shell(cmd).rstrip("\n").splitlines()]
        rows.append("")
    rows.pop()
    lh, top, width = 22, 72, 1000
    height = top + lh * len(rows) + 24
    texts = "\n".join(
        f'  <text x="28" y="{top + i * lh}" xml:space="preserve">{r}</text>'
        for i, r in enumerate(rows)
        if r
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" \
width="{width}" height="{height}" role="img" aria-label="Real output of carveout demo">
  <rect width="{width}" height="{height}" rx="12" fill="{INK_900}"/>
  <rect width="{width}" height="38" rx="12" fill="{INK}"/>
  <rect y="26" width="{width}" height="12" fill="{INK}"/>
  <circle cx="24" cy="19" r="6" fill="#ff5f57"/><circle cx="44" cy="19" r="6" fill="#febc2e"/>
  <circle cx="64" cy="19" r="6" fill="#28c840"/>
  <text x="88" y="24" font-family="{SANS}" font-size="13" fill="#c9d3de">carveout demo: every \
verdict on bundled packs, offline (real output)</text>
  <g font-family="{MONO}" font-size="14" fill="#d8dee6">
{texts}
  </g>
</svg>
"""


# --- chat card -------------------------------------------------------------------------------

CARD_W = 960


def text_width(s: str, size: float, mono: bool) -> float:
    return len(s) * size * (0.6 if mono else 0.48)


def inline_runs(md: str) -> list[tuple[str, str]]:
    """Split one markdown line into (style, text) runs: plain, bold, code."""
    runs = []
    for part in re.split(r"(\*\*[^*]+\*\*)", md):
        bold = part.startswith("**")
        for sub in re.split(r"(`[^`]+`)", part[2:-2] if bold else part):
            if sub.startswith("`"):
                runs.append(("boldcode" if bold else "code", sub[1:-1]))
            elif sub:
                runs.append(("bold" if bold else "plain", sub))
    return runs


def wrap(md: str, size: float, width: float) -> list[list[tuple[str, str]]]:
    """Greedy word wrap of a markdown line into lines of styled runs."""
    words: list[tuple[str, str]] = []
    for style, text in inline_runs(md):
        for w in re.split(r"(\s+)", text):
            if w:
                words.append((style, w))
    lines, cur, used = [], [], 0.0
    for style, w in words:
        wd = text_width(w, size, style.endswith("code"))
        if w.isspace():
            if cur:
                cur.append((style, " "))
                used += wd
            continue
        if used + wd > width and cur:
            while cur and cur[-1][1] == " ":
                cur.pop()
            lines.append(cur)
            cur, used = [], 0.0
        cur.append((style, w))
        used += wd
    if cur:
        lines.append(cur)
    return lines


def runs_svg(runs: list[tuple[str, str]], colour: str) -> str:
    out = []
    for style, t in runs:
        t = html.escape(t)
        if style == "bold":
            out.append(f'<tspan font-weight="700">{t}</tspan>')
        elif style.endswith("code"):
            weight = ' font-weight="700"' if style == "boldcode" else ""
            out.append(f'<tspan font-family="{MONO}" fill="{GOLD_600}"{weight}>{t}</tspan>')
        else:
            out.append(t)
    return f'<tspan fill="{colour}">{"".join(out)}</tspan>'


def session_excerpt(answer: str) -> list[str]:
    """The answer's opening paragraph, its first section heading and first finding, and its
    closing line, verbatim, with an ellipsis line for each cut."""
    paras = [p for p in answer.split("\n\n") if p.strip()]
    first = paras[0]
    heading = next(p for p in paras if p.startswith("**What carveout found"))
    bullets = paras[paras.index(heading) + 1].split("\n")
    last = paras[-1]
    for piece in (first, heading, bullets[0], last):
        assert piece in answer
    return [first, "", heading, bullets[0], "…", last]


def session_svg() -> str:
    rec = json.loads((OUT / "session.json").read_text(encoding="utf-8"))
    size, lh = 16, 24
    body: list[str] = []
    y = 78

    def block(lines_md: list[str], x: int, width: float, colour: str) -> None:
        nonlocal y
        for md in lines_md:
            if md == "":
                y += lh // 2
                continue
            bullet = md.startswith("- ")
            text = md[2:] if bullet else md
            indent = 18 if bullet else 0
            for i, line in enumerate(wrap(text, size, width - indent)):
                if bullet and i == 0:
                    body.append(f'<text x="{x}" y="{y}" fill="{GOLD_600}">•</text>')
                body.append(
                    f'<text x="{x + indent}" y="{y}" xml:space="preserve">'
                    f"{runs_svg(line, INK_900)}</text>"
                )
                y += lh

    # user bubble
    user_lines = wrap(rec["prompt"], size, 600)
    bh = len(user_lines) * lh + 26
    body.append(
        f'<rect x="{CARD_W - 40 - 640}" y="{y - 22}" width="640" height="{bh}" rx="14" '
        f'fill="{INK}"/>'
    )
    for line in user_lines:
        body.append(
            f'<text x="{CARD_W - 40 - 620}" y="{y + 2}" xml:space="preserve">'
            f"{runs_svg(line, PAPER)}</text>"
        )
        y += lh
    y += 40
    # tool calls
    calls = rec["tool_calls"]
    skill = calls[0].removeprefix("Skill(").removesuffix(")")
    groups: list[list] = []
    for c in calls[1:]:
        if groups and groups[-1][0] == c:
            groups[-1][1] += 1
        else:
            groups.append([c, 1])
    mcp = " · ".join(c if n == 1 else f"{c} ×{n}" for c, n in groups)
    body.append(
        f'<text x="40" y="{y}" font-family="{MONO}" font-size="13" fill="#6b7a89">'
        f"skill {html.escape(skill)} → MCP {html.escape(mcp)}</text>"
    )
    y += 34
    top = y - 24
    start = len(body)
    block(session_excerpt(rec["answer"]), 64, CARD_W - 128, INK_900)
    body.insert(
        start,
        f'<rect x="40" y="{top}" width="{CARD_W - 80}" height="{y - top + 4}" rx="14" '
        f'fill="#ffffff" stroke="#e4e0d6"/>',
    )
    height = y + 52
    foot = (
        f'<text x="40" y="{height - 22}" font-family="{SANS}" font-size="12" fill="#6b7a89">'
        f"Real session: {html.escape(rec['harness'])}, carveout {rec['carveout']}, recorded "
        f"{rec['recorded']}. Words unchanged; … marks a cut. Draft rules, no legal review."
        "</text>"
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CARD_W} {height}" \
width="{CARD_W}" height="{height}" role="img" aria-label="A real Claude Code session with the \
carveout plugin">
  <rect x="0.5" y="0.5" width="{CARD_W - 1}" height="{height - 1}" rx="16" fill="{PAPER}" \
stroke="#d9d3c4"/>
  <text x="40" y="38" font-family="{SERIF}" font-size="18" font-weight="700" fill="{INK}">\
Claude Code + the carveout plugin</text>
  <text x="{CARD_W - 40}" y="38" text-anchor="end" font-family="{SANS}" font-size="13" \
fill="{GOLD_600}">real session, trimmed with …</text>
  <g font-family="{SANS}" font-size="{size}">
{chr(10).join("    " + b for b in body)}
  </g>
  {foot}
</svg>
"""


# --- web UI screenshot -----------------------------------------------------------------------


def chromium() -> str:
    if os.environ.get("CHROMIUM"):
        return os.environ["CHROMIUM"]
    shells = sorted(
        glob.glob(
            str(
                Path.home()
                / ".cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64"
                / "chrome-headless-shell"
            )
        )
    )
    return shells[-1] if shells else "/snap/bin/chromium"


def ui_png(path: Path) -> None:
    from PIL import Image

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join([str(ROOT / ".venv" / "bin"), env["PATH"]])
    server = subprocess.Popen(
        ["carveout", "ui", "--no-browser", "--port", str(port)],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}/"
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(base + "api/meta", timeout=2)
                break
            except OSError:
                time.sleep(0.2)
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw.png"
            subprocess.run(
                [
                    chromium(),
                    "--headless",
                    "--no-sandbox",  # a local page from our own server; the snap needs no flag
                    "--disable-gpu",
                    "--hide-scrollbars",
                    "--virtual-time-budget=10000",
                    "--window-size=1280,800",
                    f"--screenshot={raw}",
                    base + "#/tour/violation",
                ],
                check=True,
                capture_output=True,
            )
            img = Image.open(raw).convert("RGB")
            for colours in (256, 128, 64):
                img.quantize(colors=colours, method=Image.Quantize.MEDIANCUT).save(
                    path, optimize=True
                )
                if path.stat().st_size <= MAX_BYTES:
                    return
            sys.exit(f"{path.name} is still over {MAX_BYTES // 1024} KB")
    finally:
        server.terminate()
        server.wait(timeout=10)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])
    makers = {
        "banner-light.svg": lambda p: p.write_text(banner("banner-light.svg"), encoding="utf-8"),
        "banner-dark.svg": lambda p: p.write_text(banner("banner-dark.svg"), encoding="utf-8"),
        "demo.svg": lambda p: p.write_text(demo_svg(), encoding="utf-8"),
        "session.svg": lambda p: p.write_text(session_svg(), encoding="utf-8"),
        "ui-first-screen.png": ui_png,
    }
    for name, make in makers.items():
        if only and name not in only:
            continue
        path = OUT / name
        make(path)
        size = path.stat().st_size
        if size > MAX_BYTES:
            sys.exit(f"{name} is {size // 1024} KB, over {MAX_BYTES // 1024} KB")
        print(f"wrote {path.relative_to(ROOT)} ({size // 1024} KB)")


if __name__ == "__main__":
    main()

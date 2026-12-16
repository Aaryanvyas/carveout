"""Regenerate the README screenshots in docs/assets/screenshots/ from real CLI runs.

Each shot runs real shell commands against this checkout. The terminal frame shows exactly the
command and the text it printed. The CLI prints plain text; this script adds colour only
(verdicts, finding tags, provision ids) and never edits the output.

Needs: `uv sync`, headless Chromium (`CHROMIUM`, default /snap/bin/chromium) and, for the
certify shot, Lean 4 via elan (`lake` on PATH or in ~/.elan/bin). Pillow crops and compresses
the PNGs and is not a project dependency:

    uv run --with pillow python scripts/screenshots/generate.py

The working files go to scripts/screenshots/.build/, which is git-ignored. It sits inside the
repository because the Chromium snap can only read files under $HOME.
"""

from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "assets" / "screenshots"
BUILD = Path(__file__).resolve().parent / ".build"
CHROMIUM = os.environ.get("CHROMIUM", "/snap/bin/chromium")
WIDTH = 1320

INK_900 = "#0d2338"
PAPER = "#fbfaf7"
GOLD = "#b79b52"

# (file name, window title, shell commands). Commands run in BUILD with the project's venv first
# on PATH, so `carveout` is this checkout's CLI.
SHOTS = [
    (
        "check-violation.png",
        "carveout check: EU crypto marketing communication (MiCA Art 7)",
        [
            "carveout check eu-mica-crypto --facts eu-mica-promotion.yaml --no-require-approved",
            "echo $?",
        ],
    ),
    (
        "check-escalate.png",
        "carveout check: the same promotion with one fact unknown",
        [
            "grep -v states_white_paper_published_with_contacts eu-mica-promotion.yaml"
            " > promo-unknown.yaml",
            "carveout check eu-mica-crypto --facts promo-unknown.yaml --no-require-approved",
            "echo $?",
        ],
    ),
    (
        "report.png",
        "carveout report: coverage of the MiCA Title II pack",
        ["carveout report eu-mica-crypto | grep -v '^    '"],
    ),
    (
        "certify.png",
        "carveout certify: the Lean 4 kernel checks the decision",
        [
            "carveout certify eu-mica-crypto --facts eu-mica-promotion.yaml"
            " --no-require-approved --project lean-eu-mica-crypto",
            "echo $?",
        ],
    ),
]


def run(commands: list[str]) -> list[tuple[str, str]]:
    env = dict(os.environ)
    elan = Path.home() / ".elan" / "bin"
    env["PATH"] = os.pathsep.join([str(ROOT / ".venv" / "bin"), str(elan), env["PATH"]])
    env["COLUMNS"] = "120"
    results = []
    last = 0
    for cmd in commands:
        shown = cmd
        if cmd == "echo $?":
            out = f"{last}\n"
        else:
            proc = subprocess.run(
                ["bash", "-o", "pipefail", "-c", cmd],
                cwd=BUILD,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            out = proc.stdout + proc.stderr
            last = proc.returncode
        if str(Path.home()) in out:
            sys.exit(f"refusing to render a local home path in the output of: {cmd}")
        results.append((shown, out))
    return results


def colourise(text: str) -> str:
    s = html.escape(text)
    rules = [
        (r"verdict: VIOLATION", "#ff6b6b"),
        (r"verdict: ESCALATE", "#f4b942"),
        (r"verdict: COMPLIANT", "#5fd38d"),
        (r"certificate: PASSED", "#5fd38d"),
        (r"certificate: FAILED", "#ff6b6b"),
        (r"\[violation\]", "#ff6b6b"),
        (r"\[escalate\]", "#f4b942"),
        (r"unknown facts:", "#f4b942"),
        (r"\b(?:eurlex|ecfr|legislation-uk|fca|uscode):[^\s,\]']+", GOLD),
    ]
    for pattern, colour in rules:
        s = re.sub(pattern, lambda m, c=colour: f'<span style="color:{c}">{m.group(0)}</span>', s)
    return s


def page(title: str, results: list[tuple[str, str]]) -> str:
    body = []
    for cmd, out in results:
        body.append(
            f'<span style="color:{GOLD}">$</span> '
            f'<span style="color:#ffffff;font-weight:600">{html.escape(cmd)}</span>\n'
            + colourise(out)
        )
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  html, body {{ margin: 0; background: {PAPER}; }}
  .win {{ margin: 24px; border-radius: 10px; background: {INK_900};
         box-shadow: 0 8px 28px rgba(13,35,56,.35); overflow: hidden; }}
  .bar {{ height: 34px; background: #14324f; display: flex; align-items: center;
         padding: 0 14px; gap: 8px; }}
  .dot {{ width: 12px; height: 12px; border-radius: 50%; }}
  .title {{ color: #c9d3de; font: 13px system-ui, sans-serif; margin-left: 12px; }}
  pre {{ margin: 0; padding: 16px 20px 20px; color: #d8dee6; white-space: pre-wrap;
        word-break: break-word;
        font: 14px/1.5 "DejaVu Sans Mono", ui-monospace, Menlo, Consolas, monospace; }}
</style></head><body><div class="win">
<div class="bar"><span class="dot" style="background:#ff5f57"></span>
<span class="dot" style="background:#febc2e"></span>
<span class="dot" style="background:#28c840"></span>
<span class="title">{html.escape(title)}</span></div>
<pre>{"".join(body).rstrip()}</pre></div></body></html>
"""


def render(html_path: Path, png_path: Path, lines: int) -> None:
    height = 140 + lines * 24
    subprocess.run(
        [
            CHROMIUM,
            "--headless",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={WIDTH},{height}",
            f"--screenshot={png_path}",
            html_path.as_uri(),
        ],
        check=True,
        capture_output=True,
    )
    img = Image.open(png_path).convert("RGB")
    bg = Image.new("RGB", img.size, PAPER)
    box = ImageChops.difference(img, bg).getbbox()
    if box:
        pad = 12
        img = img.crop(
            (
                max(box[0] - pad, 0),
                max(box[1] - pad, 0),
                min(box[2] + pad, img.width),
                min(box[3] + pad, img.height),
            )
        )
    img.save(png_path, optimize=True)


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "examples" / "eu-mica-promotion.yaml", BUILD / "eu-mica-promotion.yaml")
    only = set(sys.argv[1:])
    for name, title, commands in SHOTS:
        if only and name not in only:
            continue
        results = run(commands)
        doc = page(title, results)
        html_path = BUILD / name.replace(".png", ".html")
        html_path.write_text(doc, encoding="utf-8")
        text = "\n".join(f"$ {cmd}\n{out}" for cmd, out in results)
        lines = sum(max(1, -(-len(line) // 130)) for line in text.splitlines())
        render(html_path, OUT / name, lines)
        print(f"wrote {(OUT / name).relative_to(ROOT)} ({(OUT / name).stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()

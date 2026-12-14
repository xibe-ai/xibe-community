#!/usr/bin/env python3
"""Render the static wordmark assets from the maya 6×7 glyphs (no dependencies).

Writes, next to this script:
  xibe-logo.svg           static >XIBE wordmark (gradient fill)
  xibe-server-banner.svg  960×540 banner: wordmark + tagline on the dark field
  xibe-welcome.svg        animated (SMIL) wordmark: per-letter bob + heartbeat
  xibe-wordmark.txt       full-block ANSI wordmark for Discord code fences

The glyphs, spacing and colours are the ones maya's WelcomeScreen uses, so the
assets match what the terminal shows. Rasters are derived from these:
  rsvg-convert xibe-logo.svg -o xibe-logo.png
  rsvg-convert xibe-server-banner.svg -o xibe-server-banner.png
  python3 make_welcome_gif.py            # xibe-welcome.gif
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ── the exact maya 6×7 glyphs ──────────────────────────────────────────────
G = {
    '>': ["      ", "#  #  ", "## ## ", " ## ##", "## ## ", "#  #  ", "      "],
    'X': ["#    #", " #  # ", "  ##  ", "  ##  ", "  ##  ", " #  # ", "#    #"],
    'I': ["######", "  ##  ", "  ##  ", "  ##  ", "  ##  ", "  ##  ", "######"],
    'B': ["##### ", "#    #", "#    #", "##### ", "#    #", "#    #", "##### "],
    'E': ["######", "#     ", "#     ", "##### ", "#     ", "#     ", "######"],
    # the pre-rename wordmark (kept so `--text '>AGENTTY'` still reproduces it)
    'A': ["  ##  ", " #  # ", "#    #", "######", "#    #", "#    #", "#    #"],
    'G': [" #### ", "#    #", "#     ", "#  ###", "#    #", "#    #", " #### "],
    'N': ["#    #", "##   #", "# #  #", "#  # #", "#   ##", "#    #", "#    #"],
    'T': ["######", "  ##  ", "  ##  ", "  ##  ", "  ##  ", "  ##  ", "  ##  "],
    'Y': ["#    #", "#    #", " #  # ", "  ##  ", "  ##  ", "  ##  ", "  ##  "],
}
TEXT = ">XIBE"
NAME = "xibe"
TAGLINE = "a calm middleware between you and the model"
FW, FH, SPACER = 6, 7, 1

C0 = (255, 95, 210)    # #ff5fd2
C1 = (192, 75, 255)    # #c04bff
BG = "#16121c"


def width_cells(text: str) -> int:
    return len(text) * FW + (len(text) - 1) * SPACER


def lit(text: str):
    """(letter index, col, row) of every lit cell, letter by letter, row-major."""
    for li, ch in enumerate(text):
        for row in range(FH):
            for col in range(FW):
                if G[ch][row][col] == '#':
                    yield li, li * (FW + SPACER) + col, row


def hexc(c) -> str:
    return "#%02x%02x%02x" % c


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient_defs(indent: str = "  ", inline: bool = False) -> str:
    stops = ('<stop offset="0" stop-color="#ff5fd2"/>', '<stop offset="1" stop-color="#c04bff"/>')
    head = f'{indent}<defs>\n{indent}  <linearGradient id="brand" x1="0" y1="0" x2="1" y2="1">\n'
    if inline:
        body = f"{indent}    {stops[0]}{stops[1]}\n"
    else:
        body = f"{indent}    {stops[0]}\n{indent}    {stops[1]}\n"
    return head + body + f"{indent}  </linearGradient>\n{indent}</defs>\n"


def logo_svg(text: str, name: str) -> str:
    cell, pad, rx = 14, 28, 1.5
    w, h = width_cells(text) * cell + 2 * pad, FH * cell + 2 * pad
    sz = f"{cell * 0.88:.2f}"
    rects = "\n    ".join(
        f'<rect x="{pad + c * cell:.1f}" y="{pad + r * cell:.1f}" width="{sz}" height="{sz}" rx="{rx}"/>'
        for _, c, r in lit(text))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{name}">\n  <title>{name}</title>\n' + gradient_defs() +
            '  <g fill="url(#brand)" shape-rendering="crispEdges">\n        ' + rects +
            "\n  </g>\n</svg>\n")


def banner_svg(text: str) -> str:
    # The logo (14-px cells, 28-px pad) scaled by 0.95 and centred horizontally.
    W, H, k, top, rx = 960, 540, 0.95, 150.0, 1.4
    cell, pad = 14, 28
    x0 = (W - (width_cells(text) * cell + 2 * pad) * k) / 2
    sz = f"{cell * 0.88 * k:.2f}"
    rects = "".join(
        f'<rect x="{x0 + (pad + c * cell) * k:.1f}" y="{top + (pad + r * cell) * k:.1f}" '
        f'width="{sz}" height="{sz}" rx="{rx}"/>'
        for _, c, r in lit(text))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n'
            + gradient_defs(inline=True) +
            f'  <rect width="{W}" height="{H}" fill="{BG}"/>\n'
            f'  <g fill="url(#brand)">{rects}</g>\n'
            f'  <text x="{W // 2}" y="360" text-anchor="middle" '
            'font-family="ui-monospace, SFMono-Regular, Menlo, monospace"\n'
            f'        font-size="28" letter-spacing="1" fill="#cdbfe0">{TAGLINE}</text>\n</svg>')


def welcome_svg(text: str, name: str) -> str:
    cell, pad_x, pad_y, rx = 16, 32, 48, 1.6
    amp, phase_step, steps, dur = 16, 0.45, 48, "4.0s"
    pw = width_cells(text)
    w, h = pw * cell + 2 * pad_x, FH * cell + 2 * pad_y
    sz = f"{cell * 0.88:.2f}"
    key_times = ";".join(f"{i / steps:.4f}" for i in range(steps + 1))
    splines = ";".join(["0.42 0 0.58 1"] * steps)

    def rect(c, r, fill=True):
        f = f' fill="{hexc(lerp(C0, C1, c / max(1, pw - 1)))}"' if fill else ""
        return (f'<rect x="{pad_x + c * cell:.1f}" y="{pad_y + r * cell:.1f}" '
                f'width="{sz}" height="{sz}" rx="{rx}"{f}/>')

    cells = list(lit(text))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'role="img" aria-label="{name}">', f"<title>{name}</title>",
           f'<rect width="{w}" height="{h}" rx="16" fill="{BG}"/>']
    for li in range(len(text)):
        vals = ";".join(
            f"0 {round(amp * math.sin(2 * math.pi * i / steps + li * phase_step), 2) + 0.0}"
            for i in range(steps + 1))
        out.append("<g>" + "".join(rect(c, r) for l, c, r in cells if l == li) +
                   '<animateTransform attributeName="transform" type="translate" dur="' + dur +
                   '" repeatCount="indefinite" calcMode="spline" keyTimes="' + key_times +
                   '" values="' + vals + '" keySplines="' + splines + '"/></g>')
    out.append('<g fill="#ffffff" opacity="0">' + "".join(rect(c, r, False) for _, c, r in cells) +
               '<animate attributeName="opacity" dur="' + dur + '" repeatCount="indefinite" '
               'keyTimes="0;0.4;0.5;0.6;1" values="0;0;0.3;0;0" calcMode="spline" '
               'keySplines="0.4 0 0.6 1;0.4 0 0.6 1;0.4 0 0.6 1;0.4 0 0.6 1"/></g>')
    out.append("</svg>")
    return "\n".join(out)


def wordmark_txt(text: str) -> str:
    rows = [" ".join(G[ch][r] for ch in text).replace("#", "\u2588").rstrip() for r in range(FH)]
    pw = width_cells(text)
    if pw >= len(TAGLINE):
        lead, tag = "", " " * 14 + TAGLINE
    else:   # a short wordmark sits centred over the tagline
        lead, tag = " " * ((len(TAGLINE) - pw) // 2), TAGLINE
    return "\n".join((lead + r).rstrip() for r in rows) + "\n\n" + tag + "\n"


def render(text: str = TEXT, name: str = NAME) -> dict[str, str]:
    return {
        f"{NAME}-logo.svg": logo_svg(text, name),
        f"{NAME}-server-banner.svg": banner_svg(text),
        f"{NAME}-welcome.svg": welcome_svg(text, name),
        f"{NAME}-wordmark.txt": wordmark_txt(text),
    }


def main() -> None:
    for fname, body in render().items():
        (HERE / fname).write_text(body, encoding="utf-8")
        print(f"wrote {fname}")


if __name__ == "__main__":
    sys.exit(main())

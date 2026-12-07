#!/usr/bin/env python3
"""Build an animated spider overlay using GitHub's real contribution graph."""
import html
import re
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

USERNAME = "ACEkavish"
URL = f"https://github.com/{USERNAME}"
COLORS = {
    "light": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
    "dark": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
}

class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_calendar = False
        self.svg_attrs = {}
        self.cells = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "svg" and "js-calendar-graph-svg" in attrs.get("class", ""):
            self.in_calendar = True
            self.svg_attrs = attrs
        elif tag == "rect" and self.in_calendar and "data-date" in attrs and "data-level" in attrs:
            self.cells.append(attrs)

    def handle_endtag(self, tag):
        if tag == "svg" and self.in_calendar:
            self.in_calendar = False

request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(request, timeout=30) as response:
    page = response.read().decode("utf-8", "replace")

parser = CalendarParser()
parser.feed(page)
if not parser.cells:
    raise SystemExit("Could not find GitHub contribution cells. The profile page markup may have changed.")

view_box = parser.svg_attrs.get("viewBox", "0 0 828 128")
parts = [float(v) for v in view_box.split()]
min_x, min_y, width, height = parts
rects = []
for cell in parser.cells:
    try:
        x, y = float(cell["x"]), float(cell["y"])
        w, h = float(cell.get("width", 10)), float(cell.get("height", 10))
        level = max(0, min(4, int(cell["data-level"])))
        date = html.escape(cell["data-date"], quote=True)
        rects.append((x, y, w, h, level, date))
    except (KeyError, ValueError):
        continue

if not rects:
    raise SystemExit("Contribution graph was found, but no valid contribution cells were parsed.")

left = min(r[0] for r in rects)
right = max(r[0] + r[2] for r in rects)
top = min(r[1] for r in rects)
bottom = max(r[1] + r[3] for r in rects)
pad = 24
out_w = right - left + pad * 2
out_h = bottom - top + pad * 2 + 12
spider_y = pad + top - 10
start_x = pad + left
end_x = pad + right

for theme, palette in COLORS.items():
    squares = []
    for x, y, w, h, level, date in rects:
        squares.append(
            f'<rect x="{x-left+pad:.1f}" y="{y-top+pad:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'rx="2" fill="{palette[level]}" data-date="{date}" data-level="{level}"/>'
        )
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {out_w:.1f} {out_h:.1f}" role="img" aria-labelledby="title">
<title id="title">{USERNAME}'s real GitHub contribution calendar with an animated spider</title>
<rect width="100%" height="100%" fill="{'#0d1117' if theme == 'dark' else '#ffffff'}" rx="8"/>
<g>{''.join(squares)}</g>
<path d="M {start_x:.1f} {spider_y:.1f} C {out_w*.28:.1f} {spider_y-18:.1f}, {out_w*.68:.1f} {spider_y+8:.1f}, {end_x:.1f} {spider_y-5:.1f}" fill="none" stroke="#58a6ff" stroke-width="1.3" stroke-dasharray="3 4" opacity=".55"/>
<g>
  <animateMotion dur="16s" repeatCount="indefinite" rotate="auto" path="M {start_x:.1f} {spider_y:.1f} C {out_w*.28:.1f} {spider_y-18:.1f}, {out_w*.68:.1f} {spider_y+8:.1f}, {end_x:.1f} {spider_y-5:.1f}"/>
  <g stroke="#ff4057" stroke-width="2.2" stroke-linecap="round" fill="none">
    <path d="M-4 -3L-12 -10M-5 0L-14 -1M-4 3L-12 10M4 -3L12 -10M5 0L14 -1M4 3L12 10"/>
  </g>
  <ellipse cx="0" cy="0" rx="5.2" ry="6.5" fill="#e62435"/>
  <circle cx="0" cy="-6" r="4.2" fill="#ff4057"/>
  <circle cx="-1.5" cy="-7" r="0.8" fill="#fff"/><circle cx="1.5" cy="-7" r="0.8" fill="#fff"/>
</g>
</svg>'''
    Path(f"dist/spider-contribution-{theme}.svg").write_text(svg, encoding="utf-8")

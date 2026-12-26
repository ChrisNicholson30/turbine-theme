"""The small-size Turbine mark as SVG: the icon's rotor with fewer blades and no housing.

    python3 art/mark.py > site/assets/mark.svg
"""
from math import cos, pi, sin

BLADES, R0, R1, SWEEP = 7, 21.0, 49.5, 1.12   # on a 100-unit canvas, sweep in radians
LEAD, TRAIL = 0.36, 0.30                      # half-width of a blade at the root, radians


def pt(r: float, a: float) -> str:
    return f"{50 + r * cos(a):.2f} {50 + r * sin(a):.2f}"


def blade(a: float) -> str:
    n, edge = 14, []
    for side in (1, -1):
        row = []
        for i in range(n + 1):
            t = i / n
            half = (LEAD if side > 0 else -TRAIL) * (1 - t ** 1.7)
            row.append(pt(R0 + (R1 - R0) * t, a + SWEEP * t ** 1.05 + half))
        edge += row if side > 0 else row[::-1]
    return "M" + "L".join(edge) + f"A{R0} {R0} 0 0 1 {edge[0]}Z"   # root follows the hub


blades = "".join(blade(2 * pi * i / BLADES) for i in range(BLADES))
print(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
<defs><radialGradient id="o" gradientUnits="userSpaceOnUse" cx="50" cy="50" r="50">
<stop offset=".4" stop-color="#8fd0ff"/><stop offset=".58" stop-color="#4a86ee"/><stop offset=".76" stop-color="#a878f0"/><stop offset=".95" stop-color="#eebb62"/>
</radialGradient></defs>
<circle cx="50" cy="50" r="50" fill="#0b0b0d"/>
<path fill="url(#o)" d="{blades}"/>
<circle cx="50" cy="50" r="17.5" fill="#ff6a1f"/>
</svg>''')

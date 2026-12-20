#!/usr/bin/env python3
"""Offline KDP paperback prepress checker (spine, gutter, cover canvas).

Built while auditing BookTemplatesPro (https://www.booktemplatespro.com),
whose free calculator publishes its calipers: cream 0.0025 in/page,
white 0.00225 in/page, groundwood 0.00235 in/page, 0.125 in bleed, and a
0.5 in minimum inside gutter for 151-300 page books. This tool reproduces
that arithmetic independently so an author can check a template package's
numbers before buying or uploading, and emits the LaTeX geometry / TikZ
cover dimensions those numbers imply.

No network, no dependencies. Always confirm final dimensions in Amazon
KDP's own Print Previewer; KDP's published white-paper caliper is
0.002252 in/page, a rounding difference of about 0.02 mm on a 300-page
spine versus the 0.00225 figure used here.
"""

import argparse
import json
import sys

# Inches of spine width per page, as published by the BookTemplatesPro
# calculator (cream / white / groundwood).
CALIPER_IN_PER_PAGE = {
    "cream": 0.0025,
    "white": 0.00225,
    "groundwood": 0.00235,
}

BLEED_IN = 0.125
MM_PER_IN = 25.4

# Amazon KDP minimum inside (gutter) margin by page count, inches.
GUTTER_TABLE = [
    (150, 0.375),
    (300, 0.5),
    (500, 0.625),
    (700, 0.75),
    (828, 0.875),
]

KDP_MIN_PAGES = 24
KDP_MAX_PAGES = 828
SPINE_TEXT_MIN_PAGES = 79  # below this KDP does not print spine text


def gutter_min_in(pages: int) -> float:
    for limit, gutter in GUTTER_TABLE:
        if pages <= limit:
            return gutter
    return GUTTER_TABLE[-1][1]


def check(pages: int, paper: str, trim_w_in: float, trim_h_in: float) -> dict:
    if paper not in CALIPER_IN_PER_PAGE:
        raise ValueError(f"unknown paper {paper!r}; choose from {sorted(CALIPER_IN_PER_PAGE)}")
    if pages <= 0:
        raise ValueError("pages must be positive")
    if trim_w_in <= 0 or trim_h_in <= 0:
        raise ValueError("trim dimensions must be positive")

    spine_in = pages * CALIPER_IN_PER_PAGE[paper]
    gutter_in = gutter_min_in(pages)
    # BookTemplatesPro recommends 22-23 mm inside margin for 151-300 pages
    # (ergonomics beyond KDP's 12.7 mm floor); scale the same headroom
    # ratio for other bands, capped so text width stays usable.
    recommended_gutter_mm = min(26.0, gutter_in * MM_PER_IN * 1.75)
    cover_w_in = BLEED_IN + trim_w_in + spine_in + trim_w_in + BLEED_IN
    cover_h_in = BLEED_IN + trim_h_in + BLEED_IN

    warnings = []
    if pages < KDP_MIN_PAGES:
        warnings.append(f"KDP paperbacks need at least {KDP_MIN_PAGES} pages.")
    if pages > KDP_MAX_PAGES:
        warnings.append(f"KDP paperbacks cap at {KDP_MAX_PAGES} pages for this trim/paper class.")
    if pages < SPINE_TEXT_MIN_PAGES:
        warnings.append("Spine is too thin for spine text on KDP (needs 79+ pages).")
    if pages % 2 == 1:
        warnings.append("Odd page count: KDP pads to an even count; spine uses the padded count.")

    return {
        "pages": pages,
        "paper": paper,
        "caliper_in_per_page": CALIPER_IN_PER_PAGE[paper],
        "spine_in": round(spine_in, 4),
        "spine_mm": round(spine_in * MM_PER_IN, 2),
        "gutter_min_in": gutter_in,
        "gutter_min_mm": round(gutter_in * MM_PER_IN, 2),
        "gutter_recommended_mm": round(recommended_gutter_mm, 1),
        "bleed_in": BLEED_IN,
        "trim_in": [trim_w_in, trim_h_in],
        "cover_canvas_in": [round(cover_w_in, 4), round(cover_h_in, 4)],
        "cover_canvas_mm": [round(cover_w_in * MM_PER_IN, 2), round(cover_h_in * MM_PER_IN, 2)],
        "warnings": warnings,
    }


def latex_geometry(result: dict) -> str:
    trim_w, trim_h = result["trim_in"]
    inner_mm = result["gutter_recommended_mm"]
    return (
        "% Interior geometry implied by the check above\n"
        f"\\usepackage[paperwidth={trim_w:.3f}in,paperheight={trim_h:.3f}in,\n"
        f"  inner={inner_mm:.1f}mm,outer=16mm,top=18mm,bottom=18mm]{{geometry}}\n"
        f"% Cover canvas (bleed + back + spine + front + bleed): "
        f"{result['cover_canvas_in'][0]:.4f}in x {result['cover_canvas_in'][1]:.4f}in\n"
        f"% Spine: {result['spine_in']:.4f}in ({result['spine_mm']:.2f}mm) "
        f"for {result['pages']} pages on {result['paper']} paper"
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pages", type=int, required=True)
    parser.add_argument("--paper", choices=sorted(CALIPER_IN_PER_PAGE), default="cream")
    parser.add_argument("--trim", default="6x9", help="trim size in inches, e.g. 6x9 or 5.5x8.5")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of text")
    args = parser.parse_args(argv)

    try:
        trim_w, trim_h = (float(part) for part in args.trim.lower().split("x"))
        result = check(args.pages, args.paper, trim_w, trim_h)
    except ValueError as exc:
        parser.error(str(exc))

    if args.json:
        print(json.dumps(result, indent=2))
        return 0

    print(f"Pages: {result['pages']}  Paper: {result['paper']}  Trim: {args.trim} in")
    print(f"Spine: {result['spine_in']} in ({result['spine_mm']} mm)")
    print(
        f"Inside gutter: KDP minimum {result['gutter_min_in']} in "
        f"({result['gutter_min_mm']} mm); recommended {result['gutter_recommended_mm']} mm"
    )
    print(
        f"Cover canvas with bleed: {result['cover_canvas_in'][0]} x "
        f"{result['cover_canvas_in'][1]} in "
        f"({result['cover_canvas_mm'][0]} x {result['cover_canvas_mm'][1]} mm)"
    )
    for warning in result["warnings"]:
        print(f"WARNING: {warning}")
    print()
    print(latex_geometry(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Convert SVG → PNG for WeChat article covers and inline illustrations."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cairosvg import svg2png


def main() -> int:
    p = argparse.ArgumentParser(description="SVG to PNG for wechat-article-writer")
    p.add_argument("svg", type=Path, help="Input .svg path")
    p.add_argument("png", type=Path, nargs="?", help="Output .png path (default: same stem)")
    p.add_argument("--width", type=int, default=None, help="Output width in px")
    p.add_argument("--height", type=int, default=None, help="Output height in px")
    p.add_argument("--scale", type=float, default=2.0, help="Scale factor when width/height omitted (default 2)")
    args = p.parse_args()

    svg = args.svg
    if not svg.is_file():
        print(f"missing svg: {svg}", file=sys.stderr)
        return 1

    out = args.png or svg.with_suffix(".png")
    out.parent.mkdir(parents=True, exist_ok=True)

    kwargs = {"write_to": str(out)}
    if args.width is not None:
        kwargs["output_width"] = args.width
    if args.height is not None:
        kwargs["output_height"] = args.height
    if args.width is None and args.height is None:
        kwargs["scale"] = args.scale

    svg2png(url=str(svg), **kwargs)
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

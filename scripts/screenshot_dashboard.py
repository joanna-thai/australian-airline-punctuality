"""Capture light and dark screenshots of dashboards/benchmark.html for the README.

Uses a locally installed Chrome, Chromium or Edge in headless mode (no extra Python
dependencies), then trims the empty page background below the content.

    uv run python scripts/screenshot_dashboard.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

from groundtruth.paths import DASHBOARDS_DIR, FIGURES_DIR

WIDTH, HEIGHT, SCALE = 1440, 2000, 2
CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def find_browser() -> str:
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        if found := shutil.which(name):
            return found
    for path in CANDIDATES:
        if Path(path).exists():
            return path
    sys.exit("No Chrome, Chromium or Edge found. Install one or set CHROME=/path/to/browser.")


def trim_bottom(path: Path, padding: int = 32 * SCALE) -> None:
    """Crop away the uniform page background below the last row of content."""
    img = Image.open(path).convert("RGB")
    background = Image.new("RGB", img.size, img.getpixel((img.width - 1, img.height - 1)))
    bbox = ImageChops.difference(img, background).getbbox()
    if bbox:
        img = img.crop((0, 0, img.width, min(img.height, bbox[3] + padding)))
    # 256-colour palette: visually identical for a flat UI, about half the file size.
    img.quantize(colors=256, method=Image.Quantize.MEDIANCUT).save(path, optimize=True)


def capture(browser: str, out: Path, dark: bool) -> None:
    with tempfile.TemporaryDirectory() as profile:
        args = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--force-device-scale-factor={SCALE}",
            f"--window-size={WIDTH},{HEIGHT}",
            "--virtual-time-budget=15000",
            f"--user-data-dir={profile}",
            f"--screenshot={out}",
        ]
        if dark:
            args.append("--force-dark-mode")
        args.append((DASHBOARDS_DIR / "benchmark.html").resolve().as_uri())
        subprocess.run(args, check=True, capture_output=True)
    trim_bottom(out)
    print(f"wrote {out.relative_to(FIGURES_DIR.parent.parent)} ({out.stat().st_size // 1024} KB)")


def main() -> None:
    browser = os.environ.get("CHROME") or find_browser()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    capture(browser, FIGURES_DIR / "dashboard_light.png", dark=False)
    capture(browser, FIGURES_DIR / "dashboard_dark.png", dark=True)


if __name__ == "__main__":
    main()

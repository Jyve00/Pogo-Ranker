"""Unit tests for the coordinate conversion logic.

These verify the pixel->point conversion math, which is the core of the
coordinate fix. They don't require the iPhone Mirroring window to be open.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from vision.coordinates import pixel_to_point, get_pixel_scale_factor


def test_pixel_to_point_retina():
    # On a 2x retina display, pixel (3024, 1964) -> point (1512, 982)
    x, y = pixel_to_point(3024, 1964, 2.0)
    assert x == 1512.0, f"Expected 1512.0, got {x}"
    assert y == 982.0, f"Expected 982.0, got {y}"
    print("✓ retina pixel->point conversion")


def test_pixel_to_point_non_retina():
    # On a 1x non-retina display, pixel (1512, 982) -> point (1512, 982)
    x, y = pixel_to_point(1512, 982, 1.0)
    assert x == 1512.0, f"Expected 1512.0, got {x}"
    assert y == 982.0, f"Expected 982.0, got {y}"
    print("✓ non-retina pixel->point conversion")


def test_pixel_to_point_phone_window():
    # Phone window is at points X=1100..1506. A screenshot pixel at
    # (2200, 96) should map to point (1100, 48) on a 2x display.
    x, y = pixel_to_point(2200, 96, 2.0)
    assert x == 1100.0, f"Expected 1100.0, got {x}"
    assert y == 48.0, f"Expected 48.0, got {y}"
    print("✓ phone window pixel->point mapping")


def test_get_pixel_scale_factor():
    scale = get_pixel_scale_factor()
    assert scale == 2.0, f"Expected 2.0, got {scale}"
    print(f"✓ pixel scale factor detected: {scale}")


if __name__ == "__main__":
    test_pixel_to_point_retina()
    test_pixel_to_point_non_retina()
    test_pixel_to_point_phone_window()
    test_get_pixel_scale_factor()
    print("\n=== All coordinate tests passed ===")

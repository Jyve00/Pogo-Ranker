"""
Coordinate conversion for retina (HiDPI) displays.

The core problem on a retina Mac:
- Screen Recording / Quartz window bounds (kCGWindowBounds) are in POINTS
  (the scaled "user" coordinate system).
- screencapture -R captures in DEVICE PIXELS (2x the points on a retina display).
- Quartz mouse events (kCGEventLeftMouseDown) are posted in POINTS.

Mixing these units is the usual cause of off-target clicks. This module
establishes a single source of truth for the display scale and converts
between the coordinate systems cleanly.

Hard rules:
- This module is pure math. It never sends events or captures the screen.
- All conversions are exact (float); rounding happens at the edge (capture/click).
"""

from __future__ import annotations

import Quartz
from typing import Tuple


def display_scale() -> float:
    """Return the display scale factor (device pixels per point).

    On a retina display this is 2.0; on a non-retina display it is 1.0.
    Computed from the active display mode's pixel dimensions divided by
    the CGDisplayPixels* (user-space) dimensions.
    """
    mode = Quartz.CGDisplayCopyDisplayMode(Quartz.CGMainDisplayID())
    if mode is None:
        return 1.0
    try:
        px_w = Quartz.CGDisplayModeGetPixelWidth(mode)
        px_h = Quartz.CGDisplayModeGetPixelHeight(mode)
        user_w = Quartz.CGDisplayPixelsWide(Quartz.CGMainDisplayID())
        user_h = Quartz.CGDisplayPixelsHigh(Quartz.CGMainDisplayID())
        if user_w <= 0 or user_h <= 0:
            return 1.0
        return px_w / user_w
    finally:
        Quartz.CGDisplayModeRelease(mode)


def device_to_point(pixel_x: float, pixel_y: float, scale: float) -> Tuple[float, float]:
    """Convert a device-pixel coordinate to a point (user-space) coordinate."""
    return (pixel_x / scale, pixel_y / scale)


def point_to_device(point_x: float, point_y: float, scale: float) -> Tuple[float, float]:
    """Convert a point (user-space) coordinate to a device-pixel coordinate."""
    return (point_x * scale, point_y * scale)


def window_rel_to_screen(
    rel_x: float, rel_y: float, window_x: float, window_y: float, scale: float
) -> Tuple[float, float]:
    """
    Convert a coordinate that is relative to a window's top-left (in device
    pixels, as detected in a captured image) into an absolute screen point.

    rel_x, rel_y: position within the window image, in DEVICE PIXELS
    window_x, window_y: window's absolute origin in POINTS (kCGWindowBounds)
    scale: device pixels per point

    Returns: absolute screen coordinates in POINTS (safe for Quartz events).
    """
    abs_px = window_x + rel_x / scale
    abs_py = window_y + rel_y / scale
    return (abs_px, abs_py)


def screen_to_window_rel(
    abs_x: float, abs_y: float, window_x: float, window_y: float, scale: float
) -> Tuple[float, float]:
    """Inverse of window_rel_to_screen.

    abs_x, abs_y: absolute screen coordinates in POINTS
    Returns: position relative to the window's top-left, in DEVICE PIXELS.
    """
    rel_px = (abs_x - window_x) * scale
    rel_py = (abs_y - window_y) * scale
    return (rel_px, rel_py)


def round_screen(point_x: float, point_y: float) -> Tuple[int, int]:
    """Round screen points to the nearest integer pixel for event posting."""
    return (int(round(point_x)), int(round(point_y)))


def test_display_scale():
    s = display_scale()
    assert s == 2.0, f"expected 2.0, got {s}"
    print(f"✓ display_scale = {s}")


def test_device_to_point():
    assert device_to_point(812, 1788, 2.0) == (406.0, 894.0)
    assert device_to_point(0, 0, 2.0) == (0.0, 0.0)
    print("✓ device_to_point passed")


def test_point_to_device():
    assert point_to_device(406.0, 894.0, 2.0) == (812.0, 1788.0)
    print("✓ point_to_device passed")


def test_window_rel_to_screen():
    # Window at point origin (1100, 48), scale 2.0.
    # A detection at device pixel (200, 100) -> absolute point.
    ax, ay = window_rel_to_screen(200, 100, 1100, 48, 2.0)
    # abs point = window_point + rel_pixel/scale = 1100 + 100, 48 + 50
    assert ax == 1200.0, ax
    assert ay == 98.0, ay
    print("✓ window_rel_to_screen passed")


def test_screen_to_window_rel_roundtrip():
    window_x, window_y, scale = 1100, 48, 2.0
    # Absolute screen point (1200, 98) -> relative device pixel within window.
    rel_px, rel_py = screen_to_window_rel(1200.0, 98.0, window_x, window_y, scale)
    assert rel_px == 200.0, rel_px
    assert rel_py == 100.0, rel_py
    print("✓ screen_to_window_rel passed")


def test_round_screen():
    assert round_screen(100.4, 200.6) == (100, 201)
    print("✓ round_screen passed")


if __name__ == "__main__":
    test_display_scale()
    test_device_to_point()
    test_point_to_device()
    test_window_rel_to_screen()
    test_screen_to_window_rel_roundtrip()
    test_round_screen()
    print("\n=== All coordinate tests passed ===")

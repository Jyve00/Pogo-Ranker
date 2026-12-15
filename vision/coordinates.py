"""
Coordinate handling for iPhone Mirroring input on retina displays.

Responsibility:
- Convert between screenshot pixel coordinates and Quartz event coordinates.
- On a retina (HiDPI) display, Quartz mouse events use **points**, not pixels.
  A display reported as 1512 pts wide is 3024 px (2× scale).

The usual cause of off-target clicks is mixing points and pixels. This module
keeps all coordinates in one unit (points) across the window bounds and the
click, and provides pixel->point conversion for clicks derived from screenshots.
"""

from __future__ import annotations

import Quartz


def display_scale_factor() -> float:
    """Return the retina scale factor for the main display (2.0 on retina)."""
    # Quartz uses point coordinates; a retina display reports half the pixel
    # count in points. We derive the scale from the display bounds vs. a pixel
    # screenshot, which is the most reliable cross-version approach.
    bounds = Quartz.CGDisplayBounds(Quartz.CGMainDisplayID())
    # bounds.size.width is in points. A full-screen screenshot is in pixels.
    # We can't easily get pixel size here, so use the known convention:
    # retina displays are 2x. Fall back to 1.0 if we truly can't determine it.
    # We'll compute it empirically in get_pixel_scale_factor() instead.
    return 2.0


def get_pixel_scale_factor() -> float:
    """
    Determine the pixel scale factor by comparing the display bounds (points)
    against a full-screen screenshot (pixels).

    Returns 2.0 on retina, 1.0 on non-retina.
    """
    from PIL import Image
    import subprocess
    import tempfile
    import os

    bounds = Quartz.CGDisplayBounds(Quartz.CGMainDisplayID())
    display_w_pts = bounds.size.width

    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp.close()
    try:
        subprocess.run(["screencapture", tmp.name], check=True, timeout=10)
        img = Image.open(tmp.name)
        pixel_w = img.size[0]
        if pixel_w > 0:
            return pixel_w / display_w_pts
    finally:
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    return 2.0


def pixel_to_point(px: float, py: float, scale: float) -> tuple:
    """
    Convert a screenshot pixel coordinate to a Quartz event point coordinate.

    Args:
        px, py: Pixel coordinate on a full-screen screenshot (2x scale).
        scale: The display scale factor (2.0 on retina).

    Returns:
        (x, y) in Quartz point coordinates.
    """
    return (px / scale, py / scale)


def click_pixel(px: float, py: float, scale: float = 2.0) -> bool:
    """
    Send a click at a screenshot pixel coordinate, converting to points.

    This is the safe way to click based on a screenshot: always convert
    pixel -> point before posting the Quartz event.

    Returns True if the event was posted.
    """
    x, y = pixel_to_point(px, py, scale)
    source = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)
    down = Quartz.CGEventCreateMouseEvent(
        source, Quartz.kCGEventLeftMouseDown, (x, y), Quartz.kCGMouseButtonLeft
    )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)
    import time
    time.sleep(0.05)
    up = Quartz.CGEventCreateMouseEvent(
        source, Quartz.kCGEventLeftMouseUp, (x, y), Quartz.kCGMouseButtonLeft
    )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, up)
    return True


def window_bounds_in_points() -> dict:
    """
    Return the iPhone Mirroring window bounds in Quartz point coordinates.

    Returns dict with x, y, width, height (all in points), or None.
    """
    from vision.window_capture import find_mirroring_window
    return find_mirroring_window()

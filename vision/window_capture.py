"""
Window discovery and screen capture for iPhone Mirroring on macOS.

Responsibility (future):
- Locate the "iPhone Mirroring" window by title pattern.
- Capture only that window region using Quartz/screencapture.
- Handle Screen Recording and Accessibility permission checks with clear setup instructions.

Hard rules: read-only capture only, never interact with anything outside the mirroring window.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

import Quartz


# Window title pattern from config.toml
WINDOW_TITLE_PATTERN = "iPhone Mirroring"


def check_screen_recording_permission() -> bool:
    """
    Check if the current process has Screen Recording permission.
    
    Returns True if granted, False otherwise.
    """
    # Try to capture a small region; if it fails, permission is missing
    try:
        # Attempt a tiny capture (1x1 pixel at origin)
        img = Quartz.CGDisplayCreateImage(Quartz.CGMainDisplayID())
        if img is None:
            return False
        return True
    except Exception:
        return False


def check_accessibility_permission() -> bool:
    """
    Check if the current process has Accessibility permission.
    
    Returns True if granted, False otherwise.
    """
    # Try to query accessibility API
    try:
        system_wide_element = Quartz.AXIsProcessTrusted()
        return system_wide_element
    except Exception:
        return False


def print_permission_instructions() -> None:
    """Print clear setup instructions for missing permissions."""
    print("\n=== PERMISSION SETUP REQUIRED ===\n")
    print("This script needs two macOS permissions:\n")
    print("1. Screen Recording:")
    print("   System Settings → Privacy & Security → Screen Recording")
    print("   Enable your terminal app (Terminal.app, iTerm, etc.)\n")
    print("2. Accessibility:")
    print("   System Settings → Privacy & Security → Accessibility")
    print("   Enable your terminal app\n")
    print("After granting permissions, restart your terminal and try again.\n")


def find_mirroring_window() -> Optional[dict]:
    """
    Find the iPhone Mirroring window on macOS.
    
    Returns a dict with window info:
      {id, title, x, y, width, height}
    Returns None if not found.
    """
    # List all windows using Quartz
    window_list = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionAll,
        Quartz.kCGNullWindowID
    )
    
    for window in window_list:
        title = window.get("kCGWindowName", "")
        if WINDOW_TITLE_PATTERN.lower() in title.lower():
            bounds = window.get("kCGWindowBounds", {})
            return {
                "id": window.get("kCGWindowNumber"),
                "title": title,
                "x": bounds.get("X", 0),
                "y": bounds.get("Y", 0),
                "width": bounds.get("Width", 0),
                "height": bounds.get("Height", 0),
            }
    
    return None


def capture_window(window_info: dict, output_path: Path) -> bool:
    """
    Capture the specified window region and save to output_path.
    
    Uses screencapture command-line tool with window ID.
    Returns True on success, False on failure.
    """
    # iPhone Mirroring uses a special window type that screencapture -l (by ID)
    # cannot capture ("could not create image from window"). Capture the window
    # by its rectangle bounds instead, which works reliably.
    x = window_info["x"]
    y = window_info["y"]
    width = window_info["width"]
    height = window_info["height"]

    # screencapture -R x,y,width,height captures a rectangular region in DEVICE
    # PIXELS. On a retina display kCGWindowBounds reports POINTS, so we scale the
    # rectangle up to pixel dimensions using the display scale factor.
    try:
        from control.coordinate import display_scale
        scale = display_scale()
    except Exception:
        scale = 1.0

    rx, ry = x * scale, y * scale
    rw, rh = width * scale, height * scale
    region = f"{int(round(rx))},{int(round(ry))},{int(round(rw))},{int(round(rh))}"

    cmd = ["screencapture", "-R", region, str(output_path)]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if result.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            return True
        else:
            print(f"[error] screencapture failed: {result.stderr}", file=sys.stderr)
            return False
    except subprocess.TimeoutExpired:
        print("[error] screencapture timed out", file=sys.stderr)
        return False
    except Exception as e:
        print(f"[error] {e}", file=sys.stderr)
        return False


def capture_full_screen(output_path: Path) -> bool:
    """
    Capture the full screen and save to output_path.
    
    Fallback if window-specific capture fails.
    Returns True on success, False on failure.
    """
    cmd = ["screencapture", str(output_path)]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return result.returncode == 0
    except Exception:
        return False


def get_window_bounds(window_info: dict) -> tuple:
    """
    Return (x, y, width, height) for the window.
    """
    return (
        window_info["x"],
        window_info["y"],
        window_info["width"],
        window_info["height"],
    )


def crop_window_region(full_screen_path: Path, window_info: dict, output_path: Path) -> bool:
    """
    Crop the window region from a full-screen capture.
    
    Uses PIL/ImageMagick to crop to the window bounds.
    Returns True on success, False on failure.
    """
    try:
        from PIL import Image
        
        img = Image.open(full_screen_path)
        x, y, w, h = get_window_bounds(window_info)
        
        # Crop to window bounds
        cropped = img.crop((x, y, x + w, y + h))
        cropped.save(output_path)
        return True
    except Exception as e:
        print(f"[error] crop failed: {e}", file=sys.stderr)
        return False


def verify_capture(path: Path) -> bool:
    """
    Verify that a capture file exists and is non-empty.
    """
    return path.exists() and path.stat().st_size > 0


def main():
    """Test window discovery and capture."""
    print("=== iPhone Mirroring Window Discovery Test ===\n")
    
    # Check permissions
    print("Checking permissions...")
    screen_rec = check_screen_recording_permission()
    accessibility = check_accessibility_permission()
    
    print(f"  Screen Recording: {'✓ granted' if screen_rec else '✗ missing'}")
    print(f"  Accessibility: {'✓ granted' if accessibility else '✗ missing'}")
    
    if not screen_rec or not accessibility:
        print_permission_instructions()
        sys.exit(1)
    
    # Find mirroring window
    print("\nSearching for iPhone Mirroring window...")
    window = find_mirroring_window()
    
    if window is None:
        print("✗ iPhone Mirroring window not found")
        print("\nMake sure iPhone Mirroring is open on your Mac.")
        sys.exit(1)
    
    print(f"✓ Found window: {window['title']}")
    print(f"  Bounds: ({window['x']}, {window['y']}) {window['width']}x{window['height']}")
    
    # Test capture
    output_dir = Path(__file__).parent / "captures"
    output_dir.mkdir(exist_ok=True)
    
    timestamp = "test_capture"
    window_path = output_dir / f"{timestamp}_window.png"
    full_path = output_dir / f"{timestamp}_full.png"
    
    print(f"\nCapturing window...")
    if capture_window(window, window_path):
        print(f"✓ Window captured: {window_path}")
    else:
        print("✗ Window capture failed, trying full screen...")
        if capture_full_screen(full_path):
            print(f"✓ Full screen captured: {full_path}")
            # Try cropping
            if crop_window_region(full_path, window, window_path):
                print(f"✓ Cropped to window: {window_path}")
            else:
                sys.exit(1)
        else:
            print("✗ Full screen capture also failed")
            sys.exit(1)
    
    # Verify
    if verify_capture(window_path):
        print(f"\n✓ Capture verified: {window_path}")
        print(f"  Size: {window_path.stat().st_size} bytes")
    else:
        print("\n✗ Capture verification failed")
        sys.exit(1)


if __name__ == "__main__":
    main()

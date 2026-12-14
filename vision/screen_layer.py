"""
Screen layer integration: capture + OCR + calibration.

This module ties together window capture, input events, OCR, and calibration.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from vision.window_capture import (
    find_mirroring_window,
    capture_window,
    check_screen_recording_permission,
    check_accessibility_permission,
)
from vision.ocr_vision import ocr_with_vision, extract_pokemon_info
from control.calibrate import calibrate_regions, load_regions


def capture_and_ocr(output_dir: Path = None) -> tuple:
    """
    Capture the mirroring window and run OCR.
    
    Returns:
        (capture_path, extracted_text, pokemon_info)
    """
    if output_dir is None:
        output_dir = Path(__file__).parent / "captures"
    
    output_dir.mkdir(exist_ok=True)
    
    # Find window
    window = find_mirroring_window()
    if window is None:
        raise RuntimeError("iPhone Mirroring window not found")
    
    # Capture
    timestamp = "capture"
    capture_path = output_dir / f"{timestamp}.png"
    
    if not capture_window(window, capture_path):
        raise RuntimeError("Window capture failed")
    
    # OCR
    text = ocr_with_vision(capture_path)
    if text is None:
        raise RuntimeError("OCR failed")
    
    # Extract info
    info = extract_pokemon_info(text)
    
    return capture_path, text, info


def run_calibration_mode(capture_path: Path, config_path: Path):
    """
    Run calibration mode on a captured image.
    
    Args:
        capture_path: Path to the captured screenshot
        config_path: Path to save the region config
    """
    calibrate_regions(capture_path, config_path)


def test_screen_layer():
    """
    Test the full screen layer: capture + OCR.
    
    Assumes you have manually opened a Pokémon detail screen.
    """
    print("=== Screen Layer Integration Test ===\n")
    print("This test captures the mirroring window and runs OCR.")
    print("Make sure a Pokémon detail screen is open in iPhone Mirroring.\n")
    
    # Check permissions
    print("Checking permissions...")
    screen_rec = check_screen_recording_permission()
    accessibility = check_accessibility_permission()
    
    print(f"  Screen Recording: {'✓ granted' if screen_rec else '✗ missing'}")
    print(f"  Accessibility: {'✓ granted' if accessibility else '✗ missing'}")
    
    if not screen_rec:
        print("\n✗ Screen Recording permission is required.")
        print("\nSetup instructions:")
        print("  System Settings → Privacy & Security → Screen Recording")
        print("  Enable your terminal app")
        sys.exit(1)
    
    # Capture and OCR
    try:
        capture_path, text, info = capture_and_ocr()
        
        print(f"\n✓ Capture successful: {capture_path}")
        print(f"  Size: {capture_path.stat().st_size} bytes")
        
        print(f"\n=== Extracted Text ===")
        print(text)
        
        print(f"\n=== Extracted Pokémon Info ===")
        print(f"  Name: {info['name'] or 'Not found'}")
        print(f"  CP: {info['cp'] or 'Not found'}")
        print(f"  HP: {info['hp'] or 'Not found'}")
        print(f"  Stardust cost: {info['stardust_cost'] or 'Not found'}")
        
        print(f"\n✓ Screen layer test complete")
        
        # Offer calibration
        print(f"\n--- Calibration Mode ---")
        print(f"To define regions for CP, name, HP, stardust cost, and appraisal button:")
        print(f"  1. Run: python control/calibrate.py {capture_path} regions.json")
        print(f"  2. Click and drag to define each region")
        print(f"  3. Click 'Save' when done")
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    test_screen_layer()

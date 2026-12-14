"""
Integration test: capture one Pokémon detail screen and extract info.

This test assumes you have manually opened a Pokémon detail screen
in iPhone Mirroring. It will:
1. Capture the mirroring window
2. Run OCR on the capture
3. Extract and print Pokémon info (name, CP, HP, stardust cost)

No navigation is automated — you must open the screen manually.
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
    print_permission_instructions,
)
from vision.ocr_vision import ocr_with_vision, extract_pokemon_info


def test_single_screen_capture():
    """
    Test capturing and OCR on one manually-opened Pokémon screen.
    """
    print("=== Pokémon Detail Screen Capture Test ===\n")
    print("This test assumes you have manually opened a Pokémon detail screen")
    print("in iPhone Mirroring. No navigation is automated.\n")
    
    # Check permissions
    print("Checking permissions...")
    screen_rec = check_screen_recording_permission()
    accessibility = check_accessibility_permission()
    
    print(f"  Screen Recording: {'✓ granted' if screen_rec else '✗ missing'}")
    print(f"  Accessibility: {'✓ granted' if accessibility else '✗ missing'}")
    
    if not screen_rec:
        print("\n✗ Screen Recording permission is required.")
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
    
    # Capture window
    output_dir = Path(__file__).parent / "captures"
    output_dir.mkdir(exist_ok=True)
    
    timestamp = "pokemon_detail_test"
    capture_path = output_dir / f"{timestamp}.png"
    
    print(f"\nCapturing window...")
    if capture_window(window, capture_path):
        print(f"✓ Window captured: {capture_path}")
        print(f"  Size: {capture_path.stat().st_size} bytes")
    else:
        print("✗ Window capture failed")
        sys.exit(1)
    
    # Run OCR
    print(f"\nRunning OCR on capture...")
    text = ocr_with_vision(capture_path)
    
    if text is None or len(text.strip()) == 0:
        print("✗ OCR failed or returned empty text")
        print("\nThe screen may not contain readable text, or OCR failed.")
        sys.exit(1)
    
    print(f"✓ OCR successful")
    print(f"\n=== Extracted Text ===")
    print(text)
    
    # Extract Pokémon info
    print(f"\n=== Extracted Pokémon Info ===")
    info = extract_pokemon_info(text)
    
    print(f"  Name: {info['name'] or 'Not found'}")
    print(f"  CP: {info['cp'] or 'Not found'}")
    print(f"  HP: {info['hp'] or 'Not found'}")
    print(f"  Stardust cost: {info['stardust_cost'] or 'Not found'}")
    
    print(f"\n✓ Test complete")
    print(f"\nCapture saved to: {capture_path}")
    print(f"You can view the capture to verify OCR accuracy.")


if __name__ == "__main__":
    test_single_screen_capture()

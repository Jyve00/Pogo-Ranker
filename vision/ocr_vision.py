"""
OCR using Apple Vision framework via pyobjc.

Responsibility (future):
- Extract text from screen captures using Apple Vision.
- Read Pokémon names, CP, HP, and stardust cost from detail screens.
- Fallback to Tesseract if Vision fails.

Hard rules: read-only OCR, never interact with anything outside the mirroring window.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import Vision
import Quartz
from Foundation import NSData


def ocr_with_vision(image_path: Path) -> Optional[str]:
    """
    Perform OCR on the image using Apple Vision framework.
    
    Args:
        image_path: Path to the image file
    
    Returns:
        Extracted text, or None if OCR failed
    """
    try:
        # Load image
        image_data = NSData.dataWithContentsOfFile_(str(image_path))
        if image_data is None:
            print(f"[error] Failed to load image: {image_path}", file=sys.stderr)
            return None
        
        # Create image request handler
        request = Vision.VNImageRequestHandler.alloc().initWithData_options_(image_data, None)
        
        # Create text recognition request
        text_request = Vision.VNRecognizeTextRequest.alloc().init()
        text_request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
        text_request.setUsesLanguageCorrection_(True)
        
        # Perform request
        success, error = request.performRequests_error_([text_request], None)
        
        if not success:
            print(f"[error] Vision OCR failed: {error}", file=sys.stderr)
            return None
        
        # Extract results
        results = text_request.results()
        if results is None or len(results) == 0:
            return None
        
        # Combine all text
        text_parts = []
        for observation in results:
            candidate = observation.topCandidates_(1)
            if candidate and len(candidate) > 0:
                text_parts.append(candidate[0].string())
        
        return "\n".join(text_parts)
    
    except Exception as e:
        print(f"[error] Vision OCR exception: {e}", file=sys.stderr)
        return None


def ocr_with_tesseract(image_path: Path) -> Optional[str]:
    """
    Perform OCR on the image using Tesseract (fallback).
    
    Args:
        image_path: Path to the image file
    
    Returns:
        Extracted text, or None if OCR failed
    """
    try:
        import pytesseract
        from PIL import Image
        
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        return text
    
    except Exception as e:
        print(f"[error] Tesseract OCR exception: {e}", file=sys.stderr)
        return None


def extract_pokemon_info(text: str) -> dict:
    """
    Extract Pokémon information from OCR text.
    
    Looks for:
    - Name (usually first line or prominent text)
    - CP (format: "CP 1234" or similar)
    - HP (format: "HP 123" or similar)
    - Stardust cost (format: "1,200" or similar number)
    
    Args:
        text: OCR text from screen capture
    
    Returns:
        dict with keys: name, cp, hp, stardust_cost
    """
    import re
    
    info = {
        "name": None,
        "cp": None,
        "hp": None,
        "stardust_cost": None,
    }
    
    lines = text.split("\n")
    
    # Look for CP
    for line in lines:
        cp_match = re.search(r'CP\s*(\d+)', line, re.IGNORECASE)
        if cp_match:
            info["cp"] = int(cp_match.group(1))
            break
    
    # Look for HP
    for line in lines:
        hp_match = re.search(r'HP\s*(\d+)', line, re.IGNORECASE)
        if hp_match:
            info["hp"] = int(hp_match.group(1))
            break
    
    # Look for stardust cost (usually a number with commas)
    for line in lines:
        dust_match = re.search(r'(\d{1,3}(?:,\d{3})*)', line)
        if dust_match and "stardust" in line.lower():
            info["stardust_cost"] = int(dust_match.group(1).replace(",", ""))
            break
    
    # Name is usually the first non-empty line or prominent text
    for line in lines:
        line = line.strip()
        if line and len(line) > 2 and not line.isdigit():
            # Skip lines that look like stats or buttons
            if not any(keyword in line.lower() for keyword in ["cp", "hp", "attack", "defense", "stamina", "power", "evolve"]):
                info["name"] = line
                break
    
    return info


def test_ocr(image_path: Path):
    """
    Test OCR on a sample image.
    
    Args:
        image_path: Path to test image
    """
    print(f"=== OCR Test: {image_path} ===\n")
    
    if not image_path.exists():
        print(f"✗ Image not found: {image_path}")
        sys.exit(1)
    
    # Try Vision first
    print("Trying Apple Vision OCR...")
    text = ocr_with_vision(image_path)
    
    if text:
        print(f"✓ Vision OCR successful")
        print(f"\nExtracted text:\n{text}")
        
        # Extract Pokémon info
        info = extract_pokemon_info(text)
        print(f"\nExtracted Pokémon info:")
        print(f"  Name: {info['name']}")
        print(f"  CP: {info['cp']}")
        print(f"  HP: {info['hp']}")
        print(f"  Stardust cost: {info['stardust_cost']}")
    else:
        print("✗ Vision OCR failed, trying Tesseract...")
        text = ocr_with_tesseract(image_path)
        
        if text:
            print(f"✓ Tesseract OCR successful")
            print(f"\nExtracted text:\n{text}")
            
            # Extract Pokémon info
            info = extract_pokemon_info(text)
            print(f"\nExtracted Pokémon info:")
            print(f"  Name: {info['name']}")
            print(f"  CP: {info['cp']}")
            print(f"  HP: {info['hp']}")
            print(f"  Stardust cost: {info['stardust_cost']}")
        else:
            print("✗ Both Vision and Tesseract OCR failed")
            sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python ocr_vision.py <image_path>")
        sys.exit(1)
    
    image_path = Path(sys.argv[1])
    test_ocr(image_path)

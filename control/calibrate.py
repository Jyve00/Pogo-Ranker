"""
Calibration mode for defining screen regions.

Responsibility:
- Take a screenshot of the iPhone Mirroring window.
- Let the user click to define regions (CP, name, HP, stardust cost, appraisal button).
- Save regions to a config file for later use.

Hard rules: read-only calibration, never interact with anything outside the mirroring window.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw
import tkinter as tk
from tkinter import Canvas


class RegionCalibrator:
    """Interactive region calibrator using Tkinter."""
    
    def __init__(self, image_path: Path, output_config: Path):
        self.image_path = image_path
        self.output_config = output_config
        self.regions = {}
        self.current_region_name = None
        self.start_x = None
        self.start_y = None
        
    def load_image(self) -> Image:
        """Load the calibration image."""
        return Image.open(self.image_path)
    
    def run(self):
        """Run the interactive calibration."""
        img = self.load_image()
        
        # Create Tkinter window
        root = Tkinter.Tk()
        root.title("Region Calibration - Click to Define Regions")
        
        canvas = Canvas(root, width=img.width, height=img.height)
        canvas.pack()
        
        # Display image on canvas
        self.tk_image = ImageTk.PhotoImage(img)
        canvas.create_image(0, 0, anchor="nw", image=self.tk_image)
        
        # Instructions
        instructions = """
        Calibration Mode:
        1. Click and drag to define a region
        2. Enter the region name when prompted
        3. Repeat for all regions (CP, name, HP, stardust_cost, appraisal_button)
        4. Press 'Save' when done
        
        Regions to define:
        - cp
        - name
        - hp
        - stardust_cost
        - appraisal_button
        """
        
        print(instructions)
        
        # Region selection buttons
        button_frame = Tkinter.Frame(root)
        button_frame.pack()
        
        region_names = ["cp", "name", "hp", "stardust_cost", "appraisal_button"]
        
        for region_name in region_names:
            btn = Tkinter.Button(button_frame, text=region_name, 
                                command=lambda rn=region_name: self.select_region(rn))
            btn.pack(side="left")
        
        save_btn = Tkinter.Button(root, text="Save", command=self.save_regions)
        save_btn.pack()
        
        # Mouse binding for region selection
        canvas.bind("<ButtonPress-1>", self.on_mouse_press)
        canvas.bind("<B1-Motion>", self.on_mouse_drag)
        canvas.bind("<ButtonRelease-1>", self.on_mouse_release)
        
        root.mainloop()
    
    def select_region(self, region_name: str):
        """Select a region to define."""
        self.current_region_name = region_name
        print(f"\nSelect region for: {region_name}")
        print("Click and drag on the image to define the region.")
    
    def on_mouse_press(self, event):
        """Handle mouse press event."""
        self.start_x = event.x
        self.start_y = event.y
    
    def on_mouse_drag(self, event):
        """Handle mouse drag event."""
        # Could draw preview rectangle here
        pass
    
    def on_mouse_release(self, event):
        """Handle mouse release event."""
        if self.current_region_name is None:
            print("Please select a region name first.")
            return
        
        end_x = event.x
        end_y = event.y
        
        # Ensure coordinates are in correct order
        x1 = min(self.start_x, end_x)
        y1 = min(self.start_y, end_y)
        x2 = max(self.start_x, end_x)
        y2 = max(self.start_y, end_y)
        
        # Save region
        self.regions[self.current_region_name] = {
            "x": x1,
            "y": y1,
            "width": x2 - x1,
            "height": y2 - y1,
        }
        
        print(f"✓ Defined region '{self.current_region_name}': ({x1}, {y1}) {x2-x1}x{y2-y1}")
        
        # Reset current region
        self.current_region_name = None
    
    def save_regions(self):
        """Save defined regions to config file."""
        if not self.regions:
            print("No regions defined. Nothing to save.")
            return
        
        # Save to JSON
        with open(self.output_config, "w") as f:
            json.dump(self.regions, f, indent=2)
        
        print(f"\n✓ Regions saved to: {self.output_config}")
        print(f"  Defined {len(self.regions)} regions")
        
        # Close window
        sys.exit(0)


def calibrate_regions(image_path: Path, output_config: Path):
    """
    Run calibration mode on the given image.
    
    Args:
        image_path: Path to the screenshot image
        output_config: Path to save the region config
    """
    print(f"=== Region Calibration ===\n")
    print(f"Image: {image_path}")
    print(f"Output config: {output_config}\n")
    
    if not image_path.exists():
        print(f"✗ Image not found: {image_path}")
        sys.exit(1)
    
    calibrator = RegionCalibrator(image_path, output_config)
    calibrator.run()


def load_regions(config_path: Path) -> dict:
    """
    Load previously saved regions from config file.
    
    Args:
        config_path: Path to the region config file
    
    Returns:
        dict of region definitions
    """
    if not config_path.exists():
        return {}
    
    with open(config_path, "r") as f:
        return json.load(f)


def extract_region(image_path: Path, region_name: str, regions: dict) -> Optional[Image]:
    """
    Extract a specific region from the image.
    
    Args:
        image_path: Path to the source image
        region_name: Name of the region to extract
        regions: Dict of region definitions
    
    Returns:
        PIL Image of the extracted region, or None if region not found
    """
    if region_name not in regions:
        print(f"[error] Region '{region_name}' not found in config", file=sys.stderr)
        return None
    
    region = regions[region_name]
    img = Image.open(image_path)
    
    # Crop to region
    x, y = region["x"], region["y"]
    w, h = region["width"], region["height"]
    
    return img.crop((x, y, x + w, y + h))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python calibrate.py <image_path> <output_config>")
        sys.exit(1)
    
    image_path = Path(sys.argv[1])
    output_config = Path(sys.argv[2])
    
    calibrate_regions(image_path, output_config)

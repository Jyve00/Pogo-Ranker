"""
Mouse/keyboard input control for iPhone Mirroring on macOS.

Responsibility (future):
- Send clicks and swipes into the mirroring window using pyobjc/Quartz events.
- Human-like pacing: random 1.5-4 s delays between actions.
- Global abort hotkey (default Escape) stops immediately.

Note: iPhone Mirroring translates clicks to single taps only.
Use swipe-by-drag for scrolling through Pokémon lists.

HARD RULES:
- Read-only navigation. NEVER power up, evolve, transfer, trade, catch,
  or spend Stardust/Candy/XP.
- Input events are sent to the mirroring window only.
"""

from __future__ import annotations

import random
import time
from typing import Optional

import Quartz


# Pacing config from config.toml
MIN_DELAY = 1.5
MAX_DELAY = 4.0


def random_delay() -> float:
    """Return a random delay between MIN_DELAY and MAX_DELAY seconds."""
    return random.uniform(MIN_DELAY, MAX_DELAY)


def send_click(x: float, y: float, button: str = "left") -> bool:
    """
    Send a click event at screen coordinates (x, y).

    x and y MUST be in POINTS (Quartz user-space), matching how kCGWindowBounds
    reports window positions. On a retina display, device pixels are 2x points,
    so convert with control.coordinate before calling this.

    Note: iPhone Mirroring translates clicks to single taps only.

    Args:
        x: X coordinate in points
        y: Y coordinate in points
        button: "left" or "right"

    Returns True if event was sent successfully.
    """
    # Create event source
    source = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)
    
    # Determine button type
    if button == "left":
        mouse_button = Quartz.kCGEventLeftMouseDown
        mouse_up = Quartz.kCGEventLeftMouseUp
    elif button == "right":
        mouse_button = Quartz.kCGEventRightMouseDown
        mouse_up = Quartz.kCGEventRightMouseUp
    else:
        return False
    
    # Create down event
    down_event = Quartz.CGEventCreateMouseEvent(source, mouse_button, (x, y), mouse_button)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, down_event)
    
    time.sleep(0.05)  # Brief pause between down and up
    
    # Create up event
    up_event = Quartz.CGEventCreateMouseEvent(source, mouse_up, (x, y), mouse_button)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, up_event)
    
    return True


def send_swipe(x1: float, y1: float, x2: float, y2: float, duration: float = 0.3) -> bool:
    """
    Send a swipe (drag) event from (x1, y1) to (x2, y2).
    
    Used for scrolling through Pokémon lists since mirroring
    translates clicks to single taps only.
    
    Args:
        x1, y1: Start coordinates
        x2, y2: End coordinates
        duration: Duration of the swipe in seconds
    
    Returns True if event was sent successfully.
    """
    source = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)
    
    # Create mouse down event
    down_event = Quartz.CGEventCreateMouseEvent(
        source, Quartz.kCGEventLeftMouseDown, (x1, y1), Quartz.kCGMouseButtonLeft
    )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, down_event)
    
    # Animate the swipe
    steps = 10
    delay = duration / steps
    
    for i in range(1, steps + 1):
        # Interpolate position
        t = i / steps
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t
        
        # Create move event
        move_event = Quartz.CGEventCreateMouseEvent(
            source, Quartz.kCGEventLeftMouseDragged, (x, y), Quartz.kCGMouseButtonLeft
        )
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, move_event)
        
        time.sleep(delay)
    
    # Create mouse up event
    up_event = Quartz.CGEventCreateMouseEvent(
        source, Quartz.kCGEventLeftMouseUp, (x2, y2), Quartz.kCGMouseButtonLeft
    )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, up_event)
    
    return True


def send_key(keycode: int) -> bool:
    """
    Send a key event.
    
    Args:
        keycode: macOS key code (e.g., 53 for Escape)
    
    Returns True if event was sent successfully.
    """
    source = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)
    
    # Create key down event
    down_event = Quartz.CGEventCreateKeyboardEvent(source, keycode, True)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, down_event)
    
    time.sleep(0.05)
    
    # Create key up event
    up_event = Quartz.CGEventCreateKeyboardEvent(source, keycode, False)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, up_event)
    
    return True


def send_text(text: str) -> bool:
    """
    Send text as a series of key events.
    
    Note: This is a simple implementation. For complex text input,
    consider using clipboard paste instead.
    
    Args:
        text: Text to send
    
    Returns True if text was sent successfully.
    """
    # For now, just return False as this is a stub
    # Future implementation would map characters to keycodes
    return False


def check_abort_hotkey() -> bool:
    """
    Check if the abort hotkey (Escape) was pressed.
    
    This is a stub; future implementation would use a global hotkey listener.
    
    Returns True if abort was requested.
    """
    # Stub: always return False for now
    return False


def paced_click(x: float, y: float, button: str = "left") -> bool:
    """
    Send a click with human-like pacing delay.
    
    Args:
        x, y: Screen coordinates
        button: "left" or "right"
    
    Returns True if click was sent successfully.
    """
    delay = random_delay()
    time.sleep(delay)
    
    return send_click(x, y, button)


def paced_swipe(x1: float, y1: float, x2: float, y2: float, duration: float = 0.3) -> bool:
    """
    Send a swipe with human-like pacing delay.
    
    Args:
        x1, y1: Start coordinates
        x2, y2: End coordinates
        duration: Swipe duration in seconds
    
    Returns True if swipe was sent successfully.
    """
    delay = random_delay()
    time.sleep(delay)
    
    return send_swipe(x1, y1, x2, y2, duration)


def send_click_window_rel(
    rel_x: float, rel_y: float, window: dict, button: str = "left"
) -> bool:
    """
    Send a click at a position relative to a window's top-left.

    rel_x, rel_y are DEVICE PIXELS measured within a captured image of the
    window. The window's absolute origin (window["x"], window["y"]) comes from
    kCGWindowBounds in POINTS. This converts to an absolute screen POINT and
    posts the event, keeping both units consistent (the fix for off-target
    clicks on retina displays).

    Returns True if the event was posted successfully.
    """
    from control.coordinate import (
        display_scale,
        window_rel_to_screen,
        round_screen,
    )

    scale = display_scale()
    abs_x, abs_y = window_rel_to_screen(
        rel_x, rel_y, window["x"], window["y"], scale
    )
    px, py = round_screen(abs_x, abs_y)
    return send_click(px, py, button)


def test_input_events():
    """
    Test input event generation (without actually sending events).
    
    This is a dry-run test to verify the code compiles and runs.
    """
    print("=== Input Event Test (dry run) ===\n")
    
    print("Testing click event creation...")
    source = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)
    click_event = Quartz.CGEventCreateMouseEvent(
        source, Quartz.kCGEventLeftMouseDown, (100, 100), Quartz.kCGMouseButtonLeft
    )
    print(f"✓ Click event created: {click_event}")
    
    print("\nTesting swipe event creation...")
    down_event = Quartz.CGEventCreateMouseEvent(
        source, Quartz.kCGEventLeftMouseDown, (100, 100), Quartz.kCGMouseButtonLeft
    )
    move_event = Quartz.CGEventCreateMouseEvent(
        source, Quartz.kCGEventLeftMouseDragged, (150, 150), Quartz.kCGMouseButtonLeft
    )
    print(f"✓ Swipe events created: down={down_event}, move={move_event}")
    
    print("\nTesting key event creation...")
    key_event = Quartz.CGEventCreateKeyboardEvent(source, 53, True)  # Escape key
    print(f"✓ Key event created: {key_event}")
    
    print("\n✓ All input event types compile and create successfully")
    print("\nNote: Actual events were NOT sent (dry run only).")
    print("To send real events, ensure Accessibility permission is granted.")


if __name__ == "__main__":
    test_input_events()

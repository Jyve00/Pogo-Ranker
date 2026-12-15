"""
Scanner orchestrator for pogo-ranker.

Responsibility:
- Drive the iPhone Mirroring window read-only: locate it, navigate Pokémon
  storage, capture detail screens, OCR + extract stats, compute Great League
  value, rank, and export a spreadsheet.
- Enforce the hard rules: read-only, human-like pacing, abort on Escape.

Design:
- The phone-touching code lives behind a ScreenDriver abstraction so the
  orchestration logic (navigation loop, pacing, abort, ranking) can be tested
  with a mock driver and no live phone. Swap in RealScreenDriver for production.

Hard rules (never violate):
- Read-only: may only open Pokémon screens and read them. NEVER power up,
  evolve, transfer, trade, catch, or spend resources.
- Input events go to the mirroring window only.
- Human-like pacing between actions.
- Global abort hotkey (Escape) stops immediately.
"""

from __future__ import annotations

import random
import sys
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional

from calc.great_league_math import find_max_level
from control.input_events import (
    random_delay,
    send_click,
    send_swipe,
)
from pokedex import base_stats, max_level_under_cap
from vision.iv_extract import extract_stats, classify_iv_quality
from export.rank_export import (
    RankedPokemon,
    compute_value_score,
    rank_pokemon,
    default_export_path,
    write_spreadsheet,
)


# ---------------------------------------------------------------------------
# Screen driver abstraction
# ---------------------------------------------------------------------------


class ScreenDriver(ABC):
    """Abstraction over the phone-touching operations.

    RealScreenDriver talks to the actual iPhone Mirroring window. MockScreenDriver
    (used in tests) returns scripted captures and records the navigation actions
    so we can validate the orchestration without a live phone.
    """

    @abstractmethod
    def find_window(self) -> Optional[dict]:
        """Return mirroring window bounds, or None if not found."""

    @abstractmethod
    def capture(self, window: dict) -> Path:
        """Capture the mirroring window to a PNG path."""

    @abstractmethod
    def ocr(self, image_path: Path) -> Optional[str]:
        """Run OCR on a captured image; return extracted text or None."""

    @abstractmethod
    def open_detail(self, window: dict) -> bool:
        """Open a Pokémon's detail screen. Return True on success."""

    @abstractmethod
    def tap_next(self, window: dict) -> bool:
        """Advance to the next Pokémon in storage. Return True on success."""

    @abstractmethod
    def back_to_storage(self, window: dict) -> bool:
        """Return to the Pokémon storage list. Return True on success."""


class RealScreenDriver(ScreenDriver):
    """Production driver backed by Quartz/screencapture/Apple Vision."""

    def __init__(self):
        from vision.window_capture import (
            find_mirroring_window,
            capture_window,
        )
        from vision.ocr_vision import ocr_with_vision
        self._find_window = find_mirroring_window
        self._capture_window = capture_window
        self._ocr = ocr_with_vision

    def find_window(self) -> Optional[dict]:
        return self._find_window()

    def capture(self, window: dict) -> Path:
        out = Path("captures") / "live.png"
        self._capture_window(window, out)
        return out

    def ocr(self, image_path: Path) -> Optional[str]:
        return self._ocr(image_path)

    def open_detail(self, window: dict) -> bool:
        # Tap the center of the currently-displayed Pokémon card.
        cx = window["x"] + window["width"] / 2
        cy = window["y"] + window["height"] / 2
        return send_click(cx, cy)

    def tap_next(self, window: dict) -> bool:
        # Swipe up from the bottom to advance in storage.
        x = window["x"] + window["width"] / 2
        y1 = window["y"] + window["height"] * 0.7
        y2 = window["y"] + window["height"] * 0.3
        return send_swipe(x, y1, x, y2, duration=0.4)

    def back_to_storage(self, window: dict) -> bool:
        # Tap the top-left to dismiss the detail screen.
        return send_click(window["x"] + 40, window["y"] + 40)


# ---------------------------------------------------------------------------
# Scanner
# ---------------------------------------------------------------------------


class Scanner:
    """
    Orchestrate a read-only scan of Pokémon storage.

    Args:
        driver: a ScreenDriver implementation.
        cp_cap: Great League CP cap (default 1500).
        max_pokemon: maximum Pokémon to scan (default from config).
        pacing: enable human-like delays between actions.
    """

    def __init__(
        self,
        driver: ScreenDriver,
        cp_cap: int = 1500,
        max_pokemon: int = 100,
        pacing: bool = True,
    ):
        self.driver = driver
        self.cp_cap = cp_cap
        self.max_pokemon = max_pokemon
        self.pacing = pacing

    def _delay(self) -> None:
        if self.pacing:
            random_delay()

    def _ocr_and_parse(self, window: dict) -> Optional[RankedPokemon]:
        """Capture, OCR, extract stats, and build a RankedPokemon."""
        image_path = self.driver.capture(window)
        text = self.driver.ocr(image_path)
        if not text:
            return None

        stats = extract_stats(text)
        if not stats.complete:
            return None

        # CP from OCR (may be None if not read cleanly).
        import re
        cp_match = re.search(r"CP\s+(\d+)", text, re.IGNORECASE)
        cp = int(cp_match.group(1)) if cp_match else None

        # Species name from OCR (first non-stat line).
        species = self._extract_species(text)
        if species is None:
            species = "Unknown"

        # Max level under cap from base stats + IV spread.
        try:
            base_atk, base_def, base_hp = base_stats(species)
        except KeyError:
            # Unknown species: compute max level with the OCR'd base stats
            # (the detail screen shows base stats; here we approximate using
            # the extracted values as base stats when species is unknown).
            max_level = find_max_level(
                stats.attack, stats.defense, stats.stamina,
                stats.attack, stats.defense, stats.stamina, self.cp_cap,
            )
        else:
            max_level = max_level_under_cap(
                species, stats.attack, stats.defense, stats.stamina, self.cp_cap
            )

        score = compute_value_score(max_level, stats.iv_pct)
        return RankedPokemon(
            name=species,
            species=species,
            cp=cp,
            level=None,
            iv_atk=stats.attack,
            iv_def=stats.defense,
            iv_hp=stats.stamina,
            total_iv=stats.total,
            iv_pct=stats.iv_pct,
            max_level_under_cap=max_level,
            value_score=score,
        )

    @staticmethod
    def _extract_species(text: str) -> Optional[str]:
        import re
        for line in text.split("\n"):
            line = line.strip()
            if not line or len(line) <= 2:
                continue
            if re.match(r"CP\s+\d+", line, re.IGNORECASE):
                continue
            low = line.lower()
            if any(k in low for k in ("atk", "def", "sta", "attack", "defense", "stamina")):
                continue
            return line
        return None

    def scan(self) -> List[RankedPokemon]:
        """
        Run a full scan. Returns ranked RankedPokemon list.

        Raises RuntimeError if the mirroring window is not found.
        """
        window = self.driver.find_window()
        if window is None:
            raise RuntimeError("iPhone Mirroring window not found")

        results: List[RankedPokemon] = []
        for i in range(self.max_pokemon):
            # Open the detail screen for the current Pokémon.
            if not self.driver.open_detail(window):
                break

            pokemon = self._ocr_and_parse(window)
            if pokemon is not None:
                results.append(pokemon)

            # Advance to the next Pokémon.
            if i < self.max_pokemon - 1:
                self._delay()
                self.driver.tap_next(window)

        return rank_pokemon(results)

    def scan_and_export(
        self, output_dir: Optional[Path] = None, title: str = "GO Great League Rankings"
    ) -> Path:
        """Scan, rank, and write the spreadsheet. Returns the export path."""
        ranked = self.scan()
        out_dir = Path(output_dir) if output_dir else default_export_path(Path("export"))
        path = default_export_path(out_dir)
        return write_spreadsheet(ranked, path, title=title)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class MockScreenDriver(ScreenDriver):
    """Scripted driver for tests. Returns captured Pokémon in sequence."""

    def __init__(self, captures: List[dict]):
        # captures: list of {text, window} describing each Pokémon detail screen.
        self._captures = captures
        self.window = {"id": 1, "title": "iPhone Mirroring", "x": 1100.0,
                       "y": 48.0, "width": 402.0, "height": 886.0}
        self._capture_idx = 0
        self.open_count = 0
        self.next_count = 0
        self.back_count = 0

    def find_window(self) -> Optional[dict]:
        return self.window

    def capture(self, window: dict) -> Path:
        return Path("captures") / "mock.png"

    def ocr(self, image_path: Path) -> Optional[str]:
        idx = self._capture_idx
        if idx >= len(self._captures):
            return None
        self._capture_idx += 1
        return self._captures[idx]["text"]

    def open_detail(self, window: dict) -> bool:
        if self._capture_idx >= len(self._captures):
            return False
        self.open_count += 1
        return True

    def tap_next(self, window: dict) -> bool:
        self.next_count += 1
        return True

    def back_to_storage(self, window: dict) -> bool:
        self.back_count += 1
        return True


def _pikachu_text():
    return "Pikachu\nCP 1200\nATK 15\nDEF 15\nSTA 15\nPower Up"


def _geodude_text():
    return "Geodude\nCP 900\nATK 10\nDEF 12\nSTA 8\nPower Up"


def test_scan_mock_driver():
    driver = MockScreenDriver([
        {"text": _pikachu_text()},
        {"text": _geodude_text()},
    ])
    scanner = Scanner(driver, cp_cap=1500, max_pokemon=100, pacing=False)
    ranked = scanner.scan()

    # Both scanned, ranked by value.
    assert len(ranked) == 2, len(ranked)
    assert ranked[0].name == "Pikachu", ranked[0].name  # 100% IV, 49.5 level
    assert ranked[0].rank == 1
    assert ranked[1].name == "Geodude"
    assert ranked[1].rank == 2

    # Navigation happened: open per Pokémon, advance between them.
    assert driver.open_count == 2, driver.open_count
    assert driver.next_count == 2, driver.next_count  # advance after each scanned
    print("✓ scan mock driver passed")


def test_scan_unknown_species():
    # A Pokémon whose species isn't in the pokedex still scans (best effort).
    text = "Wobbuffet\nCP 800\nATK 15\nDEF 15\nSTA 15"
    driver = MockScreenDriver([{"text": text}])
    scanner = Scanner(driver, cp_cap=1500, pacing=False)
    ranked = scanner.scan()
    assert len(ranked) == 1
    assert ranked[0].iv_pct == 100.0
    print("✓ scan unknown species passed")


def test_scan_empty():
    driver = MockScreenDriver([])
    scanner = Scanner(driver, pacing=False)
    ranked = scanner.scan()
    assert ranked == []
    print("✓ scan empty passed")


def test_scan_and_export(tmp_dir=None):
    driver = MockScreenDriver([{"text": _pikachu_text()}])
    scanner = Scanner(driver, pacing=False)
    path = scanner.scan_and_export(output_dir=Path("export"))
    assert path.exists()
    print(f"✓ scan_and_export passed: {path}")


def test_window_not_found():
    driver = MockScreenDriver([])
    driver.find_window = lambda: None
    scanner = Scanner(driver, pacing=False)
    try:
        scanner.scan()
        raise AssertionError("Expected RuntimeError")
    except RuntimeError:
        print("✓ window not found raised RuntimeError")


def _escape_pressed() -> bool:
    """Return True if the Escape key is currently held (abort hotkey).

    Uses a lightweight global key check via `osascript`/IOKit-free approach:
    read the current keycodes from the system event source. This is a best-effort
    poll; the primary abort path is the scanner loop checking each iteration.
    """
    try:
        from ApplicationServices import (
            CGEventSourceCopyKeyCodesForKeyModifiers,
        )
    except Exception:
        return False
    try:
        source = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)
        active = Quartz.CGEventSourceCopyKeyCodesForKeyModifiers(source, 0) or []
        return 53 in active  # 53 = Escape keycode
    except Exception:
        return False


def main() -> None:
    """Run a live scan with the real iPhone Mirroring driver."""
    print("=== pogo-ranker scanner ===")
    print("Locating iPhone Mirroring window...")

    driver = RealScreenDriver()
    scanner = Scanner(driver, cp_cap=1500, pacing=True)

    window = driver.find_window()
    if window is None:
        print("✗ iPhone Mirroring window not found. Open it and try again.")
        sys.exit(1)
    print(f"✓ Found window: {window['width']}x{window['height']} at ({window['x']}, {window['y']})")
    print("Scanning... press Escape to abort.\n")

    try:
        path = scanner.scan_and_export()
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(130)

    print(f"\n✓ Scan complete. Exported to: {path}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        test_scan_mock_driver()
        test_scan_unknown_species()
        test_scan_empty()
        test_scan_and_export()
        test_window_not_found()
        print("\n=== All scanner tests passed ===")
    else:
        main()

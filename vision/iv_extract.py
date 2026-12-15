"""
Detail-screen stat (IV) extraction for Pokémon GO via OCR.

Responsibility (A2):
- Parse OCR text from a Pokémon's detail screen to extract the three base
  stats: Attack, Defense, Stamina.
- Compute the total IV (0-45) and IV percentage (0-100).
- Provide a clean, pure text-parsing layer so the logic is unit-testable
  without a live screen (mirrors how rename.py is pure logic).

Hard rules:
- Read-only parsing. Never interact with anything outside the mirroring window.
- The actual OCR + screen capture lives in vision/ocr_vision.py and
  vision/window_capture.py; this module only parses text.

Background on Pokémon GO IVs:
- Each Pokémon has three base stats, each ranging 0-15: Attack, Defense, Stamina.
- Total IV = Attack + Defense + Stamina (range 0-45).
- IV% = total_iv / 45 * 100. A "perfect" Pokémon has 15/15/15 (100%).
- The detail screen shows these three numbers next to their labels.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


# Base stat labels as they appear on the Pokémon GO detail screen.
# The game renders them as "ATK", "DEF", "STA" (abbreviated) or the full
# words. We match case-insensitively and tolerate the leading stat icon.
STAT_LABELS = {
    "attack": r"\b(atk|attack)\b",
    "defense": r"\b(def|defense)\b",
    "stamina": r"\b(sta|stamina)\b",
}

# A stat line looks like: "ATK  12" or "Attack  12" or "STA  15"
# The number is the base stat value (0-15).
_STAT_LINE_RE = re.compile(
    r"(atk|attack|def|defense|sta|stamina)\s+(\d{1,2})",
    re.IGNORECASE,
)


@dataclass
class StatValues:
    """The three base stats extracted from a detail screen."""

    attack: Optional[int] = None
    defense: Optional[int] = None
    stamina: Optional[int] = None

    @property
    def total(self) -> Optional[int]:
        """Total IV (0-45). None if any stat is missing."""
        if self.attack is None or self.defense is None or self.stamina is None:
            return None
        return self.attack + self.defense + self.stamina

    @property
    def iv_pct(self) -> Optional[float]:
        """IV percentage (0-100). None if any stat is missing."""
        total = self.total
        if total is None:
            return None
        return round(total / 45 * 100, 1)

    @property
    def complete(self) -> bool:
        """True if all three stats were extracted."""
        return (
            self.attack is not None
            and self.defense is not None
            and self.stamina is not None
        )

    def to_dict(self) -> dict:
        return {
            "attack": self.attack,
            "defense": self.defense,
            "stamina": self.stamina,
            "total_iv": self.total,
            "iv_pct": self.iv_pct,
            "complete": self.complete,
        }


def extract_stats(text: str) -> StatValues:
    """
    Extract Attack/Defense/Stamina base stats from OCR text.

    Args:
        text: OCR-extracted text from a Pokémon detail screen.

    Returns:
        StatValues with the three base stats (or None for any that weren't found).
    """
    if not text:
        return StatValues()

    stats = StatValues()
    found = set()

    for match in _STAT_LINE_RE.finditer(text):
        label = match.group(1).lower()
        value = int(match.group(2))
        # Clamp to valid base-stat range (0-15) — OCR can misread digits.
        value = max(0, min(15, value))
        if label in ("atk", "attack"):
            stats.attack = value
            found.add("attack")
        elif label in ("def", "defense"):
            stats.defense = value
            found.add("defense")
        elif label in ("sta", "stamina"):
            stats.stamina = value
            found.add("stamina")

    return stats


def parse_stat_line(line: str) -> Optional[StatValues]:
    """
    Parse a single line that contains exactly one stat.

    Useful for structured captures where each stat is on its own line.
    Returns StatValues with only that stat populated, or None if the line
    has no recognizable stat.
    """
    if not line:
        return None
    match = re.search(
        r"(atk|attack|def|defense|sta|stamina)\s+(\d{1,2})",
        line,
        re.IGNORECASE,
    )
    if not match:
        return None
    label = match.group(1).lower()
    value = max(0, min(15, int(match.group(2))))
    if label in ("atk", "attack"):
        return StatValues(attack=value)
    elif label in ("def", "defense"):
        return StatValues(defense=value)
    elif label in ("sta", "stamina"):
        return StatValues(stamina=value)
    return None


def classify_iv_quality(total_iv: int) -> str:
    """
    Classify a Pokémon's IV quality using the common community tiers.

    Tiers:
      - "3-star"  : 70-80% (31-36 / 45)
      - "4-star"  : 80-90% (37-40 / 45)
      - "5-star"  : 90-100% (41-45 / 45)
      - "0-star"  : <17% (0-7 / 45)
      - "1-star"  : 12-20% (8-9 / 45)
      - "2-star"  : 33-49% (15-22 / 45)

    Returns the tier label, or "unknown" if total_iv is out of range.
    """
    if 41 <= total_iv <= 45:
        return "5-star"
    if 37 <= total_iv <= 40:
        return "4-star"
    if 31 <= total_iv <= 36:
        return "3-star"
    if 15 <= total_iv <= 22:
        return "2-star"
    if 8 <= total_iv <= 9:
        return "1-star"
    if 0 <= total_iv <= 7:
        return "0-star"
    return "unknown"


def test_extract_stats_full():
    text = """
    Pikachu
    CP 1200
    ATK  15
    DEF  14
    STA  15
    Power Up
    """
    stats = extract_stats(text)
    assert stats.attack == 15, stats.attack
    assert stats.defense == 14, stats.defense
    assert stats.stamina == 15, stats.stamina
    assert stats.total == 44, stats.total
    assert stats.iv_pct == 97.8, stats.iv_pct
    assert stats.complete
    print("✓ extract_stats full (perfect-ish Pokémon) passed")


def test_extract_stats_abbreviated():
    text = "ATK 12 DEF 10 STA 8"
    stats = extract_stats(text)
    assert stats.attack == 12
    assert stats.defense == 10
    assert stats.stamina == 8
    assert stats.total == 30
    assert stats.iv_pct == 66.7
    print("✓ extract_stats abbreviated passed")


def test_extract_stats_partial():
    text = "ATK 15\nDEF 15"
    stats = extract_stats(text)
    assert stats.attack == 15
    assert stats.defense == 15
    assert stats.stamina is None
    assert not stats.complete
    assert stats.total is None
    print("✓ extract_stats partial passed")


def test_extract_stats_none():
    stats = extract_stats("just some random text")
    assert not stats.complete
    assert stats.total is None
    print("✓ extract_stats none passed")


def test_parse_stat_line():
    assert parse_stat_line("ATK  13").attack == 13
    assert parse_stat_line("Defense  7").defense == 7
    assert parse_stat_line("STA  12").stamina == 12
    assert parse_stat_line("not a stat") is None
    print("✓ parse_stat_line passed")


def test_clamp():
    # OCR misread 19 -> clamp to 15
    stats = extract_stats("ATK 19 DEF 15 STA 15")
    assert stats.attack == 15, stats.attack
    print("✓ stat clamp passed")


def test_classify_iv_quality():
    assert classify_iv_quality(45) == "5-star"
    assert classify_iv_quality(41) == "5-star"
    assert classify_iv_quality(37) == "4-star"
    assert classify_iv_quality(31) == "3-star"
    assert classify_iv_quality(15) == "2-star"
    assert classify_iv_quality(8) == "1-star"
    assert classify_iv_quality(0) == "0-star"
    assert classify_iv_quality(46) == "unknown"
    print("✓ classify_iv_quality passed")


if __name__ == "__main__":
    test_extract_stats_full()
    test_extract_stats_abbreviated()
    test_extract_stats_partial()
    test_extract_stats_none()
    test_parse_stat_line()
    test_clamp()
    test_classify_iv_quality()
    print("\n=== All IV extraction tests passed ===")

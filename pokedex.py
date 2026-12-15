"""
Species base-stats lookup and Great League max-level computation.

Responsibility:
- Map a Pokémon species (by name or National Dex number) to its base stats
  (Attack, Defense, Stamina).
- Compute the highest level a Pokémon can reach under the Great League 1500 CP
  cap for a given IV spread, using calc/great_league_math.

Hard rules:
- Pure data + math. Never interacts with the phone or Niantic servers.
- Base stats come from the Pokémon GO game master (public dataset). The
  runtime scanner reads the base stats directly off the detail screen via OCR;
  this module is the authoritative fallback and the engine for max-level math.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional, Tuple

from calc.great_league_math import calculate_cp_with_ivs, find_max_level

# National Dex number -> (species name, base_atk, base_def, base_hp).
# A compact, commonly-scanned subset used for tests and offline fallback.
# The full set is loaded from data/pokedex.json when present.
_BASE_STATS: Dict[str, Tuple[str, int, int, int]] = {
    "pikachu": ("Pikachu", 112, 96, 70),
    "caterpie": ("Caterpie", 47, 47, 79),
    "geodude": ("Geodude", 106, 118, 113),
    "azumarill": ("Azumarill", 112, 118, 168),
    "esperian": ("Esperian", 126, 94, 149),
    "vulpix": ("Vulpix", 96, 104, 85),
    "abra": ("Abra", 128, 73, 72),
    "machop": ("Machop", 137, 82, 102),
    "bellsprout": ("Bellsprout", 104, 95, 106),
    "tentacruel": ("Tentacruel", 97, 182, 150),
    "slowbro": ("Slowbro", 111, 140, 172),
    "magnemite": ("Magnemite", 118, 128, 72),
    "farfetchd": ("Farfetch'd", 120, 114, 94),
    "doduo": ("Doduo", 106, 96, 92),
    "velorunner": ("VeloRunner", 107, 94, 137),
}

# Dex number -> species key (lowercase)
_DEX_TO_KEY: Dict[int, str] = {
    25: "pikachu",
    10: "caterpie",
    74: "geodude",
    184: "azumarill",
    151: "esperian",
    37: "vulpix",
    63: "abra",
    66: "machop",
    69: "bellsprout",
    91: "tentacruel",
    79: "slowbro",
    81: "magnemite",
    83: "farfetchd",
    84: "doduo",
    133: "velorunner",
}


def load_pokedex(path: Optional[Path] = None) -> Dict[str, Tuple[str, int, int, int]]:
    """
    Load the pokedex from a JSON file if present.

    Expected JSON format: { "pikachu": [112, 96, 70], ... } mapping a species
    key to [base_atk, base_def, base_hp]. Species names can be looked up by
    normalizing the key.

    Falls back to the built-in subset if the file is missing.
    """
    if path is None:
        path = Path("data") / "pokedex.json"
    path = Path(path)
    if path.exists():
        try:
            with open(path, "r") as f:
                data = json.load(f)
            pokedex = {}
            for key, stats in data.items():
                base_atk, base_def, base_hp = int(stats[0]), int(stats[1]), int(stats[2])
                pokedex[key.lower()] = (key, base_atk, base_def, base_hp)
            return pokedex
        except (ValueError, KeyError, TypeError):
            pass
    return dict(_BASE_STATS)


def resolve_species(name: str) -> Tuple[str, int, int, int]:
    """
    Resolve a species name (or Dex number) to (species_name, base_atk, base_def, base_hp).

    Accepts a species name (case-insensitive) or a National Dex number as a
    string/number. Raises KeyError if unknown.
    """
    pokedex = load_pokedex()
    key = name.strip().lower()

    if key in pokedex:
        return pokedex[key]

    # Try as a dex number.
    try:
        dex = int(key)
        species_key = _DEX_TO_KEY.get(dex)
        if species_key and species_key in pokedex:
            return pokedex[species_key]
    except (ValueError, TypeError):
        pass

    raise KeyError(f"Unknown species: {name!r}")


def base_stats(name: str) -> Tuple[int, int, int]:
    """Return (base_atk, base_def, base_hp) for a species."""
    _, a, d, h = resolve_species(name)
    return a, d, h


def max_level_under_cap(
    name: str, iv_atk: int, iv_def: int, iv_hp: int, cp_cap: int = 1500
) -> Optional[float]:
    """
    Highest level (max 50) where the Pokémon's CP stays <= cp_cap.

    Uses the species' base stats and the given IV spread. Returns None if the
    Pokémon exceeds the cap even at level 1.
    """
    base_atk, base_def, base_hp = base_stats(name)
    return find_max_level(base_atk, base_def, base_hp, iv_atk, iv_def, iv_hp, cp_cap)


def calculate_cp(name: str, level: float, iv_atk: int, iv_def: int, iv_hp: int) -> int:
    """Calculate the Pokémon's CP at a given level with the given IVs."""
    base_atk, base_def, base_hp = base_stats(name)
    return calculate_cp_with_ivs(base_atk, base_def, base_hp, iv_atk, iv_def, iv_hp, level)


def test_resolve_species():
    assert base_stats("Pikachu") == (112, 96, 70)
    assert base_stats("74") == (106, 118, 113)  # Geodude by dex number
    print("✓ resolve_species passed")


def test_max_level():
    # Azumarill 9/15/15 reaches 49.5 under 1500 CP.
    ml = max_level_under_cap("Azumarill", 9, 15, 15, cp_cap=1500)
    assert ml == 49.5, ml
    print("✓ max_level_under_cap passed")


def test_calculate_cp():
    # Azumarill 9/15/15 @ 49.5 -> CP 1498.
    cp = calculate_cp("Azumarill", 49.5, 9, 15, 15)
    assert cp == 1498, cp
    print("✓ calculate_cp passed")


if __name__ == "__main__":
    test_resolve_species()
    test_max_level()
    test_calculate_cp()
    print("\n=== All pokedex tests passed ===")

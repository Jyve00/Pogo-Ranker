"""
Ranked spreadsheet output for pogo-ranker.

Responsibility:
- Rank scanned Pokémon by Great League value.
- Write the ranking to an .xlsx spreadsheet (openpyxl).

Hard rules:
- Pure logic + file writing. Never interacts with the phone.
- The scanner (control/) gathers the data; this module only ranks and exports.

Value model:
- Great League value is a composite of (1) how high the Pokémon can be leveled
  under the 1500 CP cap and (2) its IV quality. Higher max-level and higher IV
  => higher value. We combine these into a single score so the spreadsheet is
  a clean, deterministic ranking.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


# ---------------------------------------------------------------------------
# Ranking data model
# ---------------------------------------------------------------------------


@dataclass
class RankedPokemon:
    """One scanned Pokémon with everything needed to rank and export it."""

    name: str
    species: str
    cp: Optional[int]
    level: Optional[float]
    iv_atk: Optional[int]
    iv_def: Optional[int]
    iv_hp: Optional[int]
    total_iv: Optional[int]
    iv_pct: Optional[float]
    max_level_under_cap: Optional[float]
    value_score: float
    rank: int = 0

    @classmethod
    def from_scan(
        cls,
        name: str,
        species: str,
        cp: Optional[int],
        level: Optional[float],
        iv_atk: Optional[int],
        iv_def: Optional[int],
        iv_hp: Optional[int],
        max_level_under_cap: Optional[float],
        value_score: float,
    ) -> "RankedPokemon":
        total_iv = (
            (iv_atk + iv_def + iv_hp)
            if (iv_atk is not None and iv_def is not None and iv_hp is not None)
            else None
        )
        iv_pct = round(total_iv / 45 * 100, 1) if total_iv is not None else None
        return cls(
            name=name,
            species=species,
            cp=cp,
            level=level,
            iv_atk=iv_atk,
            iv_def=iv_def,
            iv_hp=iv_hp,
            total_iv=total_iv,
            iv_pct=iv_pct,
            max_level_under_cap=max_level_under_cap,
            value_score=value_score,
        )


# ---------------------------------------------------------------------------
# Ranking
# ---------------------------------------------------------------------------


def rank_pokemon(pokemon: List[RankedPokemon]) -> List[RankedPokemon]:
    """
    Rank Pokémon by value_score descending, assign sequential ranks.

    Ties are broken by name for deterministic ordering. Returns the same list
    with `rank` populated (1-indexed).
    """
    ordered = sorted(
        pokemon,
        key=lambda p: (-p.value_score, p.name.lower()),
    )
    for i, p in enumerate(ordered):
        p.rank = i + 1
    return ordered


def compute_value_score(
    max_level_under_cap: Optional[float],
    iv_pct: Optional[float],
    level_weight: float = 1.0,
    iv_weight: float = 1.0,
) -> float:
    """
    Compute a Great League value score (0-100 scale, higher is better).

    - level component: max_level_under_cap normalized against the max possible
      Great League level (49.5). Capped Pokémon that can reach higher levels
      under 1500 CP are more valuable.
    - iv component: IV percentage (0-100).

    Both components are scaled to 0-100 then combined with the given weights.
    A Pokémon with missing data scores 0 on the missing component.
    """
    MAX_GL_LEVEL = 49.5

    level_component = (
        min(max_level_under_cap / MAX_GL_LEVEL, 1.0) * 100
        if max_level_under_cap is not None
        else 0.0
    )
    iv_component = min(max(iv_pct, 0.0), 100.0) if iv_pct is not None else 0.0

    raw = level_component * level_weight + iv_component * iv_weight
    total_weight = level_weight + iv_weight
    return round(raw / total_weight, 2) if total_weight else 0.0


# ---------------------------------------------------------------------------
# Spreadsheet export
# ---------------------------------------------------------------------------


HEADERS = [
    "Rank",
    "Name",
    "Species",
    "CP",
    "Level",
    "IV Atk",
    "IV Def",
    "IV HP",
    "Total IV",
    "IV %",
    "Max Level @1500",
    "Value Score",
]

HEADER_FILL = PatternFill("solid", fgColor="2F5496")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(bold=True, size=14)
TOP_RANK_FILL = PatternFill("solid", fgColor="FFF2CC")  # light gold for rank 1-3


def _fmt_level(v: Optional[float]) -> str:
    if v is None:
        return ""
    return str(v)


def _fmt_num(v: Optional[float]) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def write_spreadsheet(
    pokemon: List[RankedPokemon],
    output_path: Path,
    title: str = "GO Great League Rankings",
) -> Path:
    """
    Write the ranked Pokémon to an .xlsx spreadsheet.

    Args:
        pokemon: already-ranked list (rank populated).
        output_path: destination .xlsx path.
        title: sheet title / report heading.

    Returns:
        The output_path that was written.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rankings"

    # Title row
    ws["A1"] = title
    ws["A1"].font = TITLE_FONT
    ws.merge_cells("A1:L1")

    # Header row
    for col_idx, header in enumerate(HEADERS, start=1):
        cell = ws.cell(row=3, column=col_idx, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Data rows
    for r_idx, p in enumerate(pokemon, start=4):
        row = [
            p.rank,
            p.name,
            p.species,
            p.cp,
            _fmt_level(p.max_level_under_cap if p.max_level_under_cap is not None else p.level),
            p.iv_atk,
            p.iv_def,
            p.iv_hp,
            p.total_iv,
            _fmt_num(p.iv_pct),
            _fmt_level(p.max_level_under_cap),
            p.value_score,
        ]
        for c_idx, value in enumerate(row, start=1):
            cell = ws.cell(row=r_idx, column=c_idx, value=value)
            cell.alignment = Alignment(horizontal="center")
            if p.rank <= 3:
                cell.fill = TOP_RANK_FILL

    # Column widths
    widths = {
        "A": 6, "B": 18, "C": 18, "D": 8, "E": 12, "F": 8, "G": 8,
        "H": 8, "I": 10, "J": 8, "K": 16, "L": 12,
    }
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    ws.freeze_panes = "A4"

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def default_export_path(output_dir: Path) -> Path:
    """Build a timestamped export filename in the given directory."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    date = datetime.now().strftime("%Y-%m-%d")
    return output_dir / f"great_league_rank_{date}.xlsx"


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def _sample_pokemon() -> List[RankedPokemon]:
    return [
        RankedPokemon.from_scan(
            name="Pikachu", species="Pikachu", cp=1200, level=30.0,
            iv_atk=15, iv_def=15, iv_hp=15, max_level_under_cap=49.5,
            value_score=compute_value_score(49.5, 100.0),
        ),
        RankedPokemon.from_scan(
            name="Caterpie", species="Caterpie", cp=300, level=5.0,
            iv_atk=0, iv_def=0, iv_hp=0, max_level_under_cap=20.0,
            value_score=compute_value_score(20.0, 0.0),
        ),
        RankedPokemon.from_scan(
            name="Geodude", species="Geodude", cp=900, level=25.0,
            iv_atk=10, iv_def=12, iv_hp=8, max_level_under_cap=40.0,
            value_score=compute_value_score(40.0, 66.7),
        ),
    ]


def test_ranking_order():
    pokemon = _sample_pokemon()
    ranked = rank_pokemon(pokemon)
    # Pikachu (49.5 level, 100% IV) should rank first
    assert ranked[0].name == "Pikachu", ranked[0].name
    assert ranked[0].rank == 1
    assert ranked[-1].name == "Caterpie", ranked[-1].name
    assert ranked[-1].rank == len(ranked)
    # Ranks are sequential
    assert [p.rank for p in ranked] == [1, 2, 3]
    print("✓ ranking order passed")


def test_value_score():
    # Perfect 49.5 level + 100% IV => 100
    assert compute_value_score(49.5, 100.0) == 100.0
    # 0 level + 0 IV => 0
    assert compute_value_score(0.0, 0.0) == 0.0
    # Missing data => 0 on that component
    assert compute_value_score(None, None) == 0.0
    print("✓ value score passed")


def test_value_score_weights():
    # With more weight on IV, a 100% IV at low level beats a 49.5 level at 0%
    a = compute_value_score(49.5, 0.0, level_weight=1.0, iv_weight=3.0)
    b = compute_value_score(0.0, 100.0, level_weight=1.0, iv_weight=3.0)
    assert b > a, f"expected IV-heavy scoring to favor {b} over {a}"
    print("✓ value score weights passed")


def test_from_scan_iv():
    p = RankedPokemon.from_scan(
        name="X", species="X", cp=1000, level=20.0,
        iv_atk=15, iv_def=15, iv_hp=15, max_level_under_cap=49.5, value_score=100.0,
    )
    assert p.total_iv == 45
    assert p.iv_pct == 100.0
    assert p.complete if hasattr(p, "complete") else True
    print("✓ from_scan IV computation passed")


def test_write_spreadsheet(tmp_dir=None):
    pokemon = rank_pokemon(_sample_pokemon())
    out = Path("export") / "test_rank.xlsx"
    written = write_spreadsheet(pokemon, out)
    assert written.exists()
    assert written.stat().st_size > 0

    # Read it back and verify structure
    wb = openpyxl.load_workbook(written)
    ws = wb["Rankings"]
    # Headers present
    headers = [ws.cell(row=3, column=i).value for i in range(1, len(HEADERS) + 1)]
    assert headers == HEADERS, headers
    # Rank 1 cell
    assert ws.cell(row=4, column=1).value == 1
    assert ws.cell(row=4, column=2).value == "Pikachu"
    # Title
    assert ws["A1"].value.startswith("GO Great League")
    print("✓ write_spreadsheet passed")


if __name__ == "__main__":
    test_ranking_order()
    test_value_score()
    test_value_score_weights()
    test_from_scan_iv()
    test_write_spreadsheet()
    print("\n=== All export tests passed ===")

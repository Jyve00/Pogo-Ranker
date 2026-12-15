"""
Batch Pokémon rename (PGSharp-style).

Responsibility:
- Compute the new nickname for each Pokémon from a configurable pattern.
- Apply the pattern to a batch of Pokémon, enforcing the Pokémon GO nickname
  limit (10 chars) and optional collision deduplication.

This module is pure logic: it never touches the phone. The UI interaction
(opening the rename screen, typing, saving) lives in the orchestrator.

Hard rules:
- Renaming is a write action. Enable it via config.toml [actions] rename_pokemon.
- Nicknames are reversible in-game (Settings -> Rename). Never destroys data.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

MAX_NICKNAME_LENGTH = 10  # Pokémon GO nickname character limit

# Specifiers supported in a rename pattern template.
SUPPORTED_SPECIFIERS = (
    "id",          # national dex id
    "nickname",    # current nickname
    "IV",          # total IV (0-45)
    "IVPCT",       # IV percentage (0-100)
    "species",     # species name
    "level",       # Pokémon level
    "cp",          # current CP
)

# Validate a pattern string contains only known specifiers (and literal text).
_SPECIFIER_RE = re.compile(r"\{(id|nickname|IV|IVPCT|species|level|cp)\}")


@dataclass
class RenameTarget:
    """One Pokémon to be renamed.

    Only `id` and `current_nickname` are always required. Optional fields
    (IV, iv_pct, species, level, cp) are filled in by the scanner when
    available and used by the corresponding pattern specifiers.
    """

    id: int
    current_nickname: str
    iv: Optional[int] = None
    iv_pct: Optional[int] = None
    species: Optional[str] = None
    level: Optional[float] = None
    cp: Optional[int] = None


@dataclass
class RenameConfig:
    """Rename settings loaded from config.toml [rename]."""

    mode: str = "id"
    pattern: str = "{id}"
    nickname_prefix: str = ""
    nickname_suffix: str = ""
    max_length: int = MAX_NICKNAME_LENGTH
    dedupe: bool = False
    dedupe_suffix: str = "_"

    @classmethod
    def from_dict(cls, d: dict) -> "RenameConfig":
        return cls(
            mode=d.get("mode", "id"),
            pattern=d.get("pattern", "{id}" if d.get("mode", "id") == "custom" else "{" + d.get("mode", "id") + "}"),
            nickname_prefix=d.get("nickname_prefix", ""),
            nickname_suffix=d.get("nickname_suffix", ""),
            max_length=d.get("max_length", MAX_NICKNAME_LENGTH),
            dedupe=d.get("dedupe", False),
            dedupe_suffix=d.get("dedupe_suffix", "_"),
        )


def validate_pattern(pattern: str) -> None:
    """Raise ValueError if the pattern contains unknown specifiers."""
    found = _SPECIFIER_RE.findall(pattern)
    known = set(SUPPORTED_SPECIFIERS)
    # Find specifiers actually referenced in the pattern.
    referenced = set()
    for m in _SPECIFIER_RE.finditer(pattern):
        referenced.add(m.group(1))
    # Any brace-delivered token that isn't in known set is an error.
    unknown = set(re.findall(r"\{([^}]*)\}", pattern)) - known
    if unknown:
        raise ValueError(f"Unknown rename specifier(s): {sorted(unknown)}")


def compute_nickname(target: RenameTarget, cfg: RenameConfig) -> str:
    """Compute the new nickname for a single Pokémon.

    Modes:
      - "id":    nickname = {id}
      - "iv":    nickname = {IV}
      - "custom":nickname = pattern template

    Applies prefix/suffix, truncates to max_length, and (when dedupe is on)
    appends a collision counter. Returns the final nickname string.
    """
    validate_pattern(cfg.pattern)

    if cfg.mode == "id":
        value = str(target.id)
    elif cfg.mode == "iv":
        if target.iv is None:
            raise ValueError(f"IV mode requires target.iv for Pokémon id={target.id}")
        value = str(target.iv)
    elif cfg.mode == "custom":
        value = cfg.pattern.format(
            id=target.id,
            nickname=target.current_nickname,
            IV=target.iv if target.iv is not None else "",
            IVPCT=target.iv_pct if target.iv_pct is not None else "",
            species=target.species or "",
            level=str(target.level) if target.level is not None else "",
            cp=str(target.cp) if target.cp is not None else "",
        )
    else:
        raise ValueError(f"Unknown rename mode: {cfg.mode!r}")

    nickname = f"{cfg.nickname_prefix}{value}{cfg.nickname_suffix}"
    return apply_max_length(nickname, cfg.max_length)


def apply_max_length(nickname: str, max_length: int = MAX_NICKNAME_LENGTH) -> str:
    """Truncate a nickname to the Pokémon GO character limit."""
    if len(nickname) > max_length:
        return nickname[:max_length]
    return nickname


def dedupe_nicknames(targets, computed, cfg: RenameConfig):
    """Given a list of (RenameTarget, computed_nickname) and the config,
    return a list of final nicknames with collision deduplication applied.

    When dedupe is False, returns the computed nicknames as-is.
    When dedupe is True, appends a counter (dedupe_suffix + N) to any
    nickname that would otherwise collide with an earlier one.
    """
    if not cfg.dedupe:
        return list(computed)

    seen = set()
    counts = {}
    result = []
    for target, nickname in zip(targets, computed):
        base = apply_max_length(nickname, cfg.max_length)
        if base not in seen:
            seen.add(base)
            counts[base] = 0
            result.append(base)
        else:
            counts[base] += 1
            candidate = f"{base}{cfg.dedupe_suffix}{counts[base]}"
            # If even the deduped form collides, keep bumping until unique.
            while candidate in seen:
                counts[base] += 1
                candidate = f"{base}{cfg.dedupe_suffix}{counts[base]}"
            seen.add(candidate)
            result.append(candidate)
    return result


def compute_batch_nicknames(targets, cfg: RenameConfig):
    """Compute final nicknames for a batch of Pokémon.

    Returns a list of (RenameTarget, final_nickname) tuples.
    """
    computed = []
    for t in targets:
        computed.append(compute_nickname(t, cfg))
    final = dedupe_nicknames(targets, computed, cfg)
    return list(zip(targets, final))


def test_validate_pattern():
    validate_pattern("{id}")
    validate_pattern("{IV}")
    validate_pattern("{species}-{id}")
    try:
        validate_pattern("{foo}")
        raise AssertionError("Expected ValueError for unknown specifier")
    except ValueError:
        pass
    print("✓ validate_pattern passed")


def test_compute_nickname_id_mode():
    cfg = RenameConfig(mode="id")
    t = RenameTarget(id=25, current_nickname="Pikachu")
    assert compute_nickname(t, cfg) == "25"
    print("✓ id mode passed")


def test_compute_nickname_iv_mode():
    cfg = RenameConfig(mode="iv")
    t = RenameTarget(id=25, current_nickname="Pikachu", iv=30)
    assert compute_nickname(t, cfg) == "30"
    print("✓ iv mode passed")


def test_compute_nickname_custom_mode():
    cfg = RenameConfig(mode="custom", pattern="{species}-{id}")
    t = RenameTarget(id=25, current_nickname="Pikachu", species="Pikachu")
    assert compute_nickname(t, cfg) == "Pikachu-25"
    print("✓ custom mode passed")


def test_prefix_suffix():
    cfg = RenameConfig(mode="id", nickname_prefix="P", nickname_suffix="!")
    t = RenameTarget(id=25, current_nickname="Pikachu")
    assert compute_nickname(t, cfg) == "P25!"
    print("✓ prefix/suffix passed")


def test_max_length():
    cfg = RenameConfig(mode="custom", pattern="{species}-{id}", max_length=10)
    t = RenameTarget(id=150, current_nickname="Mewtwo", species="Mewtwo")
    # "Mewtwo-150" is 10 chars -> kept
    assert compute_nickname(t, cfg) == "Mewtwo-150"
    t2 = RenameTarget(id=1500, current_nickname="Mewtwo", species="Mewtwo")
    # "Mewtwo-1500" is 11 chars -> truncated to 10
    assert compute_nickname(t2, cfg) == "Mewtwo-150"
    print("✓ max_length passed")


def test_dedupe():
    cfg = RenameConfig(mode="id", dedupe=True, dedupe_suffix="_")
    targets = [
        RenameTarget(id=1, current_nickname="A"),
        RenameTarget(id=1, current_nickname="B"),
        RenameTarget(id=1, current_nickname="C"),
    ]
    result = compute_batch_nicknames(targets, cfg)
    nicknames = [n for _, n in result]
    assert nicknames == ["1", "1_1", "1_2"], nicknames
    print(f"✓ dedupe passed: {nicknames}")


def test_dedupe_disabled():
    cfg = RenameConfig(mode="id", dedupe=False)
    targets = [
        RenameTarget(id=1, current_nickname="A"),
        RenameTarget(id=1, current_nickname="B"),
    ]
    result = compute_batch_nicknames(targets, cfg)
    nicknames = [n for _, n in result]
    assert nicknames == ["1", "1"], nicknames
    print("✓ dedupe disabled passed")


if __name__ == "__main__":
    test_validate_pattern()
    test_compute_nickname_id_mode()
    test_compute_nickname_iv_mode()
    test_compute_nickname_custom_mode()
    test_prefix_suffix()
    test_max_length()
    test_dedupe()
    test_dedupe_disabled()
    print("\n=== All rename tests passed ===")

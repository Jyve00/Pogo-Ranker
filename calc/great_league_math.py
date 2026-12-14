#!/usr/bin/env python3
"""
Great League (1500 CP cap) math: CP multiplier table, stat product,
IV spread enumeration, and appraisal matching.

Hard rules: this module only computes math. It never interacts with
Pokémon GO or Niantic servers.
"""

from typing import List, Tuple, Optional

# CPM (CP Multiplier) by level 1-50, including half-levels.
# Source: standard Pokémon GO CPM table (verified against community data).
CPM = {
    1.0: 0.094,
    1.5: 0.1351374,
    2.0: 0.16639787,
    2.5: 0.19265091,
    3.0: 0.21573247,
    3.5: 0.23657265,
    4.0: 0.25572504,
    4.5: 0.27353037,
    5.0: 0.29024988,
    5.5: 0.30605737,
    6.0: 0.3210876,
    6.5: 0.33544503,
    7.0: 0.34921232,
    7.5: 0.36245774,
    8.0: 0.37523559,
    8.5: 0.38759222,
    9.0: 0.39955378,
    9.5: 0.41115317,
    10.0: 0.42240635,
    10.5: 0.4333428,
    11.0: 0.44396868,
    11.5: 0.45429505,
    12.0: 0.46433453,
    12.5: 0.47409385,
    13.0: 0.48358453,
    13.5: 0.49282656,
    14.0: 0.50182733,
    14.5: 0.5105957,
    15.0: 0.51913268,
    15.5: 0.52745106,
    16.0: 0.53556855,
    16.5: 0.5434924,
    17.0: 0.55123461,
    17.5: 0.55880087,
    18.0: 0.56621576,
    18.5: 0.5734857,
    19.0: 0.58061687,
    19.5: 0.58761529,
    20.0: 0.59449926,
    20.5: 0.60127559,
    21.0: 0.60795165,
    21.5: 0.61453353,
    22.0: 0.62102681,
    22.5: 0.62743524,
    23.0: 0.63376473,
    23.5: 0.64001958,
    24.0: 0.64620254,
    24.5: 0.65231558,
    25.0: 0.65836037,
    25.5: 0.66433866,
    26.0: 0.67025213,
    26.5: 0.67610308,
    27.0: 0.68189419,
    27.5: 0.68762641,
    28.0: 0.69330064,
    28.5: 0.69891767,
    29.0: 0.70447933,
    29.5: 0.70998658,
    30.0: 0.71543894,
    30.5: 0.72083749,
    31.0: 0.72618331,
    31.5: 0.73147734,
    32.0: 0.73672021,
    32.5: 0.74191247,
    33.0: 0.74705485,
    33.5: 0.75214724,
    34.0: 0.75719027,
    34.5: 0.7621847,
    35.0: 0.76713032,
    35.5: 0.77202717,
    36.0: 0.77687562,
    36.5: 0.78167618,
    37.0: 0.78642917,
    37.5: 0.79113497,
    38.0: 0.79579394,
    38.5: 0.80040634,
    39.0: 0.80497253,
    39.5: 0.80949292,
    40.0: 0.81396786,
    40.5: 0.8183978,
    41.0: 0.82278314,
    41.5: 0.82712479,
    42.0: 0.83142301,
    42.5: 0.83567829,
    43.0: 0.83989087,
    43.5: 0.84406125,
    44.0: 0.84818986,
    44.5: 0.85227718,
    45.0: 0.85632376,
    45.5: 0.86033002,
    46.0: 0.86429692,
    46.5: 0.86822506,
    47.0: 0.87211488,
    47.5: 0.87596683,
    48.0: 0.87978143,
    48.5: 0.88355905,
    49.0: 0.88729926,
    49.5: 0.89100267,
    50.0: 0.89466904,
}


def cp_multiplier(level: float) -> float:
    """Return the CP multiplier for a given level (including half-levels)."""
    if level not in CPM:
        raise ValueError(f"Level {level} not in CPM table (must be 1.0-50.0 in 0.5 steps)")
    return CPM[level]


def calculate_cp(base_atk: int, base_def: int, base_hp: int, level: float) -> float:
    """
    Calculate CP using the standard formula:
      CP = floor((Atk + IVAtk) * sqrt(Def + IVDef) * sqrt(HP + IVHP) * CPM^2 / 10)
    
    Where Atk/Def/HP are base stats and IVAtk/IVDef/IVHP are individual values (0-15).
    """
    mult = cp_multiplier(level)
    cp = ((base_atk) * (base_def ** 0.5) * (base_hp ** 0.5) * (mult ** 2)) / 10
    return int(cp)


def calculate_cp_with_ivs(base_atk: int, base_def: int, base_hp: int,
                          iv_atk: int, iv_def: int, iv_hp: int, level: float) -> float:
    """
    Calculate CP with explicit IVs (0-15).
    
    CP = floor((base_atk + iv_atk) * sqrt(base_def + iv_def) * sqrt(base_hp + iv_hp) * CPM^2 / 10)
    """
    mult = cp_multiplier(level)
    cp = ((base_atk + iv_atk) * 
          ((base_def + iv_def) ** 0.5) * 
          ((base_hp + iv_hp) ** 0.5) * 
          (mult ** 2)) / 10
    return int(cp)


def stat_product(base_atk: int, base_def: int, base_hp: int,
                 iv_atk: int, iv_def: int, iv_hp: int, level: float) -> float:
    """
    Calculate stat product = (Atk * CPM) * (Def * CPM) * floor(HP * CPM).
    
    Used to rank IV spreads within a CP cap.
    """
    mult = cp_multiplier(level)
    atk_stat = (base_atk + iv_atk) * mult
    def_stat = (base_def + iv_def) * mult
    hp_stat = int((base_hp + iv_hp) * mult)
    return atk_stat * def_stat * hp_stat


def find_max_level(base_atk: int, base_def: int, base_hp: int,
                  iv_atk: int, iv_def: int, iv_hp: int, cp_cap: int = 1500) -> Optional[float]:
    """
    Find the highest level (max 50) where CP <= cp_cap for the given IV spread.
    Returns None if CP > cp_cap even at level 1.
    """
    # Try levels from 50 down to 1 in 0.5 steps
    for level_int in range(100, 1, -1):  # Use integer 2*level to avoid float issues
        level = level_int / 2.0
        cp = calculate_cp_with_ivs(base_atk, base_def, base_hp, iv_atk, iv_def, iv_hp, level)
        if cp <= cp_cap:
            return level
    return None


def enumerate_iv_spreads(base_atk: int, base_def: int, base_hp: int, cp_cap: int = 1500) -> List[dict]:
    """
    Enumerate all 4096 IV spreads (0-15 for Atk, Def, HP).
    For each spread, find the max level that keeps CP <= cp_cap.
    Compute stat product and return a ranked list (rank 1 = best stat product).
    
    Returns a list of dicts:
      {iv_atk, iv_def, iv_hp, level, cp, stat_product, rank}
    """
    spreads = []
    
    for iv_atk in range(16):
        for iv_def in range(16):
            for iv_hp in range(16):
                max_level = find_max_level(base_atk, base_def, base_hp, iv_atk, iv_def, iv_hp, cp_cap)
                if max_level is None:
                    continue  # Skip spreads that exceed CP cap even at level 1
                
                cp = calculate_cp_with_ivs(base_atk, base_def, base_hp, iv_atk, iv_def, iv_hp, max_level)
                stat_prod = stat_product(base_atk, base_def, base_hp, iv_atk, iv_def, iv_hp, max_level)
                
                spreads.append({
                    "iv_atk": iv_atk,
                    "iv_def": iv_def,
                    "iv_hp": iv_hp,
                    "level": max_level,
                    "cp": cp,
                    "stat_product": stat_prod,
                })
    
    # Sort by stat product descending (rank 1 = highest stat product)
    spreads.sort(key=lambda x: x["stat_product"], reverse=True)
    
    # Add rank
    for i, spread in enumerate(spreads):
        spread["rank"] = i + 1
    
    return spreads


def get_iv_spread_by_rank(spreads: List[dict], rank: int) -> Optional[dict]:
    """Return the IV spread at the given rank (1-indexed)."""
    if 1 <= rank <= len(spreads):
        return spreads[rank - 1]
    return None


def get_stat_product_percentage(spreads: List[dict], rank: int) -> float:
    """
    Return the stat product as a percentage of the maximum (rank 1).
    Rank 1 = 100%, rank 4096 = lowest.
    """
    if not spreads:
        return 0.0
    max_stat = spreads[0]["stat_product"]
    target = get_iv_spread_by_rank(spreads, rank)
    if target is None:
        return 0.0
    return (target["stat_product"] / max_stat) * 100.0


def match_appraisal(base_atk: int, base_def: int, base_hp: int,
                    observed_cp: int, star_tier: int, highest_stat_bars: int,
                    cp_cap: int = 1500) -> List[dict]:
    """
    Given observed CP, star tier (0-4), and highest-stat bars (0-3),
    return all IV spreads consistent with that appraisal.
    
    Star tier:
      0 = 0 stars (0-2 total IVs)
      1 = 1 star (3-4 total IVs)
      2 = 2 stars (5-6 total IVs)
      3 = 3 stars (7-8 total IVs)
      4 = 4 stars (9-15 total IVs)
    
    Highest-stat bars:
      0 = no stat is highest (0 bars)
      1 = one stat is highest (1 bar)
      2 = two stats are highest (2 bars)
      3 = all three stats are highest (3 bars)
    
    Returns a list of IV spreads that match the observed CP and appraisal.
    """
    # Enumerate all IV spreads
    all_spreads = enumerate_iv_spreads(base_atk, base_def, base_hp, cp_cap)
    
    matching = []
    
    for spread in all_spreads:
        # Check if CP matches observed CP
        if spread["cp"] != observed_cp:
            continue
        
        # Calculate total IVs
        total_ivs = spread["iv_atk"] + spread["iv_def"] + spread["iv_hp"]
        
        # Check star tier
        if star_tier == 0 and not (0 <= total_ivs <= 2):
            continue
        if star_tier == 1 and not (3 <= total_ivs <= 4):
            continue
        if star_tier == 2 and not (5 <= total_ivs <= 6):
            continue
        if star_tier == 3 and not (7 <= total_ivs <= 8):
            continue
        if star_tier == 4 and not (9 <= total_ivs <= 15):
            continue
        
        # Check highest-stat bars
        ivs = [spread["iv_atk"], spread["iv_def"], spread["iv_hp"]]
        max_iv = max(ivs)
        bars = sum(1 for iv in ivs if iv == max_iv)
        
        # Adjust bar count: if multiple stats are tied for highest, count them
        if bars != highest_stat_bars:
            continue
        
        matching.append(spread)
    
    return matching


def test_azumarill_rank_1():
    """
    Test case: Azumarill's rank 1 IV spread in Great League.
    Azumarill base stats: Atk 112, Def 118, HP 168 (from gamemaster).
    
    Rank 1 spread should be 9/15/15 at the appropriate level (level 49.5).
    """
    base_atk, base_def, base_hp = 112, 118, 168
    
    spreads = enumerate_iv_spreads(base_atk, base_def, base_hp, cp_cap=1500)
    rank_1 = get_iv_spread_by_rank(spreads, 1)
    
    print("Azumarill Rank 1 IV Spread:")
    print(f"  IVs: {rank_1['iv_atk']}/{rank_1['iv_def']}/{rank_1['iv_hp']}")
    print(f"  Level: {rank_1['level']}")
    print(f"  CP: {rank_1['cp']}")
    print(f"  Stat Product: {rank_1['stat_product']:.2f}")
    
    # Verify rank 1 has 9/15/15 at level 49.5
    assert rank_1["iv_atk"] == 9, f"Expected 9 Atk IV, got {rank_1['iv_atk']}"
    assert rank_1["iv_def"] == 15, f"Expected 15 Def IV, got {rank_1['iv_def']}"
    assert rank_1["iv_hp"] == 15, f"Expected 15 HP IV, got {rank_1['iv_hp']}"
    assert rank_1["level"] == 49.5, f"Expected level 49.5, got {rank_1['level']}"
    assert rank_1["cp"] == 1498, f"Expected CP 1498, got {rank_1['cp']}"
    
    print("\n✓ Test passed: Azumarill rank 1 spread is 9/15/15 @ level 49.5")
    return rank_1


def test_cp_multiplier():
    """Test CP multiplier values."""
    assert cp_multiplier(1.0) == 0.094
    assert cp_multiplier(20.0) == 0.59449926
    assert cp_multiplier(50.0) == 0.89466904
    
    print("\n✓ Test passed: CP multiplier table")


def test_stat_product():
    """Test stat product calculation."""
    # Level 50, 15/15/15 IVs
    base_atk, base_def, base_hp = 100, 100, 100
    iv_atk, iv_def, iv_hp = 15, 15, 15
    level = 50.0
    
    stat_prod = stat_product(base_atk, base_def, base_hp, iv_atk, iv_def, iv_hp, level)
    
    # Manual calculation
    mult = CPM[50.0]
    expected = ((100 + 15) * mult) * ((100 + 15) * mult) * int((100 + 15) * mult)
    
    assert abs(stat_prod - expected) < 0.01, f"Expected {expected}, got {stat_prod}"
    
    print("\n✓ Test passed: stat product calculation")


def test_iv_spread_enumeration():
    """Test IV spread enumeration."""
    base_atk, base_def, base_hp = 100, 100, 100
    
    spreads = enumerate_iv_spreads(base_atk, base_def, base_hp, cp_cap=1500)
    
    # Should have up to 4096 spreads (some may exceed 1500 CP at level 1)
    assert len(spreads) > 0, "No IV spreads found"
    assert len(spreads) <= 4096, f"Too many spreads: {len(spreads)}"
    
    # Verify all spreads have CP <= 1500
    for spread in spreads:
        assert spread["cp"] <= 1500, f"Spread {spread} exceeds CP cap"
    
    # Verify rank 1 has highest stat product
    assert spreads[0]["rank"] == 1
    assert spreads[0]["stat_product"] >= spreads[-1]["stat_product"]
    
    print(f"\n✓ Test passed: enumerated {len(spreads)} IV spreads")


def test_appraisal_matching():
    """Test appraisal matching."""
    base_atk, base_def, base_hp = 100, 100, 100
    
    # Test with a specific CP and appraisal
    observed_cp = 1234
    star_tier = 3  # 7-8 total IVs
    highest_stat_bars = 2  # Two stats are highest
    
    matching = match_appraisal(base_atk, base_def, base_hp, observed_cp, star_tier, highest_stat_bars)
    
    print(f"\nAppraisal matching test:")
    print(f"  Observed CP: {observed_cp}")
    print(f"  Star tier: {star_tier} (7-8 total IVs)")
    print(f"  Highest-stat bars: {highest_stat_bars}")
    print(f"  Matching spreads: {len(matching)}")
    
    # Verify all matching spreads have correct CP and appraisal
    for spread in matching:
        assert spread["cp"] == observed_cp
        total_ivs = spread["iv_atk"] + spread["iv_def"] + spread["iv_hp"]
        assert 7 <= total_ivs <= 8
        
        ivs = [spread["iv_atk"], spread["iv_def"], spread["iv_hp"]]
        max_iv = max(ivs)
        bars = sum(1 for iv in ivs if iv == max_iv)
        assert bars == highest_stat_bars
    
    print("✓ Test passed: appraisal matching")


if __name__ == "__main__":
    print("Running Great League math tests...\n")
    
    test_cp_multiplier()
    test_stat_product()
    test_iv_spread_enumeration()
    test_appraisal_matching()
    test_azumarill_rank_1()
    
    print("\n=== All tests passed ===")

#!/usr/bin/env python3
"""
Download PvPoke data from the open-source GitHub repo pvpoke/pvpoke
(NOT by scraping pvpoke.com) and cache it locally with a date stamp.

Downloads:
- gamemaster.json      -> species base stats, types, fast/charged move lists, move stats
- rankings-1500.json   -> Great League (1500) overall rankings

Caching: files are stored as data/cache/<YYYY-MM-DD>_<name>.json.
If a cache file for today already exists, it is reused unless --refresh.
--refresh forces a re-download from GitHub.

Lookup: for each species in the Great League rankings, returns
  rank, score, types, recommended fast move, recommended charged moves,
  and base Atk/Def/HP. Prints the top 25 to verify.

Hard rule compliance: this script only fetches public PvPoke data from
GitHub. It never talks to Niantic.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

REPO = "pvpoke/pvpoke"
BRANCH = "master"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/src/data"

# Verified repo paths (checked against the GitHub tree API).
GAMEMASTER_PATH = f"{RAW_BASE}/gamemaster.json"
RANKINGS_1500_PATH = f"{RAW_BASE}/rankings/all/overall/rankings-1500.json"

CACHE_DIR = Path(__file__).resolve().parent / "cache"


def cache_path(name: str) -> Path:
    """Date-stamped cache path, e.g. 2026-12-13_gamemaster.json."""
    stamp = datetime.now().strftime("%Y-%m-%d")
    return CACHE_DIR / f"{stamp}_{name}"


def download(url: str, dest: Path, refresh: bool = False) -> None:
    """Download url to dest; reuse today's cache unless refresh is set."""
    if dest.exists() and not refresh:
        print(f"[cache hit]  {dest.name}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"[downloading] {url}")
    try:
        urllib.request.urlretrieve(url, dest)
        print(f"[saved]     {dest.name}")
    except urllib.error.HTTPError as e:
        sys.exit(f"[error] HTTP {e.code} fetching {url}: {e.reason}")
    except urllib.error.URLError as e:
        sys.exit(f"[error] network failure fetching {url}: {e.reason}")


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_species_index(gamemaster: dict) -> dict:
    """Index gamemaster species by speciesId -> {types, base atk/def/hp}."""
    index = {}
    for entry in gamemaster.get("pokemon", []):
        sid = entry.get("speciesId")
        if not sid:
            continue
        base = entry.get("baseStats", {})
        index[sid] = {
            "types": entry.get("types", []),
            "atk": base.get("atk", 0),
            "def": base.get("def", 0),
            "hp": base.get("hp", 0),
        }
    return index


def build_lookup(gamemaster: dict, rankings: list) -> dict:
    """
    Build species -> lookup entry from the Great League rankings list.

    Rankings entries are a plain JSON list; each item carries:
      speciesId, speciesName, rating (rank score), score,
      moveset (recommended fast + 2 charged moves),
      stats {atk, def, hp}.
    Base stats and types come from the gamemaster species index.
    """
    species_index = build_species_index(gamemaster)

    lookup = {}
    # Rankings are ordered best-first; rank = position in the list (1-based).
    for rank, entry in enumerate(rankings, start=1):
        sid = entry.get("speciesId")
        if not sid:
            continue
        name = entry.get("speciesName", sid)
        moveset = entry.get("moveset", [])
        fast_move = moveset[0] if moveset else None
        charged_moves = moveset[1:3] if len(moveset) > 1 else []

        species = species_index.get(sid, {})
        lookup[sid] = {
            "name": name,
            "rank": rank,
            "score": entry.get("score", entry.get("rating", 0)),
            "types": species.get("types", []),
            "fast_move": fast_move,
            "charged_moves": charged_moves,
            "atk": species.get("atk", 0),
            "def": species.get("def", 0),
            "hp": species.get("hp", 0),
        }
    return lookup


def print_top_25(lookup: dict, n: int = 25) -> None:
    """Print the top n species by rank to verify the lookup."""
    top = sorted(lookup.values(), key=lambda x: x["rank"])[:n]
    print(f"\n=== TOP {len(top)} GREAT LEAGUE (1500) SPECIES ===\n")
    hdr = f"{'Rank':>4}  {'Species':<24} {'Score':>7}  {'Types':<16} {'Fast':<16} {'Charged':<32} {'A/D/H'}"
    print(hdr)
    print("-" * len(hdr))
    for e in top:
        types = "/".join(e["types"]) if e["types"] else "?"
        charged = ", ".join(e["charged_moves"]) if e["charged_moves"] else "-"
        print(
            f"{e['rank']:>4}  {e['name']:<24} {e['score']:>7}  {types:<16} "
            f"{(e['fast_move'] or '-'):<16} {charged:<32} "
            f"{e['atk']}/{e['def']}/{e['hp']}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download and cache PvPoke GitHub data; build Great League lookup."
    )
    parser.add_argument(
        "--refresh", action="store_true",
        help="Force re-download from GitHub even if today's cache exists.",
    )
    parser.add_argument(
        "--top", type=int, default=25, metavar="N",
        help="How many top-ranked species to print (default 25).",
    )
    args = parser.parse_args()

    gm_path = cache_path("gamemaster.json")
    rk_path = cache_path("rankings-1500.json")

    download(GAMEMASTER_PATH, gm_path, refresh=args.refresh)
    download(RANKINGS_1500_PATH, rk_path, refresh=args.refresh)

    gamemaster = load_json(gm_path)
    rankings = load_json(rk_path)
    if not isinstance(rankings, list):
        sys.exit("[error] unexpected rankings format: expected a JSON list")

    lookup = build_lookup(gamemaster, rankings)
    print(f"[info] Built lookup for {len(lookup)} species in Great League rankings")

    print_top_25(lookup, n=args.top)


if __name__ == "__main__":
    main()

"""pogo-ranker entry point (scaffold).

Planned flow (features not yet implemented):
1. Locate the iPhone Mirroring window on macOS.
2. Navigate Pokémon storage screens read-only, with random 1.5-4 s pacing.
3. Capture + OCR each Pokémon's stats (vision/).
4. Compute Great League value against cached PvPoke data (calc/ + data/).
5. Write a ranked spreadsheet (export/).

A global hotkey (default Escape) aborts immediately.
Hard rules enforced in config.toml: read-only, human-like pacing,
no GPS spoofing, no private API calls, no Niantic network traffic.
"""

from __future__ import annotations


def main() -> None:
    raise NotImplementedError("Scaffold only: scan/rank features are not built yet.")


if __name__ == "__main__":
    main()

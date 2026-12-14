"""Mouse/keyboard control on the mirroring window.

Responsibility (future):
- Navigate Pokémon storage screens via clicks/scroll/keys only.
- Human-like pacing: random 1.5-4 s delays between actions.
- Global abort hotkey (default Escape) stops immediately.

HARD RULES:
- Read-only navigation. NEVER power up, evolve, transfer, trade, catch,
  or spend Stardust/Candy/XP.
- Input events are sent to the mirroring window only.
"""

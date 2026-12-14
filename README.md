# pogo-ranker

Scan your Pokémon GO storage via **iPhone Mirroring** on macOS, compute **Great League value**
for each Pokémon, and output a ranked spreadsheet.

## Hard Rules (non-negotiable)

- **Read-only.** This program may only open Pokémon screens and read them. It must NEVER
  power up, evolve, transfer, trade, catch, or spend anything (no Stardust, Candy, or XP).
- **Human-like pacing.** Random 1.5–4 s delays between actions. Configurable max Pokémon per
  session (default 100). A global hotkey aborts immediately.
- **No GPS spoofing, no private API calls, no network traffic to Niantic.**
  Screen capture + input events only.
- **Structure:** `/data` (cached PvPoke data), `/vision` (screen capture + OCR),
  `/control` (mouse/keyboard on the mirroring window), `/calc` (IV and rank math),
  `/export` (spreadsheet).

## Layout

```
pogo-ranker/
├── config.toml        # pacing, session limits, hotkey, window names
├── main.py            # entry point (scaffold only, features TBD)
├── data/              # cached PvPoke rankings/CP data (stub)
├── vision/            # screen capture + OCR of the mirroring window (stub)
├── control/           # mouse/keyboard input on the mirroring window (stub)
├── calc/              # IV math + Great League value ranking (stub)
├── export/            # ranked spreadsheet output (stub)
└── tests/             # future test suite
```

## Setup

Requires macOS with iPhone Mirroring and Python 3.

```bash
cd ~/pogo-ranker
python3 -m venv .venv
source .venv/bin/activate
pip install pyautogui pillow pytesseract pynput opencv-python openpyxl pandas requests
brew install tesseract   # OCR engine
```

Permissions macOS will require (System Settings → Privacy & Security):

- **Screen Recording** — for the Terminal/app running this script (to capture the mirroring window).
- **Accessibility** — for synthetic mouse/keyboard input (only navigates Pokémon screens; never modifies anything).

## Status

Scaffold only. No features implemented yet. Modules contain docstring stubs describing
their intended responsibility. PvPoke data caching (`/data`) will read from public PvPoke
sources into local cache files — never live Niantic APIs.

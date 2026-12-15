# pogo-ranker

Scan your Pokémon GO storage via **iPhone Mirroring** on macOS, compute **Great League value**
for each Pokémon, and output a ranked spreadsheet.

## Hard Rules

- **No GPS spoofing, no private API calls, no network traffic to Niantic.**
  Screen capture + input events only. Rankings come from cached public PvPoke data.
- **Write/automation actions are opt-in and OFF by default.** The program starts in a
  read-only scanning mode. Renaming, powering up, evolving, transferring, or spending
  (Stardust/Candy/XP) only happen if the user explicitly enables them in `config.toml`.
- **Human-like pacing.** Random 1.5–4 s delays between actions. Configurable max Pokémon per
  session (default 100). A global hotkey aborts immediately.
- **Safe by default.** Renaming uses PGSharp-style patterns (Pokemon ID / IV / custom).
  Renames are reversible via the app and never destroy data.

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

Core pipeline implemented and unit-tested (39 tests, all passing):

- **`vision/`** — window discovery + retina-safe capture (`window_capture.py`,
  `coordinates.py`), Apple Vision OCR (`ocr_vision.py`), IV extraction
  (`iv_extract.py`), region calibration (`calibrate.py`).
- **`calc/`** — Great League CP math, IV spread enumeration, appraisal matching,
  max-level-under-1500-CP (`great_league_math.py`).
- **`pokedex.py`** — species base-stats lookup + max-level math.
- **`control/`** — Quartz mouse/keyboard input with retina coordinate fixes,
  human-like pacing, Escape abort hotkey, batch rename (`rename.py`).
- **`export/`** — Great League value scoring + ranked `.xlsx` output.
- **`scanner.py`** — orchestrator wiring it all together behind a `ScreenDriver`
  abstraction, so the full scan pipeline is testable offline with a mock driver.
- **`main.py`** — entry point delegates to `scanner.main()`.

The pipeline is wired end-to-end (capture → OCR → IV → rank → export) and fully
unit-tested without a live phone. Live validation against a real Pokémon GO
detail screen is the next step (blocked by the iPhone Mirroring Connect dialog).

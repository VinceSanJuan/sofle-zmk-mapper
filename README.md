# sofle-zmk-mapper

One place to edit, build and flash my Sofle (nice!nano v2 + nice!oled).



## Workflow (VS Code: Ctrl+Shift+P → Tasks: Run Task)

1. **Keymap Editor** — opens http://localhost:8080. Choose *FileSystem*, select this folder once. Edit keys + knobs, save → writes `config/sofle.keymap`.
2. **OLED Editor (Scyan)** — hosted app, commits to GitHub (branch `scyan-oled`). Pull, then build.
3. **Build firmware** — Docker (`zmkfirmware/zmk-build-arm:stable`), output `firmware/*.uf2`. Docker Desktop starts by itself.
4. **Flash** — plug each half directly into the PC, hold Raise + bootloader key (row 2, outer key).
   **Build + Flash** does 3 + 4.

Halves don't pair → `.\scripts\build.ps1 -Reset`, flash `firmware/nice_settings_reset.uf2` to both, then flash again.

## Tools
- `tools/keymap-editor/` — built copy of [nickcoutsos/keymap-editor](https://github.com/nickcoutsos/keymap-editor) (MIT), only files the current build uses.
- Keymap forked from [Hieupham0012/zmk-dongle-corne-sofle](https://github.com/Hieupham0012/zmk-dongle-corne-sofle).
- `scripts/build.ps1` → `scripts/build_targets.py` (runs in Docker, mirrors ZMK's GitHub build).
- `scripts/flash.ps1` — local by default; `-GitHub` downloads from GitHub Actions instead.

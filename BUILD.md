# Build Instructions

This repository contains the Python source code for the executable components used by three mods:

- `QuestRadar/QuestRadarOverlay.exe`
- `ChestRadar/ChestRadarOverlay.exe`
- `TeamSkillsViewer/TeamSkillsViewer.exe`
- `TeamSkillsViewer/AGENT/TeamSkillsCLI.exe`

The Lua mods and `.pak` mods do not require compilation.

## Requirements

- Windows 10/11 x64
- Python 3.11 or newer (64-bit, with Tcl/Tk available — required for the desktop overlays and TeamSkillsViewer)
- PyInstaller

Install PyInstaller from PowerShell:

```powershell
python -m pip install --upgrade pyinstaller
```

All source files use only the Python standard library at runtime.

## 1. Build QuestRadarOverlay.exe

Run from the repository root:

```powershell
cd QuestRadar\source
pyinstaller --noconfirm --clean --onefile --windowed --name QuestRadarOverlay quest_overlay.py
```

Copy the generated `dist\QuestRadarOverlay.exe` to:

```text
QuestRadar\QuestRadarOverlay.exe
```

## 2. Build ChestRadarOverlay.exe

Run from the repository root:

```powershell
cd ChestRadar\source
pyinstaller --noconfirm --clean --onefile --windowed --name ChestRadarOverlay radar_overlay.py
```

Copy the generated `dist\ChestRadarOverlay.exe` to:

```text
ChestRadar\ChestRadarOverlay.exe
```

## 3. Build TeamSkillsViewer.exe and TeamSkillsCLI.exe

Both applications are built from the same source file, `TeamSkillsViewer/source/team_skills.py`:

- GUI build: windowed, includes `data.json`, `assets/app.ico`, and version metadata
- CLI build: console, includes `data.json` and CLI version metadata

Run from the repository root:

```powershell
cd TeamSkillsViewer\source
pyinstaller --noconfirm --clean --onefile --windowed --name TeamSkillsViewer --icon assets\app.ico --add-data "data.json;." --add-data "assets;assets" --version-file assets\version_info.txt team_skills.py
pyinstaller --noconfirm --clean --onefile --console --name TeamSkillsCLI --add-data "data.json;." --version-file assets\version_info_cli.txt team_skills.py
```

Copy the generated files to:

```text
TeamSkillsViewer\TeamSkillsViewer.exe
TeamSkillsViewer\AGENT\TeamSkillsCLI.exe
```

## Repacking release ZIPs

The release packages in `dist/` contain the mod files and their documentation in the same layout as the corresponding mod folders:

- `QuestRadar_v1.0.0.zip` → `Binaries/Win64/ue4ss/Mods/QuestRadar/...`
- `ChestRadar_v1.0.0.zip` → `Binaries/Win64/ue4ss/Mods/ChestRadar/...`
- `TeamSkillsViewer_v1.0.0.zip` → `TeamSkillsViewer/...`

Keep the generated executables and the accompanying scripts/docs together when repacking; the overlay exes read `quest_radar.txt` / `radar.txt` from the same directory as the executable.

## Notes

- The builds are unsigned. Windows Defender SmartScreen or antivirus software may show a warning for PyInstaller single-file executables; users can verify the files against the included `SHA256SUMS.txt` (TeamSkillsViewer) or rebuild from this repository.
- TeamSkillsViewer's own license is in `TeamSkillsViewer/LICENSE.txt`; original mod code is MIT-licensed as described in the root `LICENSE`.
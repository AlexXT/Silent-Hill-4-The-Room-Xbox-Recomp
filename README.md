# Silent Hill 4: The Room (Xbox) Recomp

A native PC port of the original Xbox version of **Silent Hill 4: The Room**, made by
statically recompiling the game's Xbox executable (XBE) into native x86-64 code with
[Xbox XBE Recomp](https://github.com/TGP482/XboxXBE-Recomp). The original game code runs
natively - there is no emulator - with the Xbox hardware services provided by the SDK's
runtime and Direct3D 8 translated to Direct3D 12.

> [!NOTE]
> This project does **not** include any original game assets. You must own the game and
> provide its files yourself. The optional **texture pack** described below contains only
> AI-upscaled derivatives of the game's own textures - it is not playable on its own.
> Silent Hill 4: The Room is (c) Konami. This is an unofficial fan project, not
> affiliated with or endorsed by Konami.

## Screenshots

| | |
| --- | --- |
| ![Kitchen in Room 302](docs/screenshots/kitchen.png) | ![The chained front door](docs/screenshots/chained-door.png) |
| ![Henry in a hallway](docs/screenshots/hallway.png) | |

## Status

The game boots, the apartment section plays at full speed, and cutscenes and gameplay
transitions work. Known issues:

- XMV movies play with a flicker (the software XMV decoder cannot always keep up with the
  display, and some frames come out black). Pressing **Start** skips a movie.
- The frame rate is capped at 30 FPS, which is the rate the original game logic was written
  for. Running it at 60 FPS doubles the speed of animations.

## Installation

1. Put your game files in the `assets` folder beside the exe - an ISO, or the extracted
   files with `default.xbe` beside the game's folders.
2. Run `sh4.exe`.
3. Settings live in `settings.toml` beside the exe, or press **F1** in game.

## Texture pack (v0.2.0)

v0.2.0 adds an optional AI-upscaled texture pack: every texture in the game's `.bin`
archives (3,910 pictures, 2,985 unique) upscaled 2x with Real-ESRGAN. Replacements are
matched at runtime by a hash of the decoded pixels, so they apply wherever a picture is
used - no save-game or level-specific setup needed. The 43 most prominent pictures also
got a slower TTA + unsharp pass.

The pack ships as four zips attached to the
[v0.2.0 release](https://github.com/AlexXT/Silent-Hill-4-The-Room-Xbox-Recomp/releases/tag/v0.2.0):

1. Download all four `SH4-Textures-v0.2.0-partN.zip` files.
2. Extract **each one** into the folder that holds `sh4.exe`. Every part contains a
   `textures` folder, so Windows merges them into one - choose *Replace* if it asks.
3. You should end up with about 2,985 `.bgra` files (~8.5 GB) in `textures`.
4. Delete the zips afterwards to reclaim about 4 GB.

`TEXTURES.txt` in the main download has the full instructions and checksums. Set
`XBE_TEXTURE_PACK` to have the game read the pack from another folder. The pack needs
~8.5 GB of disk space and roughly 1 GB of extra video memory.

Recommended settings (already in the shipped `settings.toml`, or use the **F1** menu):
`render_percent = 150`, `sharpen = 25`, `msaa = 'msaa4'`, `fps_cap = 30`.

## Controls

Keyboard defaults (a controller works too):

| Keyboard | Xbox |
| --- | --- |
| Arrow keys | Move |
| J / L / I / K | Camera |
| Enter / Space | A |
| Esc / P | Start |
| Tab | Back |
| Q | X |
| E | Y |

## Features

- Native x86-64 execution of the original game code, no emulator.
- Direct3D 12 renderer with resolution scaling, MSAA/SMAA, anisotropic filtering and FXAA.
- In-game settings window (**F1**): display, renderer, controls, sticks, wheels.
- Xbox, PlayStation and Switch controllers through SDL, with hot plugging.
- Works from a real Xbox ISO or extracted game files.
- Optional AI-upscaled 2x texture pack, matched by content hash, with sharp 2D/HUD pictures.

## Building

### 1. Clone the repository

```
git clone <this repository>
```

### 2. Add the game files

Place your extracted game data in `assets/`. `assets/default.xbe` must be present, with the
game's folders beside it.

### 3. Install the toolchain

Visual Studio 2022 with **Desktop development with C++**, the **C++ Clang tools for
Windows** and **C++ CMake tools for Windows** (`build.bat` offers to install the last two).

### 4. Build

Run `build.bat`. The first build scans and recompiles the XBE and can take 30-90 minutes.
The exe is written to `out\build\release\sh4.exe`.

## Credits

- [Konami](https://www.konami.com/) and Team Silent for creating Silent Hill 4: The Room.
- [Xbox XBE Recomp](https://github.com/TGP482/XboxXBE-Recomp) - the recompiler, runtime
  and SDK this project is built on - and everyone who contributed to the SDK and its
  forks, whose Xbox kernel, Direct3D 8 and hardware emulation make these ports possible.
- [XenonRecomp](https://github.com/hedge-dev/XenonRecomp) for the overridable function
  layout and instruction hooks.
- [Zydis](https://github.com/zyantific/zydis) for decoding x86 instructions.
- [toml++](https://github.com/marzer/tomlplusplus) for the configuration files.
- [Dear ImGui](https://github.com/ocornut/imgui) for the settings overlay.
- [SDL](https://github.com/libsdl-org/SDL) for the window, input and controllers.
- [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) for the AI upscaling models used
  to build the optional texture pack.
- The [Silent Hill Noesis plugins](https://github.com/Sparagas/Silent-Hill) by
  Laurynas Zubavičius and Rodolfo Nuñez, which documented the Xbox `.bin` texture format
  that `scripts/dump_sh4_textures.py` decodes.

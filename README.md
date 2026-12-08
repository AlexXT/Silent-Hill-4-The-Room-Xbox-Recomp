# Silent Hill 4: The Room (Xbox) Recomp

A native PC port of the original Xbox version of **Silent Hill 4: The Room**, made by
statically recompiling the game's Xbox executable (XBE) into native x86-64 code with
[Xbox XBE Recomp](https://github.com/TGP482/XboxXBE-Recomp). The original game code runs
natively - there is no emulator - with the Xbox hardware services provided by the SDK's
runtime and Direct3D 8 translated to Direct3D 12.

> [!NOTE]
> This project does **not** include any game assets. You must own the game and
> provide its files yourself. It ships tools that let you build upscaled textures
> from your own copy - no upscaled textures are distributed. Silent Hill 4:
> The Room is (c) Konami. This is an unofficial fan project, not affiliated with
> or endorsed by Konami.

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
- MSAA (2x/4x/8x) draws a dark quad over the sky in some window views. Keep **MSAA off**
  until this is fixed. For antialiasing, use `render_percent` (150-200) and the sharpening
  slider instead; on a 30 FPS game, supersampling is cheap and does not break the sky.

## Installation

1. Put your game files in the `assets` folder beside the exe - an ISO, or the extracted
   files with `default.xbe` beside the game's folders. The recompiled code was made from
   the **English XBE with SHA-1 `151ec7a59a4a25d277c608c8bccf2c2c48aa1ea3`**; other
   releases (including other English/NTSC revisions) are rejected at launch. Check yours
   with `Get-FileHash .\assets\default.xbe -Algorithm SHA1` (PowerShell) before asking.
2. Run `sh4.exe`.
3. Settings live in `settings.toml` beside the exe, or press **F1** in game. There is
   also a standalone `config.exe` (see below).

## Standalone PC settings (`config.exe`)

`tools/config/config.exe` edits the same `settings.toml` as the in-game menu, in the style
of Halo 2 Recomp's config tool: copy it beside `sh4.exe`, close the game, run it, change
the PC options and press **Save**. It preserves wheel bindings, controller maps, comments
and unknown keys. Built from `config.cs` with `build_config.bat` (.NET Framework 4, already
on Windows); only the source is in the repo.

## Optional: build an upscaled texture pack

The project ships **tools, not textures**. You can build a 2x AI-upscaled pack from your
own copy of the game; the loader reads it from `textures` beside `sh4.exe`, or from the
folder in `XBE_TEXTURE_PACK`. Replacements are matched by a hash of the decoded pixels,
so they apply wherever a picture is used.

1. `pip install pillow` and download the
   [Real-ESRGAN ncnn-vulkan Windows build](https://github.com/xinntao/Real-ESRGAN/releases)
   (the zip includes the models).
2. Run, pointing at your game's `data` folder (the one with the `.bin` archives):

   ```
   python scripts/build_texture_pack.py <game data folder> textures --realesrgan <path to exe>
   ```

3. Launch the game. `TEXTURES.txt` in the release has the same steps.

That dumps all 3,910 textures, upscales them 2x and writes ~2,985 hash-keyed `.bgra`
files (~8.5 GB). Expect 30-60 minutes of GPU time. `--mode best` uses the slower 4x
model, `--tta` averages flipped passes, `--fresh` restarts an interrupted build; see
`--help`. `scripts/dump_sh4_textures.py` can also be used on its own.

Recommended settings (already in the shipped `settings.toml`, or use the **F1** menu):
`render_percent = 150`, `sharpen = 25`, `msaa = 'off'`, `fps_cap = 30`,
`anisotropic_filtering = 16`, `mip_bias = -0.5`. Raise `render_percent` to 200 and/or
enable SMAA for even cleaner edges; MSAA stays off because of the sky artifact above.
`mip_bias` (F1: "Texture crispness") sharpens textures at distance; 0 keeps the game's
own choice.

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
- In-game settings window (**F1**): display, renderer, controls, sticks, wheels, plus a standalone `config.exe`.
- Xbox, PlayStation and Switch controllers through SDL, with hot plugging.
- Works from a real Xbox ISO or extracted game files.
- Support for locally-built AI-upscaled textures (content-hash matched), plus sharp 2D/HUD pictures.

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
- [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) for the optional AI upscaling
  used by `scripts/build_texture_pack.py`.
- The [Silent Hill Noesis plugins](https://github.com/Sparagas/Silent-Hill) by
  Laurynas Zubavičius and Rodolfo Nuñez, which documented the Xbox `.bin` texture format
  that `scripts/dump_sh4_textures.py` decodes.

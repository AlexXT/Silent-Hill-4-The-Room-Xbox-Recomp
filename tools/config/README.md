# config.exe - standalone PC settings editor

A small WinForms app that edits `settings.toml` beside `sh4.exe`, like Halo 2 Recomp's
`config.exe`. No installer, no Python: Windows 7+ with .NET Framework 4 (preinstalled)
runs it directly.

## Use
1. Close the game. The app refuses to run while `sh4.exe` is open: the game loads
   `settings.toml` only at launch and its F1 menu would save stale values over yours.
2. Put `config.exe` beside `sh4.exe`.
3. Run it, change the PC options, press **Save**.
4. Start `sh4.exe` - settings are read at launch.

It can only be opened while the game is closed (see above). The in-game **F1** menu
remains for live changes and rewrites all host keys when you change one.

## What it edits
Display mode, aspect, render scale, frame-rate cap, MSAA, FXAA, SMAA, sharpen, CRT
effect, renderer, anisotropic filtering, sharp 2D/HUD, enhanced world textures and
Show FPS. It writes only those keys; wheel bindings, controller maps, comments and
any unknown keys are preserved byte-for-byte in place.

## Build
Run `build_config.bat` (uses the .NET Framework compiler already on Windows), or:

```
csc /nologo /target:winexe /out:config.exe /r:System.Windows.Forms.dll /r:System.Drawing.dll config.cs
```

`config.exe` (12 KB) is built from `config.cs`; only the source is committed.

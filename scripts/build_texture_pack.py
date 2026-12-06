#!/usr/bin/env python3
"""Build an AI-upscaled texture pack for Silent Hill 4 (Xbox) Recomp, locally.

Nothing is distributed: this reads your own game's .bin archives, upscales the
textures with Real-ESRGAN, and writes the hash-keyed .bgra files the game loads
from its "textures" folder (or XBE_TEXTURE_PACK).

Requirements:
  - Python 3 + Pillow          pip install pillow
  - Real-ESRGAN ncnn-vulkan    https://github.com/xinntao/Real-ESRGAN/releases
    (the Windows zip includes the models folder)
  - your own copy of the game's data folder, the one holding the .bin archives

Example:
  python scripts/build_texture_pack.py "C:\\SH4\\assets\\data" "C:\\SH4\\textures" ^
      --realesrgan "C:\\tools\\realesrgan-ncnn-vulkan.exe"

The first run dumps 3,910 PNGs, upscales them in batches of 1,000 and writes about
2,985 .bgra files (8.5 GB). Re-running resumes: the dump and each finished batch are
reused. Use --fresh to start over. All detail is in --help; the README has the short
version.
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dump_sh4_textures as dump  # noqa: E402

try:
    from PIL import Image, ImageFilter
except ImportError:
    sys.exit("Pillow is required: pip install pillow")

MASK = (1 << 64) - 1
K0 = 0x9E3779B97F4A7C15
K1 = 0xE7037ED1A0B428DB
SEED = 1469598103934665603


def mix(a, b):
    r = (a * b) & ((1 << 128) - 1)
    return (r & MASK) ^ (r >> 64)


def sdk_hash(data):
    """gpu::Hash() from the SDK, over decoded BGRA level 0 pixels."""
    seed = (SEED ^ K0) & MASK
    i, n = 0, len(data)
    while i + 16 <= n:
        x = int.from_bytes(data[i:i + 8], 'little')
        y = int.from_bytes(data[i + 8:i + 16], 'little')
        seed = mix(x ^ K1, y ^ seed)
        i += 16
    r = n - i
    if r:
        if r >= 8:
            x = int.from_bytes(data[i:i + 8], 'little')
            y = int.from_bytes(data[n - 8:n], 'little')
        else:
            x = int.from_bytes(data[i:i + r], 'little')
            y = 0
        seed = mix(x ^ K1, (y ^ seed ^ r) & MASK)
    return mix(seed ^ K0, (n ^ K1) & MASK)


def to_bgra(path, size=None, unsharp=0):
    with Image.open(path) as im:
        if size:
            im = im.resize(size, Image.LANCZOS)
        if unsharp:
            im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=unsharp, threshold=3))
        rgba = im.convert('RGBA').tobytes()
        w, h = im.size
    out = bytearray(len(rgba))
    out[0::4] = rgba[2::4]
    out[1::4] = rgba[1::4]
    out[2::4] = rgba[0::4]
    out[3::4] = rgba[3::4]
    return w, h, bytes(out)


def do_dump(data_dir, work, records_path):
    if records_path.exists():
        return [tuple(r) for r in json.loads(records_path.read_text(encoding='utf-8'))]
    dump_dir = work / 'dump'
    dump_dir.mkdir(parents=True, exist_ok=True)
    records = []
    files = sorted(data_dir.glob('*.bin'))
    if not files:
        sys.exit('no .bin files found in %s' % data_dir)
    for f in files:
        data = f.read_bytes()
        for block, off in dump.bin_image_blocks(data):
            try:
                decoded = dump.decode_chunk(data[off:])
            except dump.Unsupported:
                continue
            for image, palette, w, h, fmt, rgba, bgra in decoded:
                name = '%06d.png' % len(records)
                dump.write_png(dump_dir / name, w, h, rgba)
                records.append([name, w, h, '%016x' % sdk_hash(bgra)])
    records_path.write_text(json.dumps(records), encoding='utf-8')
    print('dumped %d pictures from %d .bin files' % (len(records), len(files)))
    return [tuple(r) for r in records]


def do_upscale(records, work, args):
    batches = [records[i:i + args.batch_size] for i in range(0, len(records), args.batch_size)]
    model = 'realesr-animevideov3' if args.mode == 'fast' else 'realesrgan-x4plus'
    scale = 2 if args.mode == 'fast' else 4
    jobs = '4:4:4' if args.mode == 'fast' else '3:3:3'
    for n, batch in enumerate(batches, 1):
        bd = work / ('batch_%03d' % n)
        inp, out = bd / 'in', bd / 'out'
        inp.mkdir(parents=True, exist_ok=True)
        out.mkdir(parents=True, exist_ok=True)
        for name, w, h, digest in batch:
            src, dst = work / 'dump' / name, inp / name
            if not dst.exists():
                shutil.copy2(src, dst)
        if all((out / name).exists() for name, w, h, digest in batch):
            continue
        cmd = [str(args.realesrgan), '-i', str(inp), '-o', str(out), '-s', str(scale),
               '-n', model, '-m', str(args.models), '-g', str(args.gpu),
               '-j', jobs, '-f', 'png']
        if args.tta:
            cmd.append('-x')
        print('upscaling batch %d/%d (%d pictures, %s)' % (n, len(batches), len(batch), model), flush=True)
        subprocess.run(cmd, check=True)
    return batches


def do_pack(records, batches, work, args):
    args.output.mkdir(parents=True, exist_ok=True)
    written = 0
    for n, batch in enumerate(batches, 1):
        bd = work / ('batch_%03d' % n)
        for name, w, h, digest in batch:
            up = bd / 'out' / name
            if not up.exists():
                continue
            size = (w * 2, h * 2) if args.mode == 'best' else None
            pw, ph, pixels = to_bgra(up, size, args.unsharp)
            with (args.output / (digest + '.bgra')).open('wb') as f:
                f.write(pw.to_bytes(4, 'little') + ph.to_bytes(4, 'little') + pixels)
            written += 1
    print('wrote %d replacements into %s' % (written, args.output))
    print('unique files: %d' % len(list(args.output.glob('*.bgra'))))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('data', type=Path, help="your game's data folder (the .bin archives)")
    ap.add_argument('output', type=Path, help='pack folder, e.g. textures beside sh4.exe')
    ap.add_argument('--realesrgan', type=Path, required=True, help='realesrgan-ncnn-vulkan executable')
    ap.add_argument('--models', type=Path, help='Real-ESRGAN models folder (default: beside the exe)')
    ap.add_argument('--work', type=Path, help='scratch folder (default: <output>_build)')
    ap.add_argument('--mode', choices=('fast', 'best'), default='fast',
                    help='fast: animevideov3 2x (default); best: x4plus 4x downsampled to 2x')
    ap.add_argument('--batch-size', type=int, default=1000, help='pictures per Real-ESRGAN run')
    ap.add_argument('--gpu', default='0', help='Real-ESRGAN -g device id')
    ap.add_argument('--tta', action='store_true', help='enable test-time augmentation (much slower)')
    ap.add_argument('--unsharp', type=int, default=0, help='unsharp mask percent after downsampling')
    ap.add_argument('--fresh', action='store_true', help='ignore any previous dump/batches')
    args = ap.parse_args()

    if not args.data.is_dir():
        ap.error('data folder does not exist: %s' % args.data)
    if not args.realesrgan.is_file():
        ap.error('Real-ESRGAN executable not found: %s' % args.realesrgan)
    if args.models is None:
        args.models = args.realesrgan.parent / 'models'
    if not args.models.is_dir():
        ap.error('models folder not found: %s (use --models)' % args.models)
    if args.work is None:
        args.work = args.output.with_name(args.output.name + '_build')
    args.work.mkdir(parents=True, exist_ok=True)
    if args.fresh:
        for p in args.work.iterdir():
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()

    records = do_dump(args.data, args.work, args.work / 'records.json')
    batches = do_upscale(records, args.work, args)
    do_pack(records, batches, args.work, args)
    return 0


if __name__ == '__main__':
    sys.exit(main())

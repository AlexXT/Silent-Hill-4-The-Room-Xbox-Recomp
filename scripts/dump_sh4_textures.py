#!/usr/bin/env python3
"""Dump every texture in Silent Hill 4 (Xbox) .bin archives as PNG.

This is a standalone version of the Noesis plugins tex_sh4_bin.py and
tex_sh4_textures.py by Laurynas Zubavičius (Sparagas) and Rodolfo Nuñez
(roocker666), from https://github.com/Sparagas/Silent-Hill. No Noesis or
third-party Python modules are needed: PNG is written with zlib.

Only the Xbox format is decoded: 8-bit paletted, Morton-swizzled pictures in
a SH4 texture chunk. PC (RGBA8888/DXT) and PS2 chunks are reported and
skipped. Nothing is written into the game's archives.

Usage:
  python scripts/dump_sh4_textures.py <assets/data> <output folder> [options]

Options:
  --bin NAME     only process the named .bin file (repeatable)
  --limit N      only process the first N .bin files
  --flat         put all PNGs in one folder instead of one folder per .bin

Output:
  <output>/<bin name>/block<block>_image<image>_pal<palette>.png
  <output>/manifest.jsonl   one line per exported picture, with SHA256 hashes
                            of the decoded pixels in RGBA and BGRA byte order
                            (BGRA matches the SDK's gpu::DecodeBgra output)
  <output>/summary.json     counts, skipped files and unsupported blocks
"""

import argparse
import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path


def u16(data, off):
    return struct.unpack_from('<H', data, off)[0]


def u32(data, off):
    return struct.unpack_from('<I', data, off)[0]


def png_chunk(tag, payload):
    return (struct.pack('>I', len(payload)) + tag + payload +
            struct.pack('>I', zlib.crc32(tag + payload) & 0xffffffff))


def write_png(path, width, height, rgba):
    stride = width * 4
    raw = b''.join(b'\x00' + rgba[y * stride:(y + 1) * stride] for y in range(height))
    png = b'\x89PNG\r\n\x1a\n'
    png += png_chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0))
    png += png_chunk(b'IDAT', zlib.compress(raw, 6))
    png += png_chunk(b'IEND', b'')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def morton_masks(width, height):
    # same bit layout as the SDK's SwizzleMasks: x, y interleaved from bit 0,
    # an axis drops out once its Log2 bits are used up
    mx = my = 0
    bit = 1
    lx, ly = (width.bit_length() - 1), (height.bit_length() - 1)
    for i in range(max(lx, ly)):
        if i < lx:
            mx |= bit
            bit <<= 1
        if i < ly:
            my |= bit
            bit <<= 1
    return mx, my


def deposit(value, mask):
    out = 0
    bit = 1
    while mask:
        low = mask & -mask
        if value & bit:
            out |= low
        mask &= mask - 1
        bit <<= 1
    return out


def bin_image_blocks(data):
    """Offsets of the chunks in a SH4 .bin that hold texture headers."""
    if len(data) < 8:
        return []
    count = u32(data, 0)
    if count == 0 or count > 100000 or 4 + count * 4 > len(data):
        return []
    blocks = []
    for i, off in enumerate(struct.unpack_from('<%dI' % count, data, 4)):
        if off + 4 > len(data):
            continue
        first, second = data[off:off + 2], data[off + 2:off + 4]
        if first == second and first not in (b'\x00\x00', b'\xff\xff'):
            blocks.append((i, off))
    return blocks


class Unsupported(Exception):
    pass


def decode_chunk(chunk, stats=None):
    """Decode an Xbox texture chunk into (image, palette label, w, h, fmt, rgba) records."""
    if len(chunk) < 0x20:
        raise Unsupported('chunk too short')
    n = u16(chunk, 0)
    if n == 0 or n > 4096 or 0x10 + n * 8 > len(chunk):
        raise Unsupported('bad image count')
    offsets = struct.unpack_from('<%dI' % (2 * n), chunk, 0x10)
    idx_off, pal_off = offsets[:n], offsets[n:]

    idx = []  # w, h, format, swizzle, header-relative data offset
    for off in idx_off:
        if off + 16 > len(chunk):
            raise Unsupported('bad index header')
        idx.append((u32(chunk, off), u32(chunk, off + 4), chunk[off + 8], chunk[off + 9], u32(chunk, off + 12)))

    pal = []  # palette count, header-relative palette offset
    for off in pal_off:
        if off + 16 > len(chunk):
            raise Unsupported('bad palette header')
        pal.append((u32(chunk, off + 4), u32(chunk, off + 12)))

    # The Noesis plugin tells the platforms apart by two repeated data offsets
    # in the first image's index and palette headers. Only Xbox is handled here.
    base_i, base_p = idx_off[0] + idx[0][4], pal_off[0] + pal[0][1]
    if (base_i + 44 >= len(chunk) or base_p + 44 >= len(chunk) or
            u32(chunk, base_i + 4) != u32(chunk, base_i + 44) or
            u32(chunk, base_p + 4) != u32(chunk, base_p + 44)):
        raise Unsupported('not an Xbox texture chunk (PC or PS2)')

    out = []
    for i in range(n):
        w, h, fmt, swizzle, rel = idx[i]
        if not w or not h or w > 4096 or h > 4096:
            if stats is not None:
                stats['bad_size'] += 1
            continue
        if fmt not in (8, 19, 4, 20):  # 19/20 are the Xbox's on-disk 8/4-bit formats
            if stats is not None:
                stats['other_format'][fmt] = stats['other_format'].get(fmt, 0) + 1
            continue
        num_pal, prel = pal[i]
        ib, pb = idx_off[i] + rel, pal_off[i] + prel
        if ib + 48 > len(chunk) or pb + 48 > len(chunk):
            continue
        idx_data_at = ib + u32(chunk, ib + 4)
        pal_data_at = pb + u32(chunk, pb + 4)
        pixels = w * h
        if idx_data_at + pixels > len(chunk):
            continue
        idx_data = chunk[idx_data_at:idx_data_at + pixels]
        mx, my = morton_masks(w, h)
        xo = [deposit(x, mx) for x in range(w)]
        yo = [deposit(y, my) for y in range(h)]

        # 8-bit: 256-colour palettes. 4-bit: 16 sub-palettes of 16 colours,
        # each in a 64 byte run; an all-zero run is unused.
        palettes = []
        for j in range(num_pal):
            p = pal_data_at + j * 1024
            if p + 1024 > len(chunk):
                break
            if fmt in (8, 19):
                palettes.append((str(j), chunk[p:p + 1024]))
            else:
                for k in range(16):
                    sub = chunk[p + k * 64:p + (k + 1) * 64]
                    if len(sub) < 64 or sub[:8] == b'\x00' * 8:
                        continue
                    palettes.append(('%d_%d' % (j, k), sub))

        for label, palette in palettes:
            rgba = bytearray(pixels * 4)
            bgra = bytearray(pixels * 4)
            for y in range(h):
                row = y * w * 4
                src_y = yo[y]
                for x in range(w):
                    src = src_y | xo[x]
                    c = idx_data[src] * 4
                    if c + 3 >= len(palette):
                        continue
                    d = row + x * 4
                    rgba[d] = palette[c + 2]      # R
                    rgba[d + 1] = palette[c + 1]  # G
                    rgba[d + 2] = palette[c]      # B
                    rgba[d + 3] = palette[c + 3]  # A
                    bgra[d] = palette[c]
                    bgra[d + 1] = palette[c + 1]
                    bgra[d + 2] = palette[c + 2]
                    bgra[d + 3] = palette[c + 3]
            out.append((i, label, w, h, fmt, bytes(rgba), bytes(bgra)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('input', type=Path, help='the game\'s assets/data folder')
    ap.add_argument('output', type=Path, help='folder for PNGs and the manifest')
    ap.add_argument('--bin', action='append', help='only this .bin file (repeatable)')
    ap.add_argument('--limit', type=int, help='only the first N .bin files')
    ap.add_argument('--flat', action='store_true', help='write all PNGs into one folder')
    args = ap.parse_args()

    if not args.input.is_dir():
        ap.error('input folder does not exist: %s' % args.input)
    files = sorted(args.input.glob('*.bin'))
    if args.bin:
        wanted = set(n.lower() for n in args.bin)
        files = [f for f in files if f.name.lower() in wanted]
    if args.limit is not None:
        files = files[:args.limit]
    args.output.mkdir(parents=True, exist_ok=True)

    manifest = args.output / 'manifest.jsonl'
    records = 0
    skipped = []
    skipped_images = []
    with manifest.open('w', encoding='utf-8') as mf:
        for f in files:
            data = f.read_bytes()
            blocks = bin_image_blocks(data)
            pictures = 0
            for block_index, off in blocks:
                stats = {'bad_size': 0, 'other_format': {}}
                try:
                    decoded = decode_chunk(data[off:], stats)
                except Unsupported as e:
                    skipped.append({'bin': f.name, 'block': block_index, 'reason': str(e)})
                    continue
                if stats['bad_size'] or stats['other_format']:
                    skipped_images.append({'bin': f.name, 'block': block_index, **stats})
                for image, palette, w, h, fmt, rgba, bgra in decoded:
                    name = 'block%d_image%d_pal%s.png' % (block_index, image, palette)
                    path = args.output / (name if args.flat else Path(f.stem) / name)
                    write_png(path, w, h, rgba)
                    row = {
                        'bin': f.name, 'block': block_index, 'image': image, 'palette': palette,
                        'width': w, 'height': h, 'format': fmt, 'png': str(path.relative_to(args.output)).replace('\\', '/'),
                        'sha256_rgba': hashlib.sha256(rgba).hexdigest(),
                        'sha256_bgra': hashlib.sha256(bgra).hexdigest(),
                    }
                    mf.write(json.dumps(row) + '\n')
                    pictures += 1
                    records += 1
            print('%s: %d image blocks, %d pictures' % (f.name, len(blocks), pictures))
    summary = {
        'bins': len(files), 'pictures': records,
        'skipped_blocks': skipped[:200], 'skipped_count': len(skipped),
        'skipped_images': skipped_images[:200], 'skipped_images_count': len(skipped_images),
    }
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print('done: %d bins, %d pictures, %d skipped blocks, %d chunks with skipped images -> %s' %
          (len(files), records, len(skipped), len(skipped_images), args.output))
    return 0


if __name__ == '__main__':
    sys.exit(main())

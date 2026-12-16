"""Build Hackneyed HD Linux tarballs. Requires Pillow 13 and resvg-py 0.5."""
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from io import BytesIO
import json
from pathlib import Path
from struct import pack, unpack_from
import tarfile

from PIL import Image
from resvg_py import svg_to_bytes

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'Linux-HD'
SIZES = (16, 18, 20, 22, 24, 26, 28, 30, 32, 36, 40, 42, 44, 48, 52, 54, 56,
         60, 64, 68, 72, 76, 80, 84, 88, 90, 96, 104, 108, 112, 120, 128, 144,
         160, 192, 224, 256)
IMAGE = 0xfffd0002


def original_frames(blob):
    """Keep the author's exact bitmaps at all seven original sizes."""
    magic, header, version, count = unpack_from('<4s3I', blob)
    assert magic == b'Xcur' and version == 0x10000
    frames = {}
    for i in range(count):
        kind, n, offset = unpack_from('<3I', blob, header + i*12)
        assert kind == IMAGE and n in SIZES
        length, _, _, _, w, h = unpack_from('<6I', blob, offset)
        frames.setdefault(n, []).append(blob[offset:offset+length+4*w*h])
    return frames


def render(svg, meta, n):
    png = svg_to_bytes(svg_string=svg, width=n, height=n, skip_system_fonts=True)
    image = Image.open(BytesIO(png)).convert('RGBA')
    assert image.size == (n, n) and image.getbbox()
    # Xcursor stores premultiplied 0xAARRGGBB as little-endian words.
    r, g, b, a = image.convert('RGBa').split()
    pixels = Image.merge('RGBA', (b, g, r, a)).tobytes()
    x, y = (round(meta['hotspot_'+k] * n / meta['nominal_size']) for k in 'xy')
    assert 0 <= x < n and 0 <= y < n
    return pack('<9I', 36, IMAGE, n, 1, n, n, x, y, meta.get('delay', 50)) + pixels


def build_cursor(archive, name, original):
    folder = name.replace('/cursors/', '/cursors_scalable/') + '/'
    frames = json.load(archive.extractfile(folder + 'metadata.json'))
    source = [(archive.extractfile(folder + f['filename']).read().decode(), f) for f in frames]
    original = original_frames(original)
    count = len(SIZES) * len(source)
    table = bytearray(pack('<4s3I', b'Xcur', 16, 0x10000, count))
    data = bytearray()
    for n in SIZES:
        chunks = original[n] if n in original else [render(s, f, n) for s, f in source]
        assert len(chunks) == len(source)
        for chunk in chunks:
            table += pack('<3I', IMAGE, n, 16 + count * 12 + len(data))
            data += chunk
    return table + data


def build_theme(src):
    color = src.parents[1].name
    hand = 'Left' if 'left-handed' in src.name else 'Right'
    theme = f'Hackneyed-HD-{color}-{hand}'
    dest = DEST / color / (theme + '-0.9.3.tar.bz2')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(src) as archive, tarfile.open(dest, 'w:bz2', format=tarfile.GNU_FORMAT) as out:
        for item in archive:
            part = item.name.partition('/')[2]
            info = copy(item)
            info.name = theme + ('/' + part if part else '')
            info.uid = info.gid = info.mtime = 0
            info.uname = info.gname = ''
            if not info.isfile():
                out.addfile(info)
                continue
            data = archive.extractfile(item).read()
            if part.startswith('cursors/'):
                data = build_cursor(archive, item.name, data)
            elif part == 'index.theme':
                data = (f'[Icon Theme]\nName=Hackneyed HD {color} {hand}\n'
                        'Comment=Hackneyed 0.9.3 with additional Xcursor sizes and original SVGs\n'
                        'Example=default\n').encode()
            info.size = len(data)
            out.addfile(info, BytesIO(data))
        license_data = (ROOT/'Linux'/'LICENSE.txt').read_bytes()
        info = tarfile.TarInfo(theme+'/LICENSE.txt')
        info.size = len(license_data)
        out.addfile(info, BytesIO(license_data))
    return dest.name


if __name__ == '__main__':
    inputs = sorted((ROOT/'Linux').glob('*/Scalable/*.tar.bz2'))
    assert len(inputs) == 4
    with ProcessPoolExecutor(max_workers=4) as pool:
        for name in pool.map(build_theme, inputs):
            print(name, flush=True)

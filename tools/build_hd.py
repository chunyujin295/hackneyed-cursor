"""Build the Windows theme from Hackneyed 0.9.3 Xcursor frames and SVGs.

Python 3.10+ with resvg-py==0.5.0 and Pillow==13.0.0.
Builds only the Windows-HD-Default/ variant.
"""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
from struct import pack, unpack_from
import tarfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from PIL import Image
from resvg_py import svg_to_bytes

ROOT = Path(__file__).resolve().parents[1]
# Author-supplied Xcursor images at 24, 36, ..., 96 align with 32, 48, ..., 128.
ARROWS = ('default', 'help', 'progress')
# Approved file hashes from the previous HD Default build, keyed by relative path.
PREVIOUS = {
    'Dark/HD Default/default.cur': 'd6dbfa75badb180eec7cdfd2aa9685e585fc6a450a06b9fab21fe2100fe5b2e8',
    'Dark/HD Default/default_left.cur': 'd3dd8673fb3773dcae4b30afb7b3fc5d98e74f90502f13bc3d9da7c153809781',
    'Dark/HD Default/help.cur': '414f2ee22ff9d103e0f7597efe771d20625b5a7869fb200b8f1552be90ae23b4',
    'Dark/HD Default/help_left.cur': '333a94049d6cf063f50aec0e097bb2d034706b9912fc575566001099dacdc657',
    'Dark/HD Default/progress.ani': '8b11ad3176d95bc05f5a6925588293f84d32a1624444616a44bd204b33bdea6a',
    'Dark/HD Default/progress_left.ani': '3b934deafa6a84793e612c2111bb4a576ea772bb14612a849b0d2dd59d120d0d',
    'Light/HD Default/default.cur': '7f7031a77f193d10d96ca55df9f910d0ba241de6acbbf1a8b0140594746b6e64',
    'Light/HD Default/default_left.cur': 'd9c36ba78b9dae436ed33b352c09cb34c671e54ffef129904f96b2d909793c35',
    'Light/HD Default/help.cur': '6c677775b53284ae51c1b72110efa7b67578a5ad46384045d9f1c8aceabce8d3',
    'Light/HD Default/help_left.cur': '77a430376d4552f669be1d16d5a945f0907d76ed17781779206f075340c80ee0',
    'Light/HD Default/progress.ani': 'c1baaea40b676b30d12dee76dbde55b421e15f1650c2f71960a2201b154ce7de',
    'Light/HD Default/progress_left.ani': 'f0e0cd3ab2e68c7953699a4c28765f4b2fa5ae1992d87bff265a0bd9d711f64e',
}

UP_ARROW_SIDES = {
    32: 24, 40: 27, 48: 34, 56: 42, 64: 48, 72: 53, 80: 59,
    88: 64, 96: 70, 104: 76, 112: 82, 120: 87, 128: 92,
    144: 103, 160: 116, 176: 127, 192: 139, 208: 149,
    224: 162, 240: 173, 256: 185,
}


def artwork_size(n, role):
    if role in ARROWS:
        return n * 3 // 4
    if role == 'sb_up_arrow':
        return UP_ARROW_SIDES[n]
    # Preserve aspect ratios; use separate target lengths for non-arrow roles.
    base = {'pointer': 26, 'wait': 24, 'not-allowed': 20, 'pencil': 30,
            'move': 29, 'ns-resize': 27, 'ew-resize': 27,
            'nesw-resize': 26, 'nwse-resize': 26}.get(role, 24)
    return round(n * base / 32)


SIZES = (*range(32, 129, 8), *range(144, 257, 16))
# Larger frame directories failed LoadImageW in Windows testing.
ANI_SIZES = (32, 48, 64, 80, 96)
LEFT = ('default', 'help', 'progress', 'pointer', 'pencil')
RIGHT = LEFT + ('wait', 'text', 'crosshair', 'not-allowed', 'ns-resize',
                'ew-resize', 'nwse-resize', 'nesw-resize', 'move', 'sb_up_arrow')


def read_arrow_frames(tar, theme, role):
    """Decode the actual Linux artwork and tip, keeping frame order per size."""
    images = {}
    blob = tar.extractfile(f'{theme}/cursors/{role}').read()
    magic, header, version, count = unpack_from('<4s3I', blob)
    assert magic == b'Xcur' and version == 0x10000
    for i in range(count):
        kind, size, offset = unpack_from('<3I', blob, header + 12*i)
        if kind != 0xfffd0002:
            continue
        length, _, _, _, w, h, x, y, delay = unpack_from('<9I', blob, offset)
        assert w == h == size and x < w and y < h
        pos = offset + length
        raw = blob[pos:pos+4*w*h]
        # Xcursor has premultiplied colors. Invert with nearest-integer rounding
        # to preserve the source pixels across the Windows straight-alpha step.
        data = bytearray(raw)
        for j in range(3, len(data), 4):
            a = data[j]
            if 0 < a < 255:
                for k in range(j-3, j):
                    data[k] = min(255, (data[k]*255 + a//2)//a)
        image = Image.frombytes('RGBA', (w,h), bytes(data), 'raw', 'BGRA')
        images.setdefault(size, []).append((image, x, y, delay))
    return images


def make_cur(svg, meta, sizes, role, source, index):
    directory = bytearray(pack('<HHH', 0, 2, len(sizes)))
    data = bytearray()
    for n in sizes:
        side = artwork_size(n, role)
        if side in source:
            art, x, y, delay = source[side][index]
            assert meta.get('delay', delay) == delay
        else:
            png = svg_to_bytes(svg_string=svg, width=side, height=side, skip_system_fonts=True)
            art = Image.open(BytesIO(png)).convert('RGBA')
            x, y = (int(meta['hotspot_'+k]*side/meta['nominal_size']+.5) for k in 'xy')
        assert art.size == (side, side) and art.getbbox()
        # Integer translation only. Never stretch a raster or clip a shadow.
        pad = (n - side) // 2
        im = Image.new('RGBA', (n, n))
        im.paste(art, (pad, pad))
        # Straight-alpha 32-bit DIB, then the one-bit AND mask. Both bottom up.
        pixels = im.tobytes('raw', 'BGRA', 0, -1)
        mask = im.getchannel('A').point([255]+[0]*255, mode='1')
        bits = mask.tobytes('raw', '1', ((n+31)//32)*4, -1)
        header = pack('<IiiHH6I', 40, n, n*2, 1, 32, 0, len(pixels), 0, 0, 0, 0)
        entry = header + pixels + bits
        hotspot = (pad + x, pad + y)
        assert all(0 <= h < n for h in hotspot)
        directory += pack('<BBHHHII', n%256, n%256, 0, *hotspot,
                          len(entry), 6+16*len(sizes)+len(data))
        data += entry
    return bytes(directory + data)


def chunk(tag, data):
    return tag + pack('<I', len(data)) + data + bytes(len(data)%2)


def convert(tar, theme, role):
    path = f'{theme}/cursors_scalable/{role}/'
    frames = json.load(tar.extractfile(path+'metadata.json'))
    icons, rates = [], []
    source = read_arrow_frames(tar, theme, role) if role in ARROWS else {}
    for index, frame in enumerate(frames):
        svg = tar.extractfile(path+frame['filename']).read().decode('utf8')
        icons.append(make_cur(svg, frame, SIZES if len(frames)==1 else ANI_SIZES, role, source, index))
        if 'delay' in frame:
            rates.append(max(1, round(frame['delay'] * 60 / 1000)))
    if len(icons)==1:
        return '.cur', icons[0]
    count = len(icons)
    header = pack('<9I', 36, count, count, 0, 0, 0, 0, rates[0], 1)
    timeline = pack(f'<{count}I', *rates)
    animation = b'fram'+b''.join(chunk(b'icon', data) for data in icons)
    return '.ani', chunk(b'RIFF', b'ACON'+chunk(b'anih', header)
                         +chunk(b'rate', timeline)+chunk(b'LIST', animation))


def build_color(color, dest_dir, variant):
    theme = 'Hackneyed' + ('-Dark' if color=='Dark' else '')
    stem = theme+'-HD-0.9.3'
    dest = dest_dir/'Data'/(stem+'.zip')
    with ZipFile(dest, 'w') as z:
        for hand, roles in [('right', RIGHT), ('left', LEFT)]:
            src = ROOT/'Linux'/color/'Scalable'/f'{theme}-0.9.3-{hand}-handed.tar.bz2'
            with tarfile.open(src) as t:
                for role in roles:
                    ext, data = convert(t, ('L' if hand=='left' else '')+theme, role)
                    filename = role+('_left' if hand=='left' else '')+ext
                    z.writestr(ZipInfo(f'{stem}/{variant}/{filename}'), data, ZIP_DEFLATED, 9)
    return sha256(dest.read_bytes()).hexdigest()


def main():
    variant = 'HD Default'
    dest_dir = ROOT / 'Windows-HD-Default'
    (dest_dir/'Data').mkdir(parents=True, exist_ok=True)
    previous = ';'.join(f"'{path}'='{digest}'" for path, digest in PREVIOUS.items())
    replacements = {
        "$bytes=@{};": "$bytes=@{};$upgrade=@{};$prev=@{" + previous + "};",
        "throw ('目标文件已被修改，已停止安装 '+$path)": (
            "$hash=[Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($path));"
            "if ([BitConverter]::ToString($hash).Replace('-','') -ne $prev[$files[$path]])"
            "{throw ('目标文件已被修改，已停止安装 '+$path)};$upgrade[$path]=$true"
        ),
        "if (![IO.File]::Exists($path))": "if ($upgrade[$path] -or ![IO.File]::Exists($path))",
        r'Hackneyed\0.9.3': r'Hackneyed\HD-Default-0.9.3',
        "'Standard','King-size'": "'HD Default'",
        "if ($size -eq 'Standard'){''}else{'_large'}": "''",
        "'Original'": "'Data'",
        '-Windows-0.9.3': '-HD-0.9.3',
        '-ne 80': '-ne 40',
        '8 套 Hackneyed': '4 套 Hackneyed HD Default',
        '已移除 Hackneyed 0.9.3': '已移除 Hackneyed HD Default 0.9.3',
        '卸载当前用户的 Hackneyed 0.9.3': '卸载当前用户的 Hackneyed HD Default 0.9.3',
    }
    for color in ('Light', 'Dark'):
        prefix = 'Hackneyed-Dark' if color=='Dark' else 'Hackneyed'
        original = ROOT/'Windows'/'Original'/(prefix+'-Windows-0.9.3.zip')
        replacements[sha256(original.read_bytes()).hexdigest()] = build_color(color, dest_dir, variant)
    for name in ('一键安装.cmd', '卸载.cmd'):
        script = (ROOT/'Windows'/name).read_text('utf8')
        for old, new in replacements.items():
            script = script.replace(old, new)
        assert repr(variant) in script and replacements[r'Hackneyed\0.9.3'] in script
        (dest_dir/name).write_bytes(script.replace('\n','\r\n').encode('utf8'))
    shutil.copyfile(ROOT/'Windows'/'LICENSE.txt', dest_dir/'LICENSE.txt')


if __name__ == '__main__':
    main()

"""Build a separate Windows cursor theme from the bundled Hackneyed 0.9.3 SVGs.

Python 3.10+ with resvg-py==0.5.0 and Pillow==13.0.0.
Builds only the Windows-HD-Default/ variant.
"""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
from struct import pack
import tarfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from PIL import Image
from resvg_py import svg_to_bytes

ROOT = Path(__file__).resolve().parents[1]
# Windows' 32 px default arrow has a 12 x 19 px opaque body. The original
# SVG produces that body at 24 px. Keep the OS canvas and pad after rendering.
# Larger arrow bodies follow the measured Windows default height (~0.58*n).
ARROW_SIDES = {
    32: 24, 40: 27, 48: 34, 56: 42, 64: 48, 72: 53, 80: 59,
    88: 64, 96: 70, 104: 76, 112: 82, 120: 87, 128: 92,
    144: 103, 160: 116, 176: 127, 192: 139, 208: 149,
    224: 162, 240: 173, 256: 185,
}


def artwork_size(n, role):
    if role in ('default', 'help', 'progress', 'sb_up_arrow'):
        return ARROW_SIDES[n]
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


def make_cur(svg, meta, sizes, role):
    directory = bytearray(pack('<HHH', 0, 2, len(sizes)))
    data = bytearray()
    for n in sizes:
        side = artwork_size(n, role)
        png = svg_to_bytes(svg_string=svg, width=side, height=side, skip_system_fonts=True)
        art = Image.open(BytesIO(png)).convert('RGBA')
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
        hotspot = [pad + int(meta['hotspot_'+k]*side/meta['nominal_size']+.5) for k in 'xy']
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
    for frame in frames:
        svg = tar.extractfile(path+frame['filename']).read().decode('utf8')
        icons.append(make_cur(svg, frame, SIZES if len(frames)==1 else ANI_SIZES, role))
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
    replacements = {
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

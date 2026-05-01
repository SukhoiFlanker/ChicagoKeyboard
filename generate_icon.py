"""Generate a modern multi-resolution .ico file manually."""

import struct
import io
import os
from PIL import Image, ImageDraw


def create_icon(size):
    """Create a single icon image at the given size."""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    margin = size // 10
    r = size // 5

    bg_color = (102, 126, 234, 255)   # #667eea

    # Main rounded square
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=r,
        fill=bg_color
    )

    # Depth overlay
    draw.rounded_rectangle(
        [margin, size // 2, size - margin, size - margin],
        radius=r,
        fill=(80, 60, 180, 100)
    )

    # Key pattern
    key_color = (255, 255, 255, 230)
    shadow = (0, 0, 0, 50)

    cols = 3
    rows = 2
    key_w = int((size - 2 * margin) * 0.22)
    key_h = int(key_w * 0.85)
    gap = key_w // 4
    total_width = cols * key_w + (cols - 1) * gap
    total_height = rows * key_h + (rows - 1) * gap
    start_x = (size - total_width) // 2
    start_y = margin + (size // 2 - total_height) // 2 - margin // 4
    kr = max(1, size // 40)

    for row in range(rows):
        for col in range(cols):
            x = start_x + col * (key_w + gap)
            y = start_y + row * (key_h + gap)
            draw.rounded_rectangle(
                [x + 1, y + 2, x + key_w + 1, y + key_h + 2],
                radius=kr, fill=shadow
            )
            draw.rounded_rectangle(
                [x, y, x + key_w, y + key_h],
                radius=kr, fill=key_color
            )

    # Spacebar
    sb_w = key_w * 2 + gap
    sb_h = key_h
    sb_x = (size - sb_w) // 2
    sb_y = start_y + total_height + gap
    draw.rounded_rectangle(
        [sb_x + 1, sb_y + 2, sb_x + sb_w + 1, sb_y + sb_h + 2],
        radius=kr, fill=shadow
    )
    draw.rounded_rectangle(
        [sb_x, sb_y, sb_x + sb_w, sb_y + sb_h],
        radius=kr, fill=key_color
    )

    return img


def build_ico(images):
    """Build a multi-size ICO file from a list of PIL RGBA images."""
    out = io.BytesIO()

    count = len(images)
    # ICONDIR
    out.write(struct.pack('<HHH', 0, 1, count))

    # Calculate offsets
    header_size = 6 + count * 16
    entries = []
    data_blocks = []
    offset = header_size

    for img in images:
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        png_bytes = buf.getvalue()

        w, h = img.size
        bw = w if w < 256 else 0
        bh = h if h < 256 else 0

        entries.append((bw, bh, len(png_bytes), offset))
        data_blocks.append(png_bytes)
        offset += len(png_bytes)

    # Write ICONDIRENTRYs
    for bw, bh, size, offs in entries:
        out.write(struct.pack('<BBBBHHII', bw, bh, 0, 0, 1, 32, size, offs))

    # Write data
    for block in data_blocks:
        out.write(block)

    return out.getvalue()


def main():
    out_dir = os.path.join(os.path.dirname(__file__), 'resources')
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, 'app_icon.ico')

    sizes = [16, 24, 32, 48, 64, 128, 256]
    images = [create_icon(s) for s in sizes]

    ico_data = build_ico(images)
    with open(out_path, 'wb') as f:
        f.write(ico_data)

    # Also generate a BMP-format ICO for maximum Windows compatibility
    # (PyInstaller and Windows Explorer handle BMP ICO more reliably)
    bmp_ico_path = os.path.join(out_dir, 'app_icon_bmp.ico')
    try:
        from PIL import Image
        # Open the PNG-format ICO we just created and re-save as BMP
        ico_img = Image.open(out_path)
        ico_img.save(bmp_ico_path, format='ICO', bitmap_format='bmp')
        print(f"BMP ICO saved to: {bmp_ico_path}  ({os.path.getsize(bmp_ico_path)} bytes)")
        # Replace the main icon with the BMP version for PyInstaller
        import shutil
        shutil.copy2(bmp_ico_path, out_path)
        print(f"Copied BMP ICO to: {out_path}  ({os.path.getsize(out_path)} bytes)")
    except Exception as e:
        print(f"Warning: could not generate BMP ICO: {e}")

    print(f"Icon saved to: {out_path}  ({os.path.getsize(out_path)} bytes)")


if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
"""Tests for GIF re-encoding in send_image."""

import random
from io import BytesIO

from PIL import Image

from pypixelcolor.commands.send_image import ResizeMethod, _resize_image


def _make_gif(width, height, count):
    rng = random.Random(0)
    frames = []
    for i in range(count):
        color = (255, 128, 128) if i == 0 else tuple(rng.randint(0, 255) for _ in range(3))
        frames.append(Image.new("RGB", (width, height), color).convert("P", palette=Image.Palette.ADAPTIVE))
    out = BytesIO()
    frames[0].save(out, format="GIF", save_all=True, append_images=frames[1:], duration=100, loop=0)
    return out.getvalue()


def _count_local_color_tables(data):
    """Count image descriptors flagged with a local colour table."""
    pos = 13
    flags = data[10]
    if flags & 0x80:
        pos += 3 * (2 << (flags & 7))
    count = 0
    while pos < len(data):
        block = data[pos]
        if block == 0x21:  # extension
            pos += 2
            while data[pos]:
                pos += data[pos] + 1
            pos += 1
        elif block == 0x2C:  # image descriptor
            local_flags = data[pos + 9]
            pos += 10
            if local_flags & 0x80:
                count += 1
                pos += 3 * (2 << (local_flags & 7))
            pos += 1  # LZW min code size
            while data[pos]:
                pos += data[pos] + 1
            pos += 1
        else:
            break
    return count


def test_resized_gif_has_no_local_color_tables():
    result = _resize_image(_make_gif(32, 16, 3), True, 32, 16, ResizeMethod.CROP)
    assert _count_local_color_tables(result) == 0
    with Image.open(BytesIO(result)) as img:
        assert img.n_frames == 3
        assert img.size == (32, 16)

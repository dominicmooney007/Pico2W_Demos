"""
Bold colorful text demo for KAC-2.79" NV3007 display on Raspberry Pi Pico 2W.
Wiring is the same as the colors demo — see nv3007.py / earlier hello-world.

How it works:
  - MicroPython's framebuf has a built-in 8x8 monospace font but only one size.
  - We render each character into a tiny 1-bit framebuf, then "scale up" by
    drawing every set pixel as a SCALE x SCALE colored rectangle on the display.
  - Bold = drawing each scaled pixel one display-pixel larger so strokes thicken
    and blend with their neighbours.
"""

import framebuf
from machine import Pin, SPI
from nv3007 import NV3007, color565

spi = SPI(1, baudrate=20_000_000, polarity=0, phase=0,
          sck=Pin(10), mosi=Pin(11))

display = NV3007(
    spi=spi,
    cs=Pin(9, Pin.OUT, value=1),
    dc=Pin(13, Pin.OUT),
    rst=Pin(12, Pin.OUT, value=1),
)

# Display is 142 wide x 428 tall. At SCALE=4 each char is 32x32 -> ~4 chars fit
# across the width, so the message is broken into short lines.
LINES = ("Lele", "is a", "pain", "in", "the", "butt")

SCALE     = 4              # pixel multiplier
BOLD      = 1              # extra display-pixels added to each scaled pixel
LINE_GAP  = 6              # vertical gap between lines, in display pixels
CHAR_W    = 8 * SCALE
CHAR_H    = 8 * SCALE
BG        = color565(0, 0, 0)

# Cycled per character (spaces also advance the index, so colors keep marching)
PALETTE = (
    color565(255,  40,  40),   # red
    color565(255, 150,   0),   # orange
    color565(255, 255,   0),   # yellow
    color565( 40, 255,  80),   # green
    color565(  0, 200, 255),   # cyan
    color565(140, 100, 255),   # purple
    color565(255, 100, 200),   # pink
)

# Tiny scratch framebuffer reused for every character render.
_charbuf = bytearray(8)
_fb = framebuf.FrameBuffer(_charbuf, 8, 8, framebuf.MONO_HLSB)


def draw_char(ch, x, y, color):
    """Render one ASCII char at (x, y) using the built-in 8x8 font, scaled & bolded."""
    _fb.fill(0)
    _fb.text(ch, 0, 0, 1)
    sz = SCALE + BOLD
    for cy in range(8):
        row = _charbuf[cy]
        if not row:
            continue
        py = y + cy * SCALE
        for cx in range(8):
            if row & (0x80 >> cx):
                display.fill_rect(x + cx * SCALE, py, sz, sz, color)


display.fill(BG)

total_h = len(LINES) * CHAR_H + (len(LINES) - 1) * LINE_GAP
y0 = (display.HEIGHT - total_h) // 2

color_idx = 0
for line_no, line in enumerate(LINES):
    line_w = len(line) * CHAR_W
    x0 = (display.WIDTH - line_w) // 2
    y = y0 + line_no * (CHAR_H + LINE_GAP)
    for col, ch in enumerate(line):
        if ch != " ":
            draw_char(ch, x0 + col * CHAR_W, y, PALETTE[color_idx % len(PALETTE)])
        color_idx += 1

print("Lele has been informed.")

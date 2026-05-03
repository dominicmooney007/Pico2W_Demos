"""
MicroPython driver for KAC-2.79" 142x428 IPS display, NV3007 controller, 4-wire SPI.
Init sequence ported from LVGL src/drivers/display/nv3007/lv_nv3007.c
Panel offset (X=12) verified from ESPHome community thread.
"""

import time

# (command, data) pairs. Empty data means command-only.
_INIT = (
    (0xFF, b"\xA5"),          # enter vendor mode
    (0x9A, b"\x08"), (0x9B, b"\x08"), (0x9C, b"\xB0"),
    (0x9D, b"\x16"), (0x9E, b"\xC4"),
    (0x8F, b"\x55\x04"),
    (0x84, b"\x90"), (0x83, b"\x7B"), (0x85, b"\x33"),
    (0x60, b"\x00"), (0x70, b"\x00"),
    (0x61, b"\x02"), (0x71, b"\x02"),
    (0x62, b"\x04"), (0x72, b"\x04"),
    (0x6C, b"\x29"), (0x7C, b"\x29"),
    (0x6D, b"\x31"), (0x7D, b"\x31"),
    (0x6E, b"\x0F"), (0x7E, b"\x0F"),
    (0x66, b"\x21"), (0x76, b"\x21"),
    (0x68, b"\x3A"), (0x78, b"\x3A"),
    (0x63, b"\x07"), (0x73, b"\x07"),
    (0x64, b"\x05"), (0x74, b"\x05"),
    (0x65, b"\x02"), (0x75, b"\x02"),
    (0x67, b"\x23"), (0x77, b"\x23"),
    (0x69, b"\x08"), (0x79, b"\x08"),
    (0x6A, b"\x13"), (0x7A, b"\x13"),
    (0x6B, b"\x13"), (0x7B, b"\x13"),
    (0x6F, b"\x00"), (0x7F, b"\x00"),
    (0x50, b"\x00"), (0x52, b"\xD6"),
    (0x53, b"\x08"), (0x54, b"\x08"),
    (0x55, b"\x1E"), (0x56, b"\x1C"),
    (0xA0, b"\x2B\x24\x00"),
    (0xA1, b"\x87"), (0xA2, b"\x86"),
    (0xA5, b"\x00"), (0xA6, b"\x00"), (0xA7, b"\x00"),
    (0xA8, b"\x36"), (0xA9, b"\x7E"), (0xAA, b"\x7E"),
    (0xB9, b"\x85"), (0xBA, b"\x84"), (0xBB, b"\x83"),
    (0xBC, b"\x82"), (0xBD, b"\x81"), (0xBE, b"\x80"),
    (0xBF, b"\x01"), (0xC0, b"\x02"),
    (0xC1, b"\x00"), (0xC2, b"\x00"), (0xC3, b"\x00"),
    (0xC4, b"\x33"), (0xC5, b"\x7E"), (0xC6, b"\x7E"),
    (0xC8, b"\x33\x33"),
    (0xC9, b"\x68"), (0xCA, b"\x69"),
    (0xCB, b"\x6A"), (0xCC, b"\x6B"),
    (0xCD, b"\x33\x33"),
    (0xCE, b"\x6C"), (0xCF, b"\x6D"),
    (0xD0, b"\x6E"), (0xD1, b"\x6F"),
    (0xAB, b"\x03\x67"), (0xAC, b"\x03\x6B"),
    (0xAD, b"\x03\x68"), (0xAE, b"\x03\x6C"),
    (0xB3, b"\x00"), (0xB4, b"\x00"), (0xB5, b"\x00"),
    (0xB6, b"\x32"), (0xB7, b"\x7E"), (0xB8, b"\x7E"),
    (0xE0, b"\x00"), (0xE1, b"\x03\x0F"),
    (0xE2, b"\x04"), (0xE3, b"\x01"),
    (0xE4, b"\x0E"), (0xE5, b"\x01"),
    (0xE6, b"\x19"), (0xE7, b"\x10"), (0xE8, b"\x10"),
    (0xEA, b"\x12"), (0xEB, b"\xD0"),
    (0xEC, b"\x04"), (0xED, b"\x07"), (0xEE, b"\x07"),
    (0xEF, b"\x09"), (0xF0, b"\xD0"), (0xF1, b"\x0E"),
    (0xF9, b"\x17"),
    (0xF2, b"\x2C\x1B\x0B\x20"),
    (0xE9, b"\x29"),
    (0xEC, b"\x04"),          # second EC write (kept verbatim from vendor sequence)
    (0x35, b"\x00"),
    (0x44, b"\x00\x10"),
    (0x46, b"\x10"),
    (0xFF, b"\x00"),          # exit vendor mode
)


def color565(r, g, b):
    """Pack 8-bit R, G, B into RGB565 (MSB first)."""
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


class NV3007:
    # Each entry: (MADCTL, width, height, x_offset, y_offset).
    # Frame memory is 168 wide; visible 142 starts at col 12, hence the offset.
    # If colors come out swapped (red<->blue) OR each MADCTL value with 0x08 (BGR bit).
    # Rotations 0 and 1 are the well-tested combos; 2 and 3 may need offset tuning.
    _ROTATIONS = (
        (0x00, 142, 428, 12, 0),    # 0 = portrait, native
        (0x60, 428, 142,  0, 12),   # 1 = landscape, 90 deg CW (MV + MX)
        (0xC0, 142, 428, 14, 0),    # 2 = portrait, 180 deg (MX + MY)
        (0xA0, 428, 142,  0, 14),   # 3 = landscape, 90 deg CCW (MV + MY)
    )

    def __init__(self, spi, cs, dc, rst, bl=None, rotation=0):
        self.spi = spi
        self.cs = cs
        self.dc = dc
        self.rst = rst
        self.bl = bl
        self._reset()
        self._init_panel()
        self.set_rotation(rotation)
        if bl is not None:
            bl.value(1)

    def set_rotation(self, r):
        madctl, w, h, xo, yo = self._ROTATIONS[r & 3]
        self.rotation = r & 3
        self.WIDTH, self.HEIGHT = w, h
        self.X_OFFSET, self.Y_OFFSET = xo, yo
        self._write(0x36, bytes((madctl,)))

    def _reset(self):
        self.rst.value(1); time.sleep_ms(10)
        self.rst.value(0); time.sleep_ms(10)
        self.rst.value(1); time.sleep_ms(120)

    def _write(self, cmd, data=b""):
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(bytes((cmd,)))
        if data:
            self.dc.value(1)
            self.spi.write(data)
        self.cs.value(1)

    def _init_panel(self):
        for cmd, data in _INIT:
            self._write(cmd, data)
        time.sleep_ms(120)
        self._write(0x3A, b"\x05")     # pixel format: 16-bit / RGB565
        self._write(0x11)              # sleep out
        time.sleep_ms(120)
        self._write(0x29)              # display on
        time.sleep_ms(20)

    def set_window(self, x0, y0, x1, y1):
        x0 += self.X_OFFSET; x1 += self.X_OFFSET
        y0 += self.Y_OFFSET; y1 += self.Y_OFFSET
        self._write(0x2A, bytes((x0 >> 8, x0 & 0xFF, x1 >> 8, x1 & 0xFF)))
        self._write(0x2B, bytes((y0 >> 8, y0 & 0xFF, y1 >> 8, y1 & 0xFF)))
        self._write(0x2C)              # memory write — pixel data follows

    def _stream(self, line, rows):
        self.cs.value(0)
        self.dc.value(1)
        for _ in range(rows):
            self.spi.write(line)
        self.cs.value(1)

    def fill(self, color):
        self.set_window(0, 0, self.WIDTH - 1, self.HEIGHT - 1)
        line = bytes((color >> 8, color & 0xFF)) * self.WIDTH
        self._stream(line, self.HEIGHT)

    def fill_rect(self, x, y, w, h, color):
        if w <= 0 or h <= 0:
            return
        self.set_window(x, y, x + w - 1, y + h - 1)
        line = bytes((color >> 8, color & 0xFF)) * w
        self._stream(line, h)

    def blit(self, x, y, w, h, buf):
        """Push a raw RGB565 buffer (big-endian, w*h*2 bytes) to the display."""
        self.set_window(x, y, x + w - 1, y + h - 1)
        self.cs.value(0)
        self.dc.value(1)
        self.spi.write(buf)
        self.cs.value(1)

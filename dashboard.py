"""
Live system-stats dashboard for the Pico 2W on the KAC-2.79" NV3007 display.
Landscape layout (428 x 142).

Shows, refreshed every second:
  - CPU clock + die temperature
  - RAM (free / allocated, kB)
  - Filesystem (free / used, kB)
  - Uptime + WiFi RSSI
  - IP address + board unique ID

Wiring is the same as the other demos. To make this run automatically on boot,
rename this file to main.py on the Pico (or have main.py do `import dashboard`).
"""

import time
import gc
import os
import machine
import binascii
import framebuf
from machine import Pin, SPI, ADC

from nv3007 import NV3007, color565


# ---------- Display (rotation=1 -> landscape) ----------
spi = SPI(1, baudrate=20_000_000, polarity=0, phase=0,
          sck=Pin(10), mosi=Pin(11))
display = NV3007(
    spi=spi,
    cs=Pin(9, Pin.OUT, value=1),
    dc=Pin(13, Pin.OUT),
    rst=Pin(12, Pin.OUT, value=1),
    rotation=1,    # 0 portrait | 1 landscape CW | 2 portrait flip | 3 landscape CCW
)
W, H = display.WIDTH, display.HEIGHT   # 428, 142


# ---------- Colors ----------
BG     = color565(  0,   0,   0)
TITLE  = color565(255, 200,   0)
LABEL  = color565(  0, 220, 255)
VALUE  = color565(255, 255, 255)
DIM    = color565(140, 140, 140)
GOOD   = color565( 60, 255, 100)
WARN   = color565(255, 120,   0)


# ---------- Font helpers ----------
_charbuf = bytearray(8)
_fb = framebuf.FrameBuffer(_charbuf, 8, 8, framebuf.MONO_HLSB)


def draw_char(ch, x, y, color, scale=1, bold=0):
    _fb.fill(0)
    _fb.text(ch, 0, 0, 1)
    sz = scale + bold
    for cy in range(8):
        row = _charbuf[cy]
        if not row:
            continue
        py = y + cy * scale
        for cx in range(8):
            if row & (0x80 >> cx):
                display.fill_rect(x + cx * scale, py, sz, sz, color)


def draw_text(s, x, y, color, scale=1, bold=0):
    cw = 8 * scale
    for i, ch in enumerate(s):
        if ch != " ":
            draw_char(ch, x + i * cw, y, color, scale, bold)


def text_w(s, scale=1):
    return len(s) * 8 * scale


# ---------- Stat readers ----------
_temp_adc = ADC(4)

def cpu_freq_mhz():
    return machine.freq() // 1_000_000

def cpu_temp_c():
    v = _temp_adc.read_u16() * 3.3 / 65535
    return 27 - (v - 0.706) / 0.001721

def mem_stats():
    return gc.mem_free(), gc.mem_alloc()

def fs_stats():
    s = os.statvfs("/")
    total = s[0] * s[2]
    free = s[0] * s[3]
    return free, total - free

def uptime_str():
    s = time.ticks_ms() // 1000
    return "{}:{:02d}:{:02d}".format(s // 3600, (s // 60) % 60, s % 60)

def wifi_stats():
    try:
        import network
        wlan = network.WLAN(network.STA_IF)
        if wlan.active() and wlan.isconnected():
            return wlan.status("rssi"), wlan.ifconfig()[0]
    except Exception:
        pass
    return None, None


UID = binascii.hexlify(machine.unique_id()).decode()


def kb(b):
    return "{:>4} KB".format(b // 1024)


# ---------- Layout (landscape: 428 x 142) ----------
#
# y=  4: title "PICO 2W" (scale=3, centered)
# y= 32: divider
# y= 44: row 1   CPU [freq]            TEMP [temp]      (scale=2)
# y= 70: row 2   RAM [free/alloc]      FS  [free/used]  (scale=2)
# y= 96: row 3   UP  [uptime]          NET [rssi]       (scale=2)
# y=124: row 4   IP  [ip]              ID  [uid]        (scale=1)
#
# Two columns: A starts at x=4, B labels start at x=212.

class Slot:
    """A redraw region: clear-fill then re-draw text in place."""
    def __init__(self, x, y, w, h, scale=2):
        self.x = x; self.y = y; self.w = w; self.h = h; self.scale = scale
    def draw(self, text, color):
        display.fill_rect(self.x, self.y, self.w, self.h, BG)
        draw_text(text, self.x, self.y, color, scale=self.scale)


# Column A label at x=4, value at x=68. Column B label at x=212, value at x=280.
slots = {
    "cpu_freq": Slot( 68,  44, 140, 16),
    "cpu_temp": Slot(280,  44, 144, 16),
    "ram":      Slot( 68,  70, 140, 16),
    "fs":       Slot(280,  70, 144, 16),
    "uptime":   Slot( 68,  96, 140, 16),
    "rssi":     Slot(280,  96, 144, 16),
    "ip":       Slot( 28, 124, 180,  8, scale=1),
    "uid":      Slot(236, 124, 188,  8, scale=1),
}


def draw_static():
    display.fill(BG)
    title = "PICO 2W"
    draw_text(title, (W - text_w(title, 3)) // 2, 4, TITLE, scale=3, bold=1)
    display.fill_rect(8, 32, W - 16, 2, TITLE)
    # Column A labels
    draw_text("CPU", 4,  44, LABEL, scale=2)
    draw_text("RAM", 4,  70, LABEL, scale=2)
    draw_text("UP",  4,  96, LABEL, scale=2)
    draw_text("IP",  4, 124, LABEL, scale=1)
    # Column B labels
    draw_text("TEMP", 212,  44, LABEL, scale=2)
    draw_text("FS",   212,  70, LABEL, scale=2)
    draw_text("NET",  212,  96, LABEL, scale=2)
    draw_text("ID",   212, 124, LABEL, scale=1)


draw_static()
slots["uid"].draw(UID, DIM)


# ---------- Refresh loop ----------
prev = {}
while True:
    freq = cpu_freq_mhz()
    temp = cpu_temp_c()
    rf, ra = mem_stats()
    ff, fu = fs_stats()
    up = uptime_str()
    rssi, ip = wifi_stats()

    cur = {
        "cpu_freq": "{} MHz".format(freq),
        "cpu_temp": "{:.1f} C".format(temp),
        "ram":      "{}/{}KB".format(rf // 1024, ra // 1024),
        "fs":       "{}/{}KB".format(ff // 1024, fu // 1024),
        "uptime":   up,
        "rssi":     "{} dBm".format(rssi) if rssi is not None else "off",
        "ip":       ip if ip else "-",
    }
    colors = {
        "cpu_freq": VALUE,
        "cpu_temp": WARN if temp > 50 else VALUE,
        "ram":      GOOD if rf > 50_000 else WARN,
        "fs":       VALUE,
        "uptime":   VALUE,
        "rssi":     GOOD if (rssi is not None and rssi > -65)
                    else (WARN if rssi is not None else DIM),
        "ip":       VALUE if ip else DIM,
    }

    for key, txt in cur.items():
        if prev.get(key) != txt:
            slots[key].draw(txt, colors[key])
            prev[key] = txt

    time.sleep(1)

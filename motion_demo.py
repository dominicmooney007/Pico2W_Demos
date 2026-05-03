"""
Motion-sensor demo for the Pico 2W on the KAC-2.79" NV3007 display.
Landscape layout (428 x 142).

Hardware:
  - MH-SR505 PIR sensor   -> VCC=3V3, GND=GND, OUT=GP14
  - Red LED   (+ resistor) -> GP15
  - Yellow LED(+ resistor) -> GP16
  - Green LED (+ resistor) -> GP17
  - NV3007 SPI display     -> same wiring as dashboard.py

Behaviour (traffic-light state machine):
  GREEN  CLEAR  : PIR low, no recent motion. Green LED solid.
  YELLOW DETECT : PIR just fired. Yellow LED on for HOLD_S seconds.
  RED    ALERT  : Motion seen again while still in DETECT, or PIR stuck high.
                  Red LED solid until the line is quiet for COOLDOWN_S.

Screen shows current state, motion count, time since last trigger, PIR raw
level, LED indicators and uptime. Rename to main.py to autorun on boot.
"""

import time
import framebuf
from machine import Pin, SPI

from nv3007 import NV3007, color565


# ---------- Display ----------
spi = SPI(1, baudrate=20_000_000, polarity=0, phase=0,
          sck=Pin(10), mosi=Pin(11))
display = NV3007(
    spi=spi,
    cs=Pin(9, Pin.OUT, value=1),
    dc=Pin(13, Pin.OUT),
    rst=Pin(12, Pin.OUT, value=1),
    rotation=1,
)
W, H = display.WIDTH, display.HEIGHT   # 428, 142


# ---------- IO ----------
pir   = Pin(14, Pin.IN, Pin.PULL_DOWN)
led_r = Pin(15, Pin.OUT, value=0)
led_y = Pin(16, Pin.OUT, value=0)
led_g = Pin(17, Pin.OUT, value=0)


# ---------- Tunables ----------
HOLD_S     = 3      # how long YELLOW (DETECT) stays after a trigger
COOLDOWN_S = 5      # how long RED (ALERT) stays after motion stops
TICK_MS    = 100    # main loop period


# ---------- Colors ----------
BG     = color565(  0,   0,   0)
TITLE  = color565(255, 200,   0)
LABEL  = color565(  0, 220, 255)
VALUE  = color565(255, 255, 255)
DIM    = color565(140, 140, 140)
RED    = color565(255,  40,  40)
YELLOW = color565(255, 220,   0)
GREEN  = color565( 40, 230,  80)


# ---------- Font helpers (same approach as dashboard.py) ----------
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


# ---------- Slot (clear-then-redraw region) ----------
class Slot:
    def __init__(self, x, y, w, h, scale=2):
        self.x = x; self.y = y; self.w = w; self.h = h; self.scale = scale
    def draw(self, text, color):
        display.fill_rect(self.x, self.y, self.w, self.h, BG)
        draw_text(text, self.x, self.y, color, scale=self.scale)


# ---------- Layout ----------
#
# y=  4: title "MOTION WATCH" (scale=3, centered)
# y= 32: divider
# y= 40: STATE banner (scale=3, big, color = state color)
# y= 76: MOTION [count]        UPTIME [hh:mm:ss]    (scale=2)
# y=100: LAST   [secs ago]     PIR    [HIGH/LOW]    (scale=2)
# y=124: LEDS   [R][Y][G]      MODE   [traffic]     (scale=1)

slots = {
    "state":  Slot(  4,  40, W - 8, 24, scale=3),
    "count":  Slot( 96,  76, 116, 16),
    "uptime": Slot(296,  76, 128, 16),
    "last":   Slot( 96, 100, 116, 16),
    "pir":    Slot(296, 100, 128, 16),
    "leds":   Slot( 56, 124, 156,  8, scale=1),
    "mode":   Slot(296, 124, 128,  8, scale=1),
}


def draw_static():
    display.fill(BG)
    title = "MOTION WATCH"
    draw_text(title, (W - text_w(title, 3)) // 2, 4, TITLE, scale=3, bold=1)
    display.fill_rect(8, 32, W - 16, 2, TITLE)
    # column A labels
    draw_text("MOTION", 4,  76, LABEL, scale=2)
    draw_text("LAST",   4, 100, LABEL, scale=2)
    draw_text("LEDS",   4, 124, LABEL, scale=1)
    # column B labels
    draw_text("UPTIME", 212,  76, LABEL, scale=2)
    draw_text("PIR",    212, 100, LABEL, scale=2)
    draw_text("MODE",   212, 124, LABEL, scale=1)


def fmt_uptime():
    s = time.ticks_ms() // 1000
    return "{}:{:02d}:{:02d}".format(s // 3600, (s // 60) % 60, s % 60)


def fmt_last(ms_since):
    if ms_since is None:
        return "-"
    s = ms_since // 1000
    if s < 60:
        return "{}s".format(s)
    if s < 3600:
        return "{}m{:02d}s".format(s // 60, s % 60)
    return "{}h{:02d}m".format(s // 3600, (s // 60) % 60)


# ---------- State machine ----------
CLEAR, DETECT, ALERT = 0, 1, 2
STATE_NAME  = {CLEAR: "  CLEAR  ", DETECT: " DETECT  ", ALERT: "  ALERT  "}
STATE_COLOR = {CLEAR: GREEN,       DETECT: YELLOW,      ALERT: RED}


def set_leds(state):
    led_g.value(1 if state == CLEAR  else 0)
    led_y.value(1 if state == DETECT else 0)
    led_r.value(1 if state == ALERT  else 0)


def led_str(state):
    return "[{}] [{}] [{}]".format(
        "R" if state == ALERT  else "-",
        "Y" if state == DETECT else "-",
        "G" if state == CLEAR  else "-",
    )


# ---------- Boot ----------
draw_static()
slots["mode"].draw("traffic", DIM)

state          = CLEAR
state_since_ms = time.ticks_ms()
last_trigger   = None        # ticks_ms of last rising edge (None until first hit)
motion_count   = 0
prev_pir       = 0
prev_disp      = {}          # debounce screen redraws


# ---------- Main loop ----------
while True:
    now = time.ticks_ms()
    raw = pir.value()

    # Rising edge = a new motion event
    if raw and not prev_pir:
        motion_count += 1
        last_trigger = now
        if state == CLEAR:
            state = DETECT
            state_since_ms = now
        elif state == DETECT:
            # Re-trigger while still in DETECT escalates to ALERT
            state = ALERT
            state_since_ms = now
        else:  # ALERT, refresh the timer
            state_since_ms = now
    prev_pir = raw

    # Auto-decay back toward CLEAR when the line is quiet
    if state == DETECT and not raw:
        if time.ticks_diff(now, state_since_ms) >= HOLD_S * 1000:
            state = CLEAR
            state_since_ms = now
    elif state == ALERT and not raw:
        if time.ticks_diff(now, state_since_ms) >= COOLDOWN_S * 1000:
            state = CLEAR
            state_since_ms = now
    elif state == CLEAR:
        state_since_ms = now  # idle clock

    set_leds(state)

    # ---- screen ----
    cur = {
        "state":  STATE_NAME[state],
        "count":  "{}".format(motion_count),
        "uptime": fmt_uptime(),
        "last":   fmt_last(time.ticks_diff(now, last_trigger) if last_trigger is not None else None),
        "pir":    "HIGH" if raw else "LOW",
        "leds":   led_str(state),
    }
    colors = {
        "state":  STATE_COLOR[state],
        "count":  VALUE,
        "uptime": VALUE,
        "last":   VALUE if last_trigger is not None else DIM,
        "pir":    GREEN if raw else DIM,
        "leds":   STATE_COLOR[state],
    }

    for key, txt in cur.items():
        if prev_disp.get(key) != txt:
            slots[key].draw(txt, colors[key])
            prev_disp[key] = txt

    time.sleep_ms(TICK_MS)

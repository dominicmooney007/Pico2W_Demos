"""
MH-SR505 PIR sensor + flashing traffic-light LEDs (Pico 2W).

Wiring
------
  MH-SR505 VCC -> Pico 3V3 (pin 36)
  MH-SR505 GND -> Pico GND
  MH-SR505 OUT -> Pico GP14

  Red LED    (+ ~330 ohm resistor) -> GP15
  Yellow LED (+ ~330 ohm resistor) -> GP16
  Green LED  (+ ~330 ohm resistor) -> GP17

How it works
------------
The PIR output goes HIGH for ~2-3 s when it sees motion (see pir_test.py
for the basics).  Every time we see a rising edge on GP14 we kick off a
short LED "alarm" pattern:

    1) Three quick all-on / all-off flashes
    2) A sweep R -> Y -> G -> Y -> R

The pattern runs *non-blocking* using a frame index and a timer, so the
PIR keeps being polled even while the lights are dancing.  If motion
fires again mid-pattern, the pattern just restarts from the top.

Terminal output is the same edge / heartbeat style as pir_test.py so you
can see exactly what the sensor is picking up.
"""

import time
from machine import Pin


# ---------- Pins ----------
PIR_PIN   = 14
RED_PIN   = 15
YELLOW_PIN = 16
GREEN_PIN  = 17

pir   = Pin(PIR_PIN, Pin.IN, Pin.PULL_DOWN)
led_r = Pin(RED_PIN,    Pin.OUT, value=0)
led_y = Pin(YELLOW_PIN, Pin.OUT, value=0)
led_g = Pin(GREEN_PIN,  Pin.OUT, value=0)


# ---------- Tunables ----------
SAMPLE_MS    = 50      # how often we read the PIR pin
FRAME_MS     = 90      # how long each LED pattern frame stays on
HEARTBEAT_MS = 2000    # idle status print interval
WARMUP_S     = 30      # PIR settle time after power-on


# ---------- LED pattern ----------
# Each frame is (red, yellow, green).  1 = on, 0 = off.
PATTERN = [
    (1, 1, 1), (0, 0, 0),   # flash 1
    (1, 1, 1), (0, 0, 0),   # flash 2
    (1, 1, 1), (0, 0, 0),   # flash 3
    (1, 0, 0),              # sweep start: red
    (0, 1, 0),              # yellow
    (0, 0, 1),              # green
    (0, 1, 0),              # yellow
    (1, 0, 0),              # red
    (0, 0, 0),              # off
]


def set_leds(r, y, g):
    led_r.value(r)
    led_y.value(y)
    led_g.value(g)


def fmt_uptime(ms):
    s = ms // 1000
    return "{:02d}:{:02d}:{:02d}".format(s // 3600, (s // 60) % 60, s % 60)


# ---------- Boot ----------
print("MH-SR505 PIR + traffic-light flasher")
print("PIR=GP{}  R=GP{}  Y=GP{}  G=GP{}".format(
    PIR_PIN, RED_PIN, YELLOW_PIN, GREEN_PIN))
print("Warming up for {} seconds - keep still...".format(WARMUP_S))
print("time      level  count  event")
print("-" * 52)

boot_ms         = time.ticks_ms()
prev_level      = pir.value()
motion_count    = 0
last_trigger_ms = None
last_print_ms   = 0
warmed_up       = False

# Pattern playback state.
pattern_idx     = None     # None when idle, else 0..len(PATTERN)-1
next_frame_ms   = 0


def start_pattern(now):
    """Reset to frame 0 and apply it immediately."""
    global pattern_idx, next_frame_ms
    pattern_idx   = 0
    next_frame_ms = time.ticks_add(now, FRAME_MS)
    set_leds(*PATTERN[0])


def advance_pattern(now):
    """Move to the next frame, or stop when the pattern ends."""
    global pattern_idx, next_frame_ms
    pattern_idx += 1
    if pattern_idx >= len(PATTERN):
        pattern_idx = None
        set_leds(0, 0, 0)
        return
    next_frame_ms = time.ticks_add(now, FRAME_MS)
    set_leds(*PATTERN[pattern_idx])


# ---------- Main loop ----------
while True:
    now   = time.ticks_ms()
    level = pir.value()

    # End-of-warmup notice.
    if not warmed_up and time.ticks_diff(now, boot_ms) >= WARMUP_S * 1000:
        warmed_up = True
        print("{}  ----   ----   warm-up complete, sensor live"
              .format(fmt_uptime(time.ticks_diff(now, boot_ms))))

    # PIR rising edge -> count it, log it, kick off the LED pattern.
    if level and not prev_level:
        motion_count   += 1
        last_trigger_ms = now
        print("{}  HIGH   {:>4}   MOTION!  (rising edge)  pattern->".format(
            fmt_uptime(time.ticks_diff(now, boot_ms)),
            motion_count,
        ))
        last_print_ms = now
        start_pattern(now)

    # Falling edge -> just log it; let the pattern finish naturally.
    elif not level and prev_level:
        print("{}   LOW   {:>4}   clear    (falling edge)".format(
            fmt_uptime(time.ticks_diff(now, boot_ms)),
            motion_count,
        ))
        last_print_ms = now

    # Drive the running pattern forward when its frame timer expires.
    if pattern_idx is not None and time.ticks_diff(now, next_frame_ms) >= 0:
        advance_pattern(now)

    # Idle heartbeat so you can see the script is alive.
    if time.ticks_diff(now, last_print_ms) >= HEARTBEAT_MS:
        if last_trigger_ms is None:
            ago = "never"
        else:
            ago = "{}s ago".format(time.ticks_diff(now, last_trigger_ms) // 1000)
        leds_state = "on" if pattern_idx is not None else "off"
        print("{}  {:>4}   {:>4}   idle (last: {}, leds: {})".format(
            fmt_uptime(time.ticks_diff(now, boot_ms)),
            "HIGH" if level else "LOW",
            motion_count,
            ago,
            leds_state,
        ))
        last_print_ms = now

    prev_level = level
    time.sleep_ms(SAMPLE_MS)

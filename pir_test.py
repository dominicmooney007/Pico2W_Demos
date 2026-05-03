"""
MH-SR505 PIR sensor test for the Pico 2W (terminal output only).

Wiring
------
  MH-SR505 VCC -> Pico 3V3 (pin 36)
  MH-SR505 GND -> Pico GND (any GND pin)
  MH-SR505 OUT -> Pico GP14 (pin 19)

How the sensor works
--------------------
The MH-SR505 is a digital PIR ("passive infra-red") motion detector.
It watches for changes in the heat pattern in front of its lens.
  - No motion         -> OUT pin reads LOW  (0)
  - Motion detected   -> OUT pin pulses HIGH (1) for ~2-3 seconds
  - The on-board chip handles all the analog work for you, so the
    Pico just needs to read a single digital input pin.

Important: the sensor needs ~30-60 seconds after power-on to settle.
During this warm-up it can fire randomly. Stay still and wait.

What this script prints
-----------------------
Every 100 ms it samples the OUT pin and prints:
  - a "MOTION!" line on the rising edge (LOW -> HIGH)
  - a "  clear" line on the falling edge (HIGH -> LOW)
  - a periodic heartbeat showing the current level, total motion
    count, and how long ago the last trigger fired.

Press Ctrl-C in Thonny / your REPL to stop.
"""

import time
from machine import Pin


PIR_PIN      = 14         # GP14
SAMPLE_MS    = 100        # how often we read the pin
HEARTBEAT_MS = 2000       # how often we print a status line when nothing changes
WARMUP_S     = 30         # quiet period after boot so you can ignore false hits


pir = Pin(PIR_PIN, Pin.IN, Pin.PULL_DOWN)


def fmt_uptime(ms):
    s = ms // 1000
    return "{:02d}:{:02d}:{:02d}".format(s // 3600, (s // 60) % 60, s % 60)


print("MH-SR505 PIR test on GP{}".format(PIR_PIN))
print("Warming up for {} seconds - keep still...".format(WARMUP_S))

boot_ms          = time.ticks_ms()
prev_level       = pir.value()
motion_count     = 0
last_trigger_ms  = None
last_print_ms    = 0
warmed_up        = False

print("time      level  count  event")
print("-" * 48)

while True:
    now   = time.ticks_ms()
    level = pir.value()

    # Mark the warm-up boundary once.
    if not warmed_up and time.ticks_diff(now, boot_ms) >= WARMUP_S * 1000:
        warmed_up = True
        print("{}  ----   ----   warm-up complete, sensor live"
              .format(fmt_uptime(time.ticks_diff(now, boot_ms))))

    # Edge detection - the interesting moments.
    if level and not prev_level:
        motion_count   += 1
        last_trigger_ms = now
        print("{}  HIGH   {:>4}   MOTION!  (rising edge)".format(
            fmt_uptime(time.ticks_diff(now, boot_ms)),
            motion_count,
        ))
        last_print_ms = now
    elif not level and prev_level:
        print("{}   LOW   {:>4}   clear    (falling edge)".format(
            fmt_uptime(time.ticks_diff(now, boot_ms)),
            motion_count,
        ))
        last_print_ms = now

    # Heartbeat so you can see the script is alive even when nothing moves.
    if time.ticks_diff(now, last_print_ms) >= HEARTBEAT_MS:
        if last_trigger_ms is None:
            ago = "never"
        else:
            ago = "{}s ago".format(time.ticks_diff(now, last_trigger_ms) // 1000)
        print("{}  {:>4}   {:>4}   idle (last: {})".format(
            fmt_uptime(time.ticks_diff(now, boot_ms)),
            "HIGH" if level else "LOW",
            motion_count,
            ago,
        ))
        last_print_ms = now

    prev_level = level
    time.sleep_ms(SAMPLE_MS)

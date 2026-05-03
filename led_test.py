"""
Traffic-light LED test for the Pico 2W.

Runs through several patterns so you can confirm each LED is wired
correctly and working.  No sensor input - just a stand-alone test.

Wiring
------
  Red LED    (+ ~330 ohm resistor) -> GP15  -> GND
  Yellow LED (+ ~330 ohm resistor) -> GP16  -> GND
  Green LED  (+ ~330 ohm resistor) -> GP17  -> GND

  The long leg of each LED goes to the GPIO pin (through the resistor).
  The short leg goes to GND.

Test phases (each loop)
-----------------------
  1. Individual check - red, then yellow, then green, one at a time.
     Lets you confirm each pin is wired to the colour you think it is.
  2. All on / all off - quick sanity check that all three light up
     together at the same brightness.
  3. UK traffic-light sequence - GREEN -> YELLOW -> RED -> RED+YELLOW
     -> GREEN, with realistic-ish hold times.
  4. Knight Rider sweep - chase back and forth across the three LEDs.
  5. Disco finale - all three blink fast a few times.

Each step prints what it is doing so you can match the lights to the
terminal.  Press Ctrl-C in Thonny / your REPL to stop.
"""

import time
from machine import Pin


# ---------- Pins ----------
led_r = Pin(15, Pin.OUT, value=0)
led_y = Pin(16, Pin.OUT, value=0)
led_g = Pin(17, Pin.OUT, value=0)

LEDS = (("RED", led_r), ("YELLOW", led_y), ("GREEN", led_g))


def set_leds(r, y, g):
    led_r.value(r)
    led_y.value(y)
    led_g.value(g)


def all_off():
    set_leds(0, 0, 0)


# ---------- Phase 1: one at a time ----------
def phase_individual():
    print("\n[1] Individual LED check")
    for name, led in LEDS:
        print("    {} on".format(name))
        all_off()
        led.value(1)
        time.sleep(1)
    all_off()


# ---------- Phase 2: all together ----------
def phase_all_together():
    print("\n[2] All on / all off")
    for _ in range(3):
        print("    all ON")
        set_leds(1, 1, 1)
        time.sleep(0.5)
        print("    all OFF")
        all_off()
        time.sleep(0.5)


# ---------- Phase 3: UK traffic-light cycle ----------
def phase_traffic_light():
    print("\n[3] UK traffic-light sequence")
    print("    GREEN  (go)         3.0s")
    set_leds(0, 0, 1); time.sleep(3.0)
    print("    YELLOW (slow down)  1.0s")
    set_leds(0, 1, 0); time.sleep(1.0)
    print("    RED    (stop)       3.0s")
    set_leds(1, 0, 0); time.sleep(3.0)
    print("    RED+YELLOW (ready)  1.0s")
    set_leds(1, 1, 0); time.sleep(1.0)
    print("    GREEN  (go again)   1.0s")
    set_leds(0, 0, 1); time.sleep(1.0)
    all_off()


# ---------- Phase 4: chase sweep ----------
def phase_sweep():
    print("\n[4] Knight Rider sweep")
    frames = [
        (1, 0, 0), (0, 1, 0), (0, 0, 1),
        (0, 1, 0), (1, 0, 0), (0, 1, 0),
        (0, 0, 1), (0, 1, 0),
    ]
    for _ in range(3):
        for r, y, g in frames:
            set_leds(r, y, g)
            time.sleep(0.08)
    all_off()


# ---------- Phase 5: finale ----------
def phase_finale():
    print("\n[5] Disco finale")
    for _ in range(8):
        set_leds(1, 1, 1); time.sleep(0.08)
        set_leds(0, 0, 0); time.sleep(0.08)


# ---------- Main loop ----------
print("Traffic-light LED test  (R=GP15  Y=GP16  G=GP17)")
print("Watch the LEDs and match them to the terminal output.")
print("Ctrl-C to stop.")

cycle = 0
try:
    while True:
        cycle += 1
        print("\n========== Cycle {} ==========".format(cycle))
        phase_individual()
        phase_all_together()
        phase_traffic_light()
        phase_sweep()
        phase_finale()
        all_off()
        print("\n... pause 2s before next cycle ...")
        time.sleep(2)
except KeyboardInterrupt:
    all_off()
    print("\nStopped, all LEDs off.")

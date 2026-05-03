"""
Simple green-LED blink test on GP18 (Pico 2W).

Wiring
------
  Green LED (+ ~330 ohm resistor) -> GP18 -> GND
    Long leg of LED  -> resistor -> GP18
    Short leg of LED -> GND

What it does
------------
Blinks the LED on and off once per second and prints the state to the
terminal so you can confirm both the wiring and the GPIO are working.
Ctrl-C in the REPL stops it and leaves the LED off.
"""

import time
from machine import Pin


LED_PIN  = 18
ON_MS    = 500    # how long the LED stays ON  per cycle
OFF_MS   = 500    # how long the LED stays OFF per cycle


led = Pin(LED_PIN, Pin.OUT, value=0)


print("Green LED blink test on GP{}".format(LED_PIN))
print("Ctrl-C to stop.")

count = 0
try:
    while True:
        count += 1
        led.value(1)
        print("{:>4}  ON".format(count))
        time.sleep_ms(ON_MS)

        led.value(0)
        print("{:>4}  off".format(count))
        time.sleep_ms(OFF_MS)
except KeyboardInterrupt:
    led.value(0)
    print("\nStopped, LED off.")

from machine import Pin, PWM
from utime import sleep, sleep_ms, ticks_ms, ticks_diff
import math

SERVO_PIN = 15
MIN_US = 500
MAX_US = 2500
PERIOD_US = 20000  # 50 Hz

servo = PWM(Pin(SERVO_PIN))
servo.freq(50)


def write_angle(angle):
    angle = max(0, min(180, angle))
    pulse_us = MIN_US + (MAX_US - MIN_US) * angle / 180
    servo.duty_u16(int(pulse_us * 65535 / PERIOD_US))


def write_us(pulse_us):
    pulse_us = max(MIN_US, min(MAX_US, pulse_us))
    servo.duty_u16(int(pulse_us * 65535 / PERIOD_US))


def move_to(target, current, speed_dps=120):
    step = 1 if target > current else -1
    delay_ms = int(1000 / speed_dps)
    for a in range(current, target + step, step):
        write_angle(a)
        sleep_ms(delay_ms)
    return target


def demo_endpoints():
    print("1. Endpoints: 0 -> 90 -> 180")
    for a in (0, 90, 180, 90):
        write_angle(a)
        sleep(0.8)


def demo_sweep():
    print("2. Smooth sweep 0..180..0")
    for a in range(0, 181, 2):
        write_angle(a)
        sleep_ms(15)
    for a in range(180, -1, -2):
        write_angle(a)
        sleep_ms(15)


def demo_speeds():
    print("3. Speed control: slow, medium, fast")
    pos = 0
    write_angle(pos); sleep(0.3)
    for speed in (30, 120, 360):
        print("   {} deg/s".format(speed))
        pos = move_to(180 if pos == 0 else 0, pos, speed)
        sleep(0.2)


def demo_easing():
    print("4. Eased motion (sine ramp)")
    steps = 80
    for i in range(steps + 1):
        t = i / steps
        a = 90 - 90 * math.cos(math.pi * t)  # 0 -> 180 with ease in/out
        write_angle(a)
        sleep_ms(15)
    for i in range(steps + 1):
        t = i / steps
        a = 180 - (90 - 90 * math.cos(math.pi * t))
        write_angle(a)
        sleep_ms(15)


def demo_micro_steps():
    print("5. Fine resolution: 1 deg steps around center")
    for a in range(85, 96):
        write_angle(a)
        sleep_ms(120)
    for a in range(95, 84, -1):
        write_angle(a)
        sleep_ms(120)


def demo_pulse_range():
    print("6. Raw pulse width sweep ({}..{} us)".format(MIN_US, MAX_US))
    for us in range(MIN_US, MAX_US + 1, 25):
        write_us(us)
        sleep_ms(10)
    for us in range(MAX_US, MIN_US - 1, -25):
        write_us(us)
        sleep_ms(10)


def demo_wiggle():
    print("7. Wiggle / tremor around center")
    end = ticks_ms() + 2000
    while ticks_diff(end, ticks_ms()) > 0:
        write_angle(80)
        sleep_ms(60)
        write_angle(100)
        sleep_ms(60)


def demo_sequence():
    print("8. Choreographed sequence")
    for a in (45, 135, 45, 135, 90, 0, 180, 90):
        write_angle(a)
        sleep(0.4)


def demo_hold():
    print("9. Hold center for 2 s (servo actively resists load)")
    write_angle(90)
    sleep(2)


def demo_release():
    print("10. Release torque (stop PWM, servo goes limp)")
    servo.duty_u16(0)
    sleep(1.5)


DEMOS = (
    demo_endpoints,
    demo_sweep,
    demo_speeds,
    demo_easing,
    demo_micro_steps,
    demo_pulse_range,
    demo_wiggle,
    demo_sequence,
    demo_hold,
    demo_release,
)


print("Servo demo on GP{} (Ctrl-C to stop).".format(SERVO_PIN))
try:
    write_angle(90)
    sleep(0.5)
    for demo in DEMOS:
        demo()
        sleep(0.4)
    print("All demos complete.")
except KeyboardInterrupt:
    print("Interrupted.")
finally:
    servo.deinit()
    print("Finished.")

from machine import Pin
from utime import sleep, sleep_ms, ticks_ms, ticks_diff
import neopixel
import math
import random

PIN = 0
WIDTH = 8
HEIGHT = 8
NUM = WIDTH * HEIGHT
SERPENTINE = True  # rows zigzag; set False if your matrix wires straight
BRIGHTNESS = 0.25  # 0..1, keep low to limit current draw

np = neopixel.NeoPixel(Pin(PIN), NUM)


def scale(c):
    return (int(c[0] * BRIGHTNESS), int(c[1] * BRIGHTNESS), int(c[2] * BRIGHTNESS))


def xy(x, y):
    if SERPENTINE and (y & 1):
        x = WIDTH - 1 - x
    return y * WIDTH + x


def set_xy(x, y, color):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        np[xy(x, y)] = scale(color)


def fill(color):
    c = scale(color)
    for i in range(NUM):
        np[i] = c


def clear():
    for i in range(NUM):
        np[i] = (0, 0, 0)


def show():
    np.write()


def wheel(pos):
    pos &= 255
    if pos < 85:
        return (pos * 3, 255 - pos * 3, 0)
    if pos < 170:
        pos -= 85
        return (255 - pos * 3, 0, pos * 3)
    pos -= 170
    return (0, pos * 3, 255 - pos * 3)


def hsv(h, s=1.0, v=1.0):
    i = int(h * 6) % 6
    f = h * 6 - int(h * 6)
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    if i == 0: r, g, b = v, t, p
    elif i == 1: r, g, b = q, v, p
    elif i == 2: r, g, b = p, v, t
    elif i == 3: r, g, b = p, q, v
    elif i == 4: r, g, b = t, p, v
    else: r, g, b = v, p, q
    return (int(r * 255), int(g * 255), int(b * 255))


def demo_solid_colors():
    print("1. Solid colors")
    for c in ((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0),
              (0, 255, 255), (255, 0, 255), (255, 255, 255)):
        fill(c); show(); sleep_ms(400)
    clear(); show()


def demo_color_wipe():
    print("2. Color wipe")
    for c in ((255, 0, 0), (0, 255, 0), (0, 0, 255)):
        for i in range(NUM):
            np[i] = scale(c); show(); sleep_ms(15)
    clear(); show()


def demo_rainbow_cycle():
    print("3. Rainbow cycle (whole matrix)")
    for j in range(256 * 2):
        fill(wheel(j))
        show()
        sleep_ms(5)


def demo_rainbow_gradient():
    print("4. Rainbow gradient across pixels")
    for j in range(256 * 2):
        for i in range(NUM):
            np[i] = scale(wheel((i * 256 // NUM + j) & 255))
        show()
        sleep_ms(10)


def demo_theater_chase():
    print("5. Theater chase")
    for _ in range(80):
        for q in range(3):
            for i in range(0, NUM, 3):
                if i + q < NUM:
                    np[i + q] = scale((255, 80, 0))
            show(); sleep_ms(60)
            for i in range(0, NUM, 3):
                if i + q < NUM:
                    np[i + q] = (0, 0, 0)


def demo_sparkle():
    print("6. Sparkle")
    end = ticks_ms() + 4000
    while ticks_diff(end, ticks_ms()) > 0:
        for i in range(NUM):
            r, g, b = np[i]
            np[i] = (r * 7 // 10, g * 7 // 10, b * 7 // 10)
        for _ in range(3):
            np[random.randint(0, NUM - 1)] = scale((255, 255, 255))
        show(); sleep_ms(40)
    clear(); show()


def demo_plasma():
    print("7. Plasma")
    t0 = ticks_ms()
    while ticks_diff(ticks_ms(), t0) < 6000:
        t = ticks_diff(ticks_ms(), t0) / 400.0
        for y in range(HEIGHT):
            for x in range(WIDTH):
                v = (math.sin(x / 1.5 + t)
                     + math.sin(y / 1.5 + t)
                     + math.sin((x + y) / 2.0 + t)
                     + math.sin(math.sqrt(x * x + y * y) / 1.2 + t))
                h = (v + 4) / 8.0
                set_xy(x, y, hsv(h % 1.0))
        show()


def demo_bouncing_ball():
    print("8. Bouncing ball")
    x, y = 0, 0
    dx, dy = 1, 1
    hue = 0
    for _ in range(120):
        clear()
        set_xy(x, y, hsv((hue % 360) / 360.0))
        show(); sleep_ms(60)
        x += dx; y += dy
        if x <= 0 or x >= WIDTH - 1: dx = -dx
        if y <= 0 or y >= HEIGHT - 1: dy = -dy
        hue += 8
    clear(); show()


def demo_rain():
    print("9. Falling rain")
    drops = []  # (x, y, hue)
    for _ in range(120):
        for i in range(NUM):
            r, g, b = np[i]
            np[i] = (r * 6 // 10, g * 6 // 10, b * 6 // 10)
        if random.random() < 0.5:
            drops.append([random.randint(0, WIDTH - 1), 0,
                          random.random()])
        new_drops = []
        for d in drops:
            set_xy(d[0], d[1], hsv(d[2], 0.7, 1.0))
            d[1] += 1
            if d[1] < HEIGHT:
                new_drops.append(d)
        drops = new_drops
        show(); sleep_ms(80)
    clear(); show()


def demo_expanding_rings():
    print("10. Expanding rings")
    cx, cy = 3.5, 3.5
    for frame in range(120):
        for y in range(HEIGHT):
            for x in range(WIDTH):
                d = math.sqrt((x - cx) ** 2 + (y - cy) ** 2)
                v = (math.sin(d * 1.2 - frame * 0.3) + 1) / 2
                set_xy(x, y, hsv((d / 6 + frame / 60) % 1.0, 1.0, v))
        show(); sleep_ms(30)


def demo_smiley():
    print("11. Smiley face")
    pixels = [
        (2, 1), (5, 1),
        (2, 2), (5, 2),
        (1, 5), (6, 5),
        (2, 6), (3, 6), (4, 6), (5, 6),
    ]
    clear()
    for x, y in pixels:
        set_xy(x, y, (255, 220, 0))
    show(); sleep(2)
    clear(); show()


def demo_fade_out():
    print("12. Fade to black")
    fill((255, 255, 255))
    show(); sleep_ms(300)
    for k in range(20, -1, -1):
        for i in range(NUM):
            np[i] = (12 * k, 12 * k, 12 * k)
        show(); sleep_ms(60)
    clear(); show()


DEMOS = (
    demo_solid_colors,
    demo_color_wipe,
    demo_rainbow_cycle,
    demo_rainbow_gradient,
    demo_theater_chase,
    demo_sparkle,
    demo_plasma,
    demo_bouncing_ball,
    demo_rain,
    demo_expanding_rings,
    demo_smiley,
    demo_fade_out,
)


print("NeoPixel 8x8 demo on GP{} (Ctrl-C to stop).".format(PIN))
try:
    for demo in DEMOS:
        demo()
        sleep_ms(300)
    print("All demos complete.")
except KeyboardInterrupt:
    print("Interrupted.")
finally:
    clear(); show()
    print("Finished.")

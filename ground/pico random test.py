import time
import sys
import json
import random
import uselect
from machine import Pin

p_time = time.ticks_ms()
led = Pin("LED", Pin.OUT)

poll = uselect.poll()
poll.register(sys.stdin, uselect.POLLIN)

playing = False

while True:
    if poll.poll(0):
        line = sys.stdin.readline().strip()

        if line == 'pl':
            playing = True
            led.on()
            print('c')

        elif line == 'pa':
            playing = False
            led.off()
            print('c')

    if time.ticks_diff(time.ticks_ms(), p_time) >= 1000:
        p_time = time.ticks_ms()

        data = {
            "timestamp": time.ticks_ms() / 1000,
            "voltage": round(random.uniform(3.8, 4.2), 3),
            "temp": round(random.uniform(15, 30), 2),
            "pressure": round(random.uniform(980, 1020), 2),
            "light": {
                "F1": random.randint(100, 200),
                "F2": random.randint(150, 250),
                "FZ": random.randint(350, 500),
                "F3": random.randint(600, 850),
                "F4": random.randint(1500, 2200),
                "F5": random.randint(2200, 2800),
                "FY": random.randint(2700, 3200),
                "FXL": random.randint(1400, 1900),
                "F6": random.randint(800, 1100),
                "F7": random.randint(300, 500),
                "F8": random.randint(150, 300),
                "NIR": random.randint(50, 120),
                "CLEAR": random.randint(4500, 5500)
            }
        }

        print(json.dumps(data))


import json
import random

DEMO_DURATION = 60
DEMO_INDEX = 0

def generate_demo_data(t):
    altitude = (t / (DEMO_DURATION - 1)) * 1000
    altitude += random.uniform(-1.5, 1.5)

    pressure = 1013.25 * (1 - 2.25577e-5 * altitude) ** 5.25588
    pressure += random.uniform(-0.4, 0.4)

    temp = 25 - (altitude / 1000) * 7
    temp += random.uniform(-0.3, 0.3)

    voltage = 4.2 - (t / DEMO_DURATION) * 0.12
    voltage += random.uniform(-0.015, 0.015)

    light = {
        "F1": int(120 + altitude * 0.15 + random.uniform(-10, 10)),
        "F2": int(185 + altitude * 0.20 + random.uniform(-12, 12)),
        "FZ": int(410 + altitude * 0.30 + random.uniform(-20, 20)),
        "F3": int(720 + altitude * 0.45 + random.uniform(-30, 30)),
        "F4": int(1850 + altitude * 0.65 + random.uniform(-50, 50)),
        "F5": int(2600 + altitude * 0.80 + random.uniform(-60, 60)),
        "FY": int(3000 + altitude * 0.90 + random.uniform(-70, 70)),
        "FXL": int(1700 + altitude * 0.70 + random.uniform(-50, 50)),
        "F6": int(950 + altitude * 0.50 + random.uniform(-30, 30)),
        "F7": int(420 + altitude * 0.30 + random.uniform(-20, 20)),
        "F8": int(210 + altitude * 0.20 + random.uniform(-12, 12)),
        "NIR": int(80 + altitude * 0.08 + random.uniform(-8, 8)),
        "VIS": int(5100 + altitude * 1.5 + random.uniform(-100, 100))
    }

    return {
        "timestamp": t,
        "voltage": round(voltage, 3),
        "temp": round(temp, 2),
        "pressure": round(pressure, 2),
        "altitude": round(altitude, 2),
        "light": light
    }


def receive_data():
    global DEMO_INDEX

    if DEMO_INDEX >= DEMO_DURATION:
        return None

    data = generate_demo_data(DEMO_INDEX)
    DEMO_INDEX += 1

    return data


if __name__ == "__main__":
    with open("demo_data.jsonl", "w") as f:
        for _ in range(DEMO_DURATION):
            data = receive_data()

            if data is None:
                break

            f.write(json.dumps(data) + "\n")

    print("generated")

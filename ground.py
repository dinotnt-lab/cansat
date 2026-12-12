import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button
import json
import time
import os
import serial
from serial.tools import list_ports
import re

DEMO = True
COM = "COM18"
MAX_POINTS = 300

CHANNELS = [
    'F1', 'F2', 'FZ', 'F3', 'F4', 'F5',
    'FY', 'FXL', 'F6', 'F7', 'F8', 'NIR', 'VIS'
]

COLOR_MAP = {
    'F1': ('violet', 405, '#8B00FF'),
    'F2': ('violet', 425, '#6A00FF'),
    'FZ': ('blue', 450, '#0000FF'),
    'F3': ('blue-cyan', 475, '#007FFF'),
    'F4': ('green', 515, '#00FF80'),
    'F5': ('green', 550, '#80FF00'),
    'FY': ('yellow-green', 555, '#AAFF00'),
    'FXL': ('orange', 600, '#FFBF00'),
    'F6': ('red', 640, '#FF0000'),
    'F7': ('deep red', 690, '#B30000'),
    'F8': ('near infrared', 745, '#800000'),
    'NIR': ('infrared', 855, '#4B0082'),
    'VIS': ('visible broadband', None, '#FFFFFF')
}

# Serial connection / demo data

if DEMO:
    with open("demo_data.jsonl") as f:
        DEMODATA = [json.loads(line) for line in f if line.strip()]
    demo_index = 0
else:
    try:
        pico = serial.Serial(COM, 115200, timeout=1)
    except serial.SerialException:
        ports = [p.device for p in list_ports.comports()]
        print(f"Could not connect to {COM}. Available ports: {ports}")
        raise SystemExit(1)

# Data storage

timestamps = []
altitudes = []
temperatures = []
pressures = []
voltages = []
colors = []

start_time = time.monotonic()
previous_timestamp = None

# Figure setup

plt.style.use("dark_background")

fig = plt.figure(figsize=(14, 7))
gs = fig.add_gridspec(2, 4)

ax_alt = fig.add_subplot(gs[0, 0])
ax_temp = fig.add_subplot(gs[0, 1])
ax_pressure = fig.add_subplot(gs[1, 0])
ax_voltage = fig.add_subplot(gs[1, 1])
ax_colors = fig.add_subplot(gs[:, 2:4])

axes = [ax_alt, ax_temp, ax_pressure, ax_voltage, ax_colors]

# Control buttons

ax_pause = plt.axes([0.02, 0.93, 0.10, 0.05])
ax_play = plt.axes([0.13, 0.93, 0.10, 0.05])

btn_pause = Button(ax_pause, "pause")
btn_play = Button(ax_play, "play")

def pause_m(event):
    if not DEMO:
        pico.write(b'pause\n')
        print("sent: pause")

def play_m(event):
    if not DEMO:
        pico.write(b'play\n')
        print("sent: play")

btn_pause.on_clicked(pause_m)
btn_play.on_clicked(play_m)

# Plot setup

line_alt, = ax_alt.plot([], [], marker='o')
line_temp, = ax_temp.plot([], [], marker='o')
line_pressure, = ax_pressure.plot([], [], marker='o')
line_voltage, = ax_voltage.plot([], [], marker='o')

lines = [line_alt, line_temp, line_pressure, line_voltage]

ax_alt.set(title="altitude", ylabel="altitude (m)", xlabel="time (s)")
ax_temp.set(title="temperature", ylabel="temperature (C)", xlabel="time (s)")
ax_pressure.set(title="pressure", ylabel="pressure (hPa)", xlabel="time (s)")
ax_voltage.set(title="battery voltage", ylabel="voltage (V)", xlabel="time (s)")
ax_colors.set(title="light spectrum", ylabel="light intensity", xlabel="time (s)")

color_lines = {}

for channel, (name, wavelength, hex_color) in COLOR_MAP.items():
    label = f"({name}) {wavelength}nm" if wavelength else "(visible)"

    line, = ax_colors.plot(
        [], [],
        label=label,
        color=hex_color,
        linestyle='--' if channel in ('VIS', 'NIR') else '-'
    )

    color_lines[channel] = line

ax_colors.legend(loc="upper left", ncol=3, fontsize=8)

for ax in axes:
    ax.grid(True, alpha=0.3)

fig.suptitle("live data")
fig.tight_layout()

# Data receiving

def receive_data():
    global demo_index

    if DEMO:
        if demo_index >= len(DEMODATA):
            return None

        data = DEMODATA[demo_index]
        demo_index += 1
        return data

    try:
        raw = pico.readline().decode("utf-8").strip()

        if not raw:
            return None

        print(raw)

        values = re.split(r"[A-Za-z]", raw)
        values = [v for v in values if v]

        if len(values) != 18:
            return None

        return {
            'timestamp': float(values[0]),
            'voltage': float(values[1]),
            'temp': float(values[2]),
            'pressure': float(values[3]),
            'altitude': float(values[4]),
            'light': {
                channel: int(value)
                for channel, value in zip(CHANNELS, values[5:])
            }
        }

    except (ValueError, UnicodeError):
        return None

    except serial.SerialException:
        print("Serial connection lost.")
        raise SystemExit(1)

# Animation update

def update(frame):
    global previous_timestamp, log_file

    data = receive_data()

    if data is None:
        return

    if data['timestamp'] == previous_timestamp:
        return

    previous_timestamp = data['timestamp']

    received = time.monotonic() - start_time

    timestamps.append(received)
    altitudes.append(data['altitude'])
    temperatures.append(data['temp'])
    pressures.append(data['pressure'])
    voltages.append(data['voltage'])
    colors.append(data['light'])

    for values in [
        timestamps, altitudes, temperatures,
        pressures, voltages, colors
    ]:
        if len(values) > MAX_POINTS:
            del values[:-MAX_POINTS]

    # Log data
    logged_data = {
        "timereceived": received,
        "data": data
    }

    log_file.write(json.dumps(logged_data) + "\n")

    # Update graphs
    for line, values in zip(
        lines,
        [altitudes, temperatures, pressures, voltages]
    ):
        line.set_data(timestamps, values)

    for channel, line in color_lines.items():
        line.set_data(
            timestamps,
            [reading[channel] for reading in colors]
        )

    # Rescale graphs
    for ax in axes:
        ax.relim()
        ax.autoscale_view()

    return (*lines, *color_lines.values())

# Start

ani = FuncAnimation(
    fig,
    update,
    interval=500,
    blit=False,
    cache_frame_data=False
)

if __name__ == "__main__":
    try:
        log_file = open("log.jsonl", "w")
        plt.show()
    finally:
        plt.close()

        log_file.close()

        if os.path.exists("log.jsonl"):
            os.rename(
                "log.jsonl",
                f"log_{time.strftime('%Y-%m-%d_%H-%M-%S')}.jsonl"
            )

        if not DEMO:
            pico.close()

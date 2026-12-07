import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button
import json
import time
import os
import serial

pico = serial.Serial('COM17', 115200, timeout=1)

DEMO = False
DEMOINDEX = 0
with open("demo_data.jsonl", "r") as f:
    DEMODATA = [json.loads(line) for line in f if line.strip()]

timestamps = []
altitudes = []
temperatures = []
pressures = []
voltages = []
colors = []

color_map = {
    'F1': {'color': 'violet', 'wavelength': 405, 'hex': '#8B00FF'},
    'F2': {'color': 'violet', 'wavelength': 425, 'hex': '#6A00FF'},
    'FZ': {'color': 'blue', 'wavelength': 450, 'hex': '#0000FF'},
    'F3': {'color': 'blue', 'wavelength': 475, 'hex': '#007FFF'},
    'F4': {'color': 'cyan', 'wavelength': 515, 'hex': '#00FF80'},
    'FY': {'color': 'green', 'wavelength': 555, 'hex': '#80FF00'},
    'F5': {'color': 'green', 'wavelength': 550, 'hex': '#00FF00'},
    'FXL': {'color': 'orange', 'wavelength': 600, 'hex': '#FFBF00'},
    'F6': {'color': 'red', 'wavelength': 640, 'hex': '#FF0000'},
    'F7': {'color': 'deep red', 'wavelength': 690, 'hex': '#B30000'},
    'F8': {'color': 'near infrared', 'wavelength': 745, 'hex': '#800000'},
    'NIR': {'color': 'infrared', 'wavelength': 855, 'hex': '#4B0082'},
    'CLEAR': {'color': 'visible', 'wavelength': None, 'hex': '#FFFFFF'}
}

plt.style.use("dark_background")

fig = plt.figure(figsize=(14, 7))
gs = fig.add_gridspec(2, 4)

ax_pause = plt.axes([0.02, 0.93, 0.10, 0.05])
ax_play = plt.axes([0.13, 0.93, 0.10, 0.05])

btn_pause = Button(ax_pause, "pause")
btn_play = Button(ax_play, "play")

def pause_m(event):
    pico.write(b'pa\n')
    while pico.readline().decode("utf-8").strip() != 'c':
        pass
    print('confirmed')

def play_m(event):
    pico.write(b'pl\n')
    while pico.readline().decode("utf-8").strip() != 'c':
        pass
    print('confirmed')


btn_pause.on_clicked(pause_m)
btn_play.on_clicked(play_m)

ax_alt = fig.add_subplot(gs[0, 0])
ax_temp = fig.add_subplot(gs[0, 1])
ax_pressure = fig.add_subplot(gs[1, 0])
ax_voltage = fig.add_subplot(gs[1, 1])

ax_colors = fig.add_subplot(gs[:, 2:4])

color_lines = {}

for channel, details in color_map.items():
    line, = ax_colors.plot(
        [],
        [],
        label='(' + details['color'] + ') ' + (str(details['wavelength']) + "nm") if details['wavelength'] else "(visible)",
        color=details['hex'],
        linestyle='-' if channel != 'CLEAR' and channel != 'NIR' else '--',
    )
    color_lines[channel] = line

ax_colors.legend(loc="upper left", ncol=3, fontsize=8)

line_alt, = ax_alt.plot([], [], marker = 'o')
line_temp, = ax_temp.plot([], [], marker = 'o')
line_pressure, = ax_pressure.plot([], [], marker = 'o')
line_voltage, = ax_voltage.plot([], [], marker = 'o')

ax_alt.set_title("altitude")
ax_alt.set_ylabel("altitude (m)")
ax_alt.set_xlabel("time (s)")

ax_temp.set_title("temperature")
ax_temp.set_ylabel("temperature (C)")
ax_temp.set_xlabel("time (s)")

ax_pressure.set_title("pressure")
ax_pressure.set_ylabel("pressure (hPa)")
ax_pressure.set_xlabel("time (s)")

ax_voltage.set_title("battery voltage")
ax_voltage.set_ylabel("voltage (V)")
ax_voltage.set_xlabel("time (s)")

ax_colors.set_title("light spectrum")
ax_colors.set_ylabel("light intensity")
ax_colors.set_xlabel("time (s)")

fig.suptitle("live data")
fig.tight_layout()

for ax in [ax_alt, ax_temp, ax_pressure, ax_voltage, ax_colors]:
    ax.grid(True, alpha=0.3)

def update(frame):
    data = receive_data()

    if data is None:
        return (
            line_alt, line_temp, line_pressure,
            line_voltage
        )

    pdata = parse_display_log(data)

    timestamps.append(pdata["timereceived"])
    altitudes.append(pdata["calculated"]["altitude"])
    temperatures.append(pdata["data"]["temp"])
    pressures.append(pdata["data"]["pressure"])
    voltages.append(pdata["data"]["voltage"])
    colors.append(pdata["data"]["light"])

    line_alt.set_data(timestamps, altitudes)
    line_temp.set_data(timestamps, temperatures)
    line_pressure.set_data(timestamps, pressures)
    line_voltage.set_data(timestamps, voltages)

    for channel in color_map.keys():
        channel_data = [reading[channel] for reading in colors]
        color_lines[channel].set_data(timestamps, channel_data)

    for ax in [ax_alt, ax_temp, ax_pressure, ax_voltage, ax_colors]:
        if ax.get_visible():
            ax.relim()
            ax.autoscale_view()

    return (
        line_alt, line_temp, line_pressure,
        line_voltage
    )


ani = FuncAnimation(
    fig,
    update,
    interval=1000,
    blit=False,
    cache_frame_data=False
)

def receive_data():
    global DEMOINDEX

    if DEMO:
        if DEMOINDEX >= len(DEMODATA):
            return None

        data = DEMODATA[DEMOINDEX]
        DEMOINDEX += 1
        return data

    picoout = pico.readline().decode("utf-8").strip()
    try:
        sensor_data = json.loads(picoout)
    except json.JSONDecodeError:
        return None
    except serial.SerialException:
        print("Serial connection lost. Exiting...")
        os.rename("log.jsonl", f"log_{time.strftime('%Y-%m-%d_%H-%M-%S')}.jsonl")
        exit(1)

    return sensor_data


def parse_display_log(sensor_data):
    if sensor_data is None:
        return

    altitude = 44330 * (
        1 - (sensor_data["pressure"] / 1013.25) ** 0.1903
    )

    pdata = {
        "timereceived": time.monotonic() - start_time,
        "data": sensor_data,
        "calculated": {
            "altitude": round(altitude, 2)
        }
    }

    with open("log.jsonl", "a") as f:
        f.write(json.dumps(pdata) + "\n")

    return pdata

if __name__ == "__main__":
    try:
        start_time = time.monotonic()
        open("log.jsonl", "w").close()
        plt.show()
    finally:
        plt.close()
        os.rename("log.jsonl", f"log_{time.strftime('%Y-%m-%d_%H-%M-%S')}.jsonl")
    
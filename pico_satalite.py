import board
import busio
import digitalio
import adafruit_rfm9x
import time
import json
import analogio
import adafruit_as7343
import adafruit_bmp3xx
import os

LOGGING = True

spi = busio.SPI(
    board.GP18,
    MOSI=board.GP19,
    MISO=board.GP16
)

cs = digitalio.DigitalInOut(board.GP17)
reset = digitalio.DigitalInOut(board.GP20)

rfm9x = adafruit_rfm9x.RFM9x(
    spi, cs, reset, 433.0,
    baudrate=2000000
)

i2c = board.STEMMA_I2C()

as7343 = adafruit_as7343.AS7343(i2c)
bmp390 = adafruit_bmp3xx.BMP3XX_I2C(i2c)

battery = analogio.AnalogIn(board.VOLTAGE_MONITOR)

bmp390.pressure_oversampling = 8
bmp390.temperature_oversampling = 2
bmp390.sea_level_pressure = 1013.25

start_time = time.monotonic()

logs = len(os.listdir())
LOGFILE = "log" + str(logs) + ".log"

led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT

def generate_data():
    timestamp = time.monotonic() - start_time

    channels = as7343.all_channels

    light = (
        "A" + str(int(channels[12])) +
        "B" + str(int(channels[6])) +
        "Z" + str(int(channels[0])) +
        "C" + str(int(channels[7])) +
        "D" + str(int(channels[8])) +
        "E" + str(int(channels[15])) +
        "Y" + str(int(channels[1])) +
        "L" + str(int(channels[2])) +
        "F" + str(int(channels[9])) +
        "G" + str(int(channels[13])) +
        "H" + str(int(channels[14])) +
        "N" + str(int(channels[3])) +
        "V" + str(int(channels[4]))
    )

    data = str(
        "t" + str(round(timestamp, 2)) +
        "v" + str(round(battery.value * 3.3 / 65535 * 2, 2)) +
        "T" + str(round(bmp390.temperature, 2)) +
        "p" + str(round(bmp390.pressure, 2)) +
        "a" + str(round(bmp390.altitude, 2)) +
        light
    )

    return data

counter = 0
last_sent = 0
log_file = open(LOGFILE, "a")

print("booted")

while True:
    data = generate_data()
    
    if counter % 2 == 0:
        print('last sent x seconds ago:', time.monotonic() - last_sent)
        packet = data.encode("utf-8")

        print("Packet size:", len(packet))

        rfm9x.send(packet)
        last_sent = time.monotonic()

    packet = rfm9x.receive(timeout=0.2)

    if packet is not None:
        print(packet)
        if packet == 'play':
            led.value = True
        elif packet == 'pause':
            led.value = False
            
    if LOGGING and log_file is not None:
        try:
            log_file.write(data + "\n")
        except OSError as e:
            print("LOGGING FAILED:", e)
            log_file.close()
            log_file = None

    counter += 1

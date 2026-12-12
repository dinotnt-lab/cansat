import board
import busio
import digitalio
import adafruit_rfm9x
import time
import sys
import supervisor
import json

led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT

spi = busio.SPI(
    board.GP18,
    MOSI=board.GP19,
    MISO=board.GP16
)

cs = digitalio.DigitalInOut(board.GP17)
reset = digitalio.DigitalInOut(board.GP20)

rfm9x = adafruit_rfm9x.RFM9x(
    spi,
    cs,
    reset,
    433.0,
    baudrate=1000000
)

buffer = ""
to_send = ''
last = 0
while True:
    packet = rfm9x.receive(timeout=0.1)
    
    if packet is not None:
        if to_send != '':
            rfm9x.send(to_send.encode('utf-8'))
            to_send = ''
            
        led.value = 1
        print(packet.decode("utf-8"))
        led.value = 0


    count = supervisor.runtime.serial_bytes_available

    if count > 0:
        buffer += sys.stdin.read(count)

    while "\n" in buffer:
        line, buffer = buffer.split("\n", 1)
        line = line.strip()

        if line:
            to_send = line

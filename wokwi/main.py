# RoadSense IoT Level-4 demonstration - Raspberry Pi Pico W (MicroPython)
import network, urequests, time, machine, math
from machine import Pin, ADC, I2C, PWM, time_pulse_us
import ssd1306

WIFI_SSID = "Wokwi-GUEST"
WIFI_PASSWORD = ""
API_URL = "http://d989d1114e802825-110-225-46-197.serveousercontent.com/api/v1/telemetry"
NODE_ID = "NODE_001"
DEVICE_API_KEY = ""
AUTO = True
AUTO_PATTERN = (12, 22, 35, 48, 67, 82, 94, 56, 28)
auto_index = 0

i2c = I2C(0, scl=Pin(5), sda=Pin(4), freq=400000)
pot = ADC(26)
trig, echo = Pin(16, Pin.OUT), Pin(17, Pin.IN)
button = Pin(14, Pin.IN, Pin.PULL_UP)
green, yellow, red = Pin(10, Pin.OUT), Pin(11, Pin.OUT), Pin(12, Pin.OUT)
buzzer = PWM(Pin(13))
buzzer.freq(1000)
buzzer.duty_u16(0)

print("I2C devices:", [hex(x) for x in i2c.scan()])
oled = ssd1306.SSD1306_I2C(128, 64, i2c)
oled.fill(0)
oled.text("RoadSense", 0, 0)
oled.text("Starting...", 0, 20)
oled.show()

def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    for attempt in range(3):
        if wlan.isconnected():
            break
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        for _ in range(40):
            if wlan.isconnected():
                break
            time.sleep_ms(500)
        print("WiFi attempt", attempt + 1, wlan.isconnected())
    print("WiFi:", "connected" if wlan.isconnected() else "offline")
    return wlan

def calculate_score(vib, temp, curr, rpm):
    score = (vib * 0.5) + ((temp - 35) * 0.8) + ((curr - 1) * 5) + (abs(1500 - rpm) * 0.05)
    if score < 0:
        score = 0
    if score > 100:
        score = 100
    return int(score)

def get_status(score):
    if score < 40:
        return "NORMAL"
    elif score < 75:
        return "WARNING"
    else:
        return "CRITICAL"

def set_indicators(status):
    green.value(1 if status == "NORMAL" else 0)
    yellow.value(1 if status == "WARNING" else 0)
    red.value(1 if status == "CRITICAL" else 0)
    if status == "CRITICAL":
        buzzer.freq(1000)
        buzzer.duty_u16(32768)
    else:
        buzzer.duty_u16(0)

def show_oled(vib, score, status):
    oled.fill(0)
    oled.text("NODE_001", 0, 0)
    oled.text("MODE:" + ("AUTO" if AUTO else "MANUAL"), 0, 15)
    oled.text("VIB:" + str(vib), 0, 30)
    oled.text("SCORE:" + str(score), 0, 45)
    oled.text(status, 70, 45)
    oled.show()

wlan = connect_wifi()
last_btn = 1
print("RoadSense Pico W ready. Press MODE to switch AUTO/MANUAL.")

while True:
    btn = button.value()
    if last_btn == 1 and btn == 0:
        AUTO = not AUTO
        print("MODE:", "AUTO" if AUTO else "MANUAL")
    last_btn = btn

    if AUTO:
        vib = AUTO_PATTERN[auto_index % len(AUTO_PATTERN)]
        auto_index += 1
        temp = 55
        curr = 3.5
        rpm = 1480
    else:
        raw = pot.read_u16()
        vib = raw * 100 // 65535
        temp = 55
        curr = 3.5
        rpm = 1480

    score = calculate_score(vib, temp, curr, rpm)
    status = get_status(score)
    set_indicators(status)
    show_oled(vib, score, status)

    print("MODE:", "AUTO" if AUTO else "MANUAL", "VIB:", vib, "SCORE:", score, status)

    if not wlan.isconnected():
        wlan = connect_wifi()

    if wlan.isconnected():
        try:
            data = {"node_id": NODE_ID, "vibration": vib, "temperature": temp, "current": curr, "rpm": rpm, "health_score": score, "anomaly_score": score / 100, "status": status, "mode": "AUTO" if AUTO else "MANUAL", "source": "wokwi"}
            headers = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0", "Connection": "close", "Accept": "application/json"}
            if DEVICE_API_KEY:
                headers["X-API-Key"] = DEVICE_API_KEY
            r = urequests.post(API_URL, json=data, headers=headers)
            print("Sent:", r.status_code)
            r.close()
        except Exception as e:
            print("Send error:", e)

    time.sleep(5)
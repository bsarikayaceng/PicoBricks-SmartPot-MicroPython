# --- Imports ---
import utime
from machine import Pin, I2C, ADC, PWM
from picobricks import SSD1306_I2C, SHTC3, MotorDriver, NEC_16, IR_RX

# === Pin Assignments & Constants ===
SOIL_PIN = 39       # Soil moisture sensor analog pin
LDR_PIN  = 35       # LDR (light sensor) analog pin
BUZZER_PIN = 16     # Buzzer pin
I2C_SCL = 22        # I2C SCL pin
I2C_SDA = 21        # I2C SDA pin

# === Light Sensor Threshold ===
# Threshold for "Good Evening" vs "Have a Nice Day"
# NOTE: Adjust this value based on YOUR LDR sensor readings.
# Recommended: open Serial Monitor, observe LDR values in bright/dark conditions, and choose a suitable threshold.
LIGHT_THRESHOLD_RAW12 = 1000   # in 12-bit ADC scale (0..4095)

# === Soil Moisture Calibration ===
# These are the raw ADC values for dry and wet soil.
# IMPORTANT: Adjust DRY_RAW12 and WET_RAW12 for your own sensor by observing analogRead() in completely dry and fully wet soil.
DRY_RAW12 = 3200   # Example: dry soil ~3200
WET_RAW12 = 2810   # Example: wet soil ~2810

# === Initialize Peripherals ===
i2c = I2C(0, scl=Pin(I2C_SCL), sda=Pin(I2C_SDA))
oled = SSD1306_I2C(128, 64, i2c, addr=0x3C)
shtc3 = SHTC3(i2c)
motor = MotorDriver(i2c)

soil_adc = ADC(Pin(SOIL_PIN))
ldr_adc  = ADC(Pin(LDR_PIN))
try:
    # Configure ADC for 0–3.3V input range, 12-bit resolution
    soil_adc.atten(ADC.ATTN_11DB); soil_adc.width(ADC.WIDTH_12BIT)
    ldr_adc.atten(ADC.ATTN_11DB);  ldr_adc.width(ADC.WIDTH_12BIT)
except:
    pass

buzzer = PWM(Pin(BUZZER_PIN))
buzzer.duty_u16(0)  # Start buzzer OFF

# === IR Remote State Variables ===
data_rcvd = False
ir_data = 0

def ir_callback(data, addr, ctrl):
    """Callback for IR remote data reception"""
    global data_rcvd, ir_data
    if data > 0:
        ir_data = data
        data_rcvd = True

# Initialize IR receiver
ir = NEC_16(Pin(17, Pin.IN), ir_callback)

# === Application State ===
humiditySettingMode = False
humidityThreshold = -1
targetSoilPercent = -1  # Target moisture percentage (0–100, in steps of 10)

# === Helper Functions ===
def read_raw12(adc_obj):
    """Read ADC value in 12-bit scale (0..4095)"""
    try:
        return adc_obj.read()  # For drivers returning 0–4095
    except:
        return adc_obj.read_u16() * 4095 // 65535  # Convert 16-bit to 12-bit

def read_raw12_avg(adc_obj, n=12, delay_ms=3):
    """Average multiple ADC readings to reduce noise"""
    s = 0
    for _ in range(n):
        s += read_raw12(adc_obj)
        utime.sleep_ms(delay_ms)
    return s // n

def raw_to_percent(raw):
    """Convert raw ADC soil reading to percentage based on calibration values"""
    if raw >= DRY_RAW12: return 0
    if raw <= WET_RAW12: return 100
    return int((DRY_RAW12 - raw) * 100 / (DRY_RAW12 - WET_RAW12))

# === Boot Splash ===
oled.fill(0)
oled.text("Smart Pot Ready", 0, 0)
oled.show()
utime.sleep_ms(400)

# === Main Loop ===
while True:
    # --- Soil Moisture Reading ---
    soil_raw = read_raw12_avg(soil_adc)
    soil_percent = raw_to_percent(soil_raw)
    soil_percent = max(0, min(100, soil_percent))

    # --- IR Remote Handling ---
    if data_rcvd:
        data_rcvd = False
        print("[IR] code=0x{:02X}".format(ir_data))

        # OK Button: Manual watering (only if NOT in setting mode)
        if ir_data == IR_RX.number_ok and not humiditySettingMode:
            motor.dc(1, 100, 0)
            oled.fill(0)
            oled.text("Manuel Watering...", 0, 20)
            oled.show()
            buzzer.duty_u16(5000)
            print("[ACTION] Manual Watering START (motor ON, buzzer ON)")
            utime.sleep_ms(2000)
            motor.dc(1, 0, 0)
            buzzer.duty_u16(0)
            print("[ACTION] Manual Watering STOP (motor OFF, buzzer OFF)")

        # * Button: Enter humidity setting mode
        if ir_data == IR_RX.number_star:
            humiditySettingMode = True
            oled.fill(0)
            oled.text("Humidity Setting", 0, 20)
            oled.text("Select 0-9 keys ", 0, 30)
            oled.text("Press'#' for", 5, 40)
            oled.text("Main Menu", 5, 50)
            oled.show()
            print("[MODE] Humidity setting mode ON")
            ir_data = 0
            utime.sleep_ms(300)
            continue

        # Number buttons & # Button in setting mode
        elif humiditySettingMode:
            picked = None
            if   ir_data == IR_RX.number_0: picked = 0
            elif ir_data == IR_RX.number_1: picked = 1
            elif ir_data == IR_RX.number_2: picked = 2
            elif ir_data == IR_RX.number_3: picked = 3
            elif ir_data == IR_RX.number_4: picked = 4
            elif ir_data == IR_RX.number_5: picked = 5
            elif ir_data == IR_RX.number_6: picked = 6
            elif ir_data == IR_RX.number_7: picked = 7
            elif ir_data == IR_RX.number_8: picked = 8
            elif ir_data == IR_RX.number_9: picked = 9
            elif ir_data == IR_RX.number_sharp:
                humiditySettingMode = False
                print("[MODE] Exit humidity setting with '#'")

            if picked is not None:
                humidityThreshold = picked
                targetSoilPercent = humidityThreshold * 10
                oled.fill(0)
                oled.text("Humidity Set=", 0, 25)
                oled.text(str(humidityThreshold), 110, 25)
                oled.show()
                print(f"[SETTING] Selected Threshold: {humidityThreshold} -> target={targetSoilPercent}%")
                utime.sleep_ms(2000)
                humiditySettingMode = False
                print("[MODE] Humidity setting mode OFF")

        ir_data = 0

    # --- Automatic Watering Control ---
    if targetSoilPercent != -1:
        if soil_percent < targetSoilPercent:
            motor.dc(1, 100, 0)
            buzzer.duty_u16(4000)
            print(f"[WATER] soil={soil_percent}% < target={targetSoilPercent}% -> Motor ON, Buzzer ON")
        else:
            motor.dc(1, 0, 0)
            buzzer.duty_u16(0)
            print(f"[WATER] soil={soil_percent}% >= target={targetSoilPercent}% -> Motor OFF, Buzzer OFF")
    else:
        motor.dc(1, 0, 0)
        buzzer.duty_u16(0)

    # --- OLED Home Screen ---
    temp = shtc3.temperature()
    hum  = shtc3.humidity()
    light_raw = read_raw12(ldr_adc)

    if (not humiditySettingMode) or (ir_data == IR_RX.number_sharp):
        oled.fill(0)
        oled.text("Good Evening" if light_raw < LIGHT_THRESHOLD_RAW12 else "Have a Nice Day", 0, 0)
        oled.text("Temp: {:.1f}C".format(temp), 0, 10)
        oled.text("Soil: {}%".format(int(soil_percent)), 0, 20)
        oled.text("Humidity Lvl:", 0, 30)
        oled.text(str(humidityThreshold) if humidityThreshold != -1 else "None", 98, 30)
        oled.text("'OK' for", 0, 40)
        oled.text("Manuel Watering", 0, 47)
        oled.text("Setting with '*'", 0, 56)
        oled.show()

    # --- Debug Output ---
    print(f"[SENS] soilRaw={soil_raw} soil%={soil_percent} temp={temp:.1f}C hum={hum:.1f}% lightRaw={light_raw} "
          f"mode={'SET' if humiditySettingMode else 'HOME'} "
          f"target={'-' if targetSoilPercent==-1 else targetSoilPercent}")

    utime.sleep_ms(300)

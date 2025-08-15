# 🌱 PicoBricks-SmartPot-MicroPython

**Description:** MicroPython-based smart plant watering system using PicoBricks ESP32. Monitors soil moisture, sets thresholds via IR remote, and controls watering automatically.

---

## 🧠 Project Overview
The **PicoBricks Smart Pot** automates plant watering using the ESP32-based PicoBricks platform and MicroPython.  
It monitors soil moisture in real time and waters plants when the moisture level drops below a set threshold.

---

## 🔧 Features
- 📡 **IR Remote** to set moisture threshold
- 💧 **Automatic watering** via relay control
- 📺 **OLED display** for real-time values
- 🔔 **Buzzer** notifications
- 🌱 **Soil moisture monitoring** with analog sensor

---

## 🧰 Hardware Requirements
- PicoBricks (ESP32)
- Soil Moisture Sensor (Analog)
- IR Receiver
- OLED Display (I2C)
- Relay Module
- Buzzer Module

---

## 📂 File Structure
```
PicoBricks-SmartPot-MicroPython/
│
├── micropython/
│   └── SmartPotNew.py
│
├── README.md
├── LICENSE
└── .gitignore
```

---

## 📝 License
This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for details.

---

## ✨ Author
Developed using [PicoBricks](https://www.picobricks.com) educational platform.

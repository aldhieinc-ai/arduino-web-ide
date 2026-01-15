# Arduino Web IDE (Single File)

A lightweight, single-file **Arduino Web IDE** built with:
- `arduino-cli`
- FastAPI
- WebSockets

Designed for **headless Linux servers (Debian-friendly)**.

---

## ✨ Features

- Device selection
- Upload `.ino` sketch
- Install libraries from `libraries.txt`
- Compile & flash from browser
- Live logs
- Mobile + desktop friendly UI
- Arduino IDE–style color scheme
- **Single Python file**

---

## 📦 Requirements

- Linux (tested on Debian)
- Python 3.10+
- `arduino-cli`
- USB access to Arduino board

---

## 🔧 Setup

### Install system dependencies
```bash
sudo apt install python3-full python3-venv arduino-cli

🐍 Python Virtual Environment
python3 -m venv ~/arduino-venv
source ~/arduino-venv/bin/activate
pip install fastapi uvicorn python-multipart

▶️ Run (Single Line)
~/arduino-venv/bin/python arduino.py

Open
http://<server-ip>:8000

📁 Libraries File Format
Servo
WiFi
Adafruit_GFX
Adafruit_SSD1306

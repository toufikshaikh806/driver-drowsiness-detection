# Driver Drowsiness Detection System 🚨

A modern, real-time driver drowsiness detection application built with Python, MediaPipe, and CustomTkinter. This system monitors a driver's eyes using a webcam and triggers visual/auditory alerts when signs of fatigue are detected, with integrated emergency notifications via Email, SMS, and WhatsApp.

## 🌟 Features

- **Real-time Monitoring**: Uses MediaPipe's Face Landmarker for precise eye tracking.
- **Dynamic Alerts**:
  - **Visual**: On-screen "ALERT! DROWSINESS DETECTED" message and green eye-tracking contours.
  - **Audio**: Buzzer sound and voice commands ("Wake up danger situation").
- **GUI Metrics**: Live display of **Eye Aspect Ratio (EAR)** and **Eye Status** (OPEN/CLOSED/IDLE).
- **Multi-Channel Emergency Notifications**: Triggered after **3 drowsiness events**:
  - **Email**: Detailed alert with driver info, vehicle reg, and location.
  - **Twilio SMS**: Instant text message to the emergency contact.
  - **Twilio WhatsApp**: Instant WhatsApp message to the emergency contact.
- **Approximate Geolocation**: Automatically fetches the driver's location via IP-based geolocation.
- **Modern UI**: Sleek, dark-themed interface built with `CustomTkinter`.

## 🛠️ Technology Stack

- **Core**: Python 3.10+
- **Computer Vision**: OpenCV, MediaPipe
- **GUI**: CustomTkinter, Pillow (PIL)
- **Audio**: Pygame (mixer), Pyttsx3 (Text-to-Speech)
- **Networking**: Requests (for IP location, model download, and Twilio/TextMeBot APIs)
- **Communication**: Twilio (SMS/WhatsApp), SMTPLib (Email), SSL

## 📋 Prerequisites

- Python 3.10+ installed.
- A working webcam.
- Internet connection (for model download, geolocation, and alerts).
- Twilio account credentials (SID, Auth Token, and Twilio Number).

## 🚀 Installation & Setup

1. **Clone the repository**:
   ```bash
   cd driver_draowsiness_detection
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Secrets**:
   Create or update `secrets.json` in the root directory:
   ```json
   {
       "GEOLOCATION_API_KEY": "your_geolocation_api_key",
       "TWILIO_ACCOUNT_SID": "your_twilio_sid",
       "TWILIO_AUTH_TOKEN": "your_twilio_auth_token",
       "TWILIO_FROM_NUMBER": "your_twilio_phone_number"
   }
   ```

4. **Configure Email**:
   Update `SENDER_EMAIL` and `SENDER_APP_PASSWORD` in `drowsy_detection.py` for Gmail SMTP.

## 🎮 How to Use

1. Run the application:
   ```bash
   python drowsy_detection.py
   ```
2. Enter the **Driver Name**, **Contact Number**, **Emergency Email**, and **Emergency WhatsApp**.
3. Click **START MONITORING**.
4. The system will track your eyes:
   - Green lines will outline your eyes on the feed.
   - EAR values will update in real-time.
   - If eyes are closed for **1.5 seconds** (30 frames), the buzzer sounds.
   - After **3 events**, emergency alerts are sent.
5. Click **STOP MONITORING** or press `q` to end the session.

## ⚙️ How it Works

- **EAR Calculation**: Calculates the Eye Aspect Ratio. If it falls below `0.25` for `1.5` seconds, it's a "Drowsy Event".
- **Thresholds**: 
  - Buzzer/Alert: 1.5 seconds of closure.
  - Emergency Messages: Triggered on the 3rd drowsiness event.
- **Geolocation**: Uses multiple fallbacks (Positionstack, Abstract API, ip-api.com) to find the driver's location.

## 📁 Project Structure & Files

- `drowsy_detection.py`: The main application script containing the GUI and detection logic.
- `secrets.json`: Stores sensitive API keys for Twilio and Geolocation.
- `last_login.json`: Automatically saves the last entered driver details for convenience.
- `requirements.txt`: Python package dependencies.
- `buzzer_sound.wav`: Auditory alert sound played during drowsiness.
- `face_landmarker.task`: MediaPipe model for facial landmark detection.
- `API Endpoints.json`: Documentation/schema for the Positionstack Geolocation API.
- `test_textmebot.py`: Utility script for testing TextMeBot WhatsApp API connection.
- `PyWhatKit_DB.txt`: Log file for PyWhatKit operations (if used).
- `output.log`: System execution logs.

## ⚠️ Disclaimer

This project is for educational and prototyping purposes. It should not be relied upon as the sole safety measure while driving. Always prioritize rest and road safety.

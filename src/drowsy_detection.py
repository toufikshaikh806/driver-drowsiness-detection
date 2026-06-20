import cv2
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from PIL import Image, ImageTk
import threading
import mediapipe as mp
from pygame import mixer
import pyttsx3
import numpy as np
import smtplib
import ssl
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import requests
import os
from twilio.rest import Client
import time

# ── Configuration ─────────────────────────────────────────────────────────────
SENDER_EMAIL        = "fusionprojects18@gmail.com"
SENDER_APP_PASSWORD = "drvu nrys pwuq jkat"
VEHICLE_REG         = "MH12AB1234"

# Twilio Configuration
TWILIO_ACCOUNT_SID = ''
TWILIO_AUTH_TOKEN  = ''
TWILIO_FROM_NUMBER = ''

# TextMeBot Configuration (Old)
TEXTMEBOT_API_KEY = "6rqWrG5MDELC"

# Geolocation Configuration
GEOLOCATION_API_KEY = "10ba60efe678b24a214d06948df74a9c"

# Configuration Files
CONFIG_FILE = "last_login.json"
SECRETS_FILE = "secrets.json"

# Geolocation State
current_lat = None
current_lon = None
current_accuracy = None
current_address = ""

def load_secrets():
    """Load API keys from secrets.json if it exists."""
    global GEOLOCATION_API_KEY, TEXTMEBOT_API_KEY, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER
    if os.path.exists(SECRETS_FILE):
        try:
            with open(SECRETS_FILE, "r") as f:
                secrets = json.load(f)
                GEOLOCATION_API_KEY = secrets.get("GEOLOCATION_API_KEY", GEOLOCATION_API_KEY)
                TEXTMEBOT_API_KEY = secrets.get("TEXTMEBOT_API_KEY", TEXTMEBOT_API_KEY)
                TWILIO_ACCOUNT_SID = secrets.get("TWILIO_ACCOUNT_SID", TWILIO_ACCOUNT_SID)
                TWILIO_AUTH_TOKEN = secrets.get("TWILIO_AUTH_TOKEN", TWILIO_AUTH_TOKEN)
                TWILIO_FROM_NUMBER = secrets.get("TWILIO_FROM_NUMBER", TWILIO_FROM_NUMBER)
                print(f"[INFO] Loaded API keys from {SECRETS_FILE}")
                
                # Validation check
                if "AC" not in TWILIO_ACCOUNT_SID or len(TWILIO_ACCOUNT_SID) < 30:
                    print("[WARN] TWILIO_ACCOUNT_SID looks invalid. Please check secrets.json")
                if not TWILIO_AUTH_TOKEN:
                     print("[INFO] Using default Twilio Auth Token. Ensure this is correct for your account.")
        except Exception as e:
            print(f"[ERROR] Could not load {SECRETS_FILE}: {e}")

# Load secrets at startup
load_secrets()

# MediaPipe Tasks model
MODEL_PATH = "face_landmarker.task"
MODEL_URL  = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"

# Global control flag for video monitoring
monitoring_active = False

# ── Appearance ───────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Attractive fonts
FONT_FAMILY = "Segoe UI"
FONT_MAIN   = (FONT_FAMILY, 14)
FONT_BOLD   = (FONT_FAMILY, 14, "bold")
FONT_HEADER = (FONT_FAMILY, 24, "bold")

def ensure_model():
    """Download the face landmarker model if it isn't present yet."""
    if not os.path.exists(MODEL_PATH):
        print("[INFO] Downloading face landmarker model (~29 MB) …")
        resp = requests.get(MODEL_URL, stream=True)
        resp.raise_for_status()
        with open(MODEL_PATH, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        print("[INFO] Model saved to", MODEL_PATH)

def _format_location(label, lat=None, lon=None, accuracy_m=None, include_map=True):
    """Build a human-readable location string with coordinates and optional map link."""
    lines = [label]
    if lat is not None and lon is not None:
        lines.append(f"Coordinates: {lat:.6f}, {lon:.6f}")
        if include_map:
            lines.append(f"Map: https://www.google.com/maps?q={lat:.6f},{lon:.6f}")
    if accuracy_m is not None and accuracy_m < 5000:
        lines.append(f"Accuracy: ±{accuracy_m:.0f} m")
    return "\n".join(lines)

def _reverse_geocode(lat, lon):
    """Convert GPS coordinates to a street-level address."""
    # Positionstack reverse geocoding
    if GEOLOCATION_API_KEY:
        try:
            resp = requests.get(
                "http://api.positionstack.com/v1/reverse",
                params={"access_key": GEOLOCATION_API_KEY, "query": f"{lat},{lon}", "limit": 1},
                timeout=10,
            )
            if resp.status_code == 200:
                data = resp.json().get("data")
                results = data if isinstance(data, list) else (data or {}).get("results", [])
                if results:
                    r = results[0]
                    label = r.get("label") or ", ".join(
                        p for p in [r.get("number"), r.get("street"), r.get("locality"),
                                    r.get("region"), r.get("country")] if p
                    )
                    if label:
                        print(f"[INFO] Street address via Positionstack: {label}")
                        return label
        except Exception as e:
            print(f"[WARN] Positionstack reverse geocoding failed: {e}")

    # OpenStreetMap Nominatim fallback (free)
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={"lat": lat, "lon": lon, "format": "json"},
            headers={"User-Agent": "driver-drowsiness-detector"},
            timeout=10,
        )
        if resp.status_code == 200:
            label = resp.json().get("display_name")
            if label:
                print(f"[INFO] Street address via OpenStreetMap: {label}")
                return label
    except Exception as e:
        print(f"[WARN] OpenStreetMap reverse geocoding failed: {e}")

    return None

def _get_windows_coordinates():
    """Get precise coordinates from Windows Location Services (GPS / Wi-Fi positioning)."""
    try:
        import asyncio
        from winsdk.windows.devices.geolocation import (
            Geolocator,
            PositionAccuracy,
            GeolocationAccessStatus,
        )

        async def _fetch():
            locator = Geolocator()
            locator.desired_accuracy = PositionAccuracy.HIGH
            access = await Geolocator.request_access_async()
            if access != GeolocationAccessStatus.ALLOWED:
                print(f"[WARN] Windows location access denied (status={access})")
                return None
            pos = await locator.get_geoposition_async()
            c = pos.coordinate
            return c.latitude, c.longitude, c.accuracy

        return asyncio.run(_fetch())
    except ImportError:
        print("[WARN] winsdk not installed — run: pip install winsdk")
        return None
    except Exception as e:
        print(f"[WARN] Windows geolocation failed: {e}")
        return None

def get_ip_location():
    """Fetch driver location if available; do not use coarse IP fallback for live alerts."""
    coords = _get_windows_coordinates()
    if not coords:
        print("[INFO] Windows location unavailable; not using IP fallback for live alerts.")
        return "Location unavailable"

    lat, lon, accuracy = coords
    label = _reverse_geocode(lat, lon)
    if not label:
        label = f"Lat {lat:.6f}, Lon {lon:.6f}"
    return _format_location(label, lat, lon, accuracy)

# The app uses automatic Windows/IP location only.
def run_initial_location_fetch():
    """Run an initial silent location fetch at startup to get a street address only (no coordinates)."""
    def _run():
        global current_address
        # Only resolve address, don't store coordinates to prevent map link generation
        coords = _get_windows_coordinates()
        if coords:
            lat, lon, accuracy = coords
            label = _reverse_geocode(lat, lon)
            if not label:
                label = f"Lat {lat:.6f}, Lon {lon:.6f}"
            current_address = label
            app.after(0, lambda: status_label.configure(text="System: Location Determined", text_color="#28a745"))
        else:
            print("[INFO] No location coordinates available.")
            current_address = "Location unavailable"
            app.after(0, lambda: status_label.configure(text="System: Location unavailable", text_color="#dc3545"))
            
    threading.Thread(target=_run, daemon=True).start()

def save_last_login(name, contact, email, emergency_sms, location, lat=None, lon=None):
    """Save the last entered driver details to a JSON file."""
    try:
        data = {
            "name": name,
            "contact": contact,
            "email": email,
            "emergency_sms": emergency_sms,
            "location": location,
            "lat": lat,
            "lon": lon
        }
        with open(CONFIG_FILE, "w") as f:
            json.dump(data, f)
        print(f"[INFO] Login details saved to {CONFIG_FILE}")
    except Exception as e:
        print(f"[ERROR] Could not save login details: {e}")

def load_last_login():
    """Load and return the last saved driver details."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            print(f"[ERROR] Could not load login details: {e}")
    return None

def send_alert_email(recipient, driver_name, reg_number, driver_number, location, count, lat=None, lon=None):
    """Send a drowsiness alert e-mail in a background thread."""
    def _send():
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            # Unique subject to prevent Gmail collapsing / threading
            subject = f"🚨 ALERT: Driver Drowsiness Detected - {driver_name} ({timestamp})"
            
            loc_details = location
            if lat is not None and lon is not None:
                loc_details += f"\nMap Link: https://www.google.com/maps?q={lat:.6f},{lon:.6f}"
                
            body = f"""\
DRIVER DROWSINESS ALERT
=======================
Timestamp : {timestamp}

VEHICLE DETAILS
---------------
Registration No. : {reg_number}
Driver Name      : {driver_name}
Driver Contact   : {driver_number}
Last Known Loc.  : {loc_details}

ALERT SUMMARY
-------------
Total drowsiness events detected this session : {count}

This is an automated message from the Driver Drowsiness Detection System.
Please check on the driver immediately.
"""
            msg = MIMEMultipart()
            msg["From"]    = SENDER_EMAIL
            msg["To"]      = recipient
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain"))

            context = ssl.create_default_context()
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
                server.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
                server.sendmail(SENDER_EMAIL, recipient, msg.as_string())

            print(f"[INFO] Alert e-mail sent to {recipient}")
            app.after(0, lambda: messagebox.showinfo(
                "E-mail Sent",
                f"Drowsiness alert sent to {recipient}"
            ))
        except Exception as e:
            print(f"[ERROR] Failed to send e-mail: {e}")
            if "authentication failed" in str(e).lower():
                print("[DEBUG] Hint: Check your SENDER_APP_PASSWORD. Ensure it is a 16-character App Password from Google.")
            app.after(0, lambda: messagebox.showerror(
                "E-mail Error",
                f"Could not send alert e-mail:\n{e}"
            ))

    threading.Thread(target=_send, daemon=True).start()

def send_sms_alert(recipient_number, driver_name, reg_number, driver_number, location, lat=None, lon=None, is_test=False):
    """Send a drowsiness alert via SMS using Twilio."""
    def _send_sms():
        try:
            if not recipient_number or not recipient_number.strip():
                print("[WARN] SMS recipient number is empty. Skipping.")
                return

            print(f"[DEBUG] Attempting to send SMS via Twilio to {recipient_number}...")
            
            client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
            
            timestamp = datetime.now().strftime("%H:%M:%S")
            if is_test:
                message_body = f"✅ Twilio SMS Connection Test Successful!\nTime: {timestamp}"
            else:
                loc_text = location.replace("\n", " | ")
                if lat is not None and lon is not None:
                    map_url = f"https://www.google.com/maps?q={lat:.6f},{lon:.6f}"
                    message_body = (
                        f"🚨 DROWSINESS ALERT 🚨\n"
                        f"Driver: {driver_name}\n"
                        f"Contact: {driver_number}\n"
                        f"Vehicle: {reg_number}\n"
                        f"Loc: {loc_text}\n"
                        f"Map: {map_url}\n"
                        f"Time: {timestamp}"
                    )
                else:
                    message_body = (
                        f"🚨 DROWSINESS ALERT 🚨\n"
                        f"Driver: {driver_name}\n"
                        f"Contact: {driver_number}\n"
                        f"Vehicle: {reg_number}\n"
                        f"Loc: {loc_text}\n"
                        f"Time: {timestamp}"
                    )

            # E.164 clean
            clean_to = "".join(c for c in recipient_number if c.isdigit() or c == '+')
            if not clean_to.startswith('+'):
                clean_to = '+' + clean_to
                
            clean_from = "".join(c for c in TWILIO_FROM_NUMBER if c.isdigit() or c == '+')
            if not clean_from.startswith('+'):
                clean_from = '+' + clean_from

            message = client.messages.create(
                body=message_body,
                from_=clean_from,
                to=clean_to
            )
            
            print(f"[INFO] SMS alert SUCCESS via Twilio. SID: {message.sid}")
            if is_test:
                app.after(0, lambda: messagebox.showinfo("Twilio Test", "SMS Test Sent Successfully!"))
                
        except Exception as e:
            print(f"[ERROR] Failed to send SMS alert via Twilio: {e}")
            if is_test:
                app.after(0, lambda: messagebox.showerror("Twilio Test Error", f"Failed to send test SMS:\n{e}"))

    threading.Thread(target=_send_sms, daemon=True).start()

# ── Main Detection Logic ──────────────────────────────────────────────────────
def update_status(text, color="white"):
    status_label.configure(text=text, text_color=color)

def validate_inputs():
    name = name_entry.get().strip()
    contact = contact_entry.get().strip()
    email = email_entry.get().strip()
    emergency_sms = emergency_num_entry.get().strip()
    
    if not name:
        messagebox.showerror("Input Error", "Please enter the driver's name.")
        return False
    if not contact:
        messagebox.showerror("Input Error", "Please enter a contact number.")
        return False
    if not email or "@" not in email or "." not in email:
        messagebox.showerror("Input Error", "Please enter a valid emergency email address.")
        return False
    if not emergency_sms:
        messagebox.showerror("Input Error", "Please enter an emergency SMS number.")
        return False
    return True

def start_capture_thread():
    global monitoring_active, current_lat, current_lon
    if not validate_inputs():
        return
    
    if monitoring_active:
        return
        
    monitoring_active = True  # Block other threads immediately
    
    # Save current inputs as last login (store resolved live location)
    save_last_login(
        name_entry.get().strip(),
        contact_entry.get().strip(),
        email_entry.get().strip(),
        emergency_num_entry.get().strip(),
        current_address,
        current_lat,
        current_lon
    )

    start_btn.configure(state="disabled")
    stop_btn.configure(state="normal")
    update_status("System: Initializing...", "#ffcc00")
    
    threading.Thread(target=start_capture, daemon=True).start()

def start_capture():
    global monitoring_active
    monitoring_active = True
    
    mixer.init()
    try:
        mixer.music.load("buzzer_sound.wav")
    except Exception as e:
        print(f"[WARN] Could not load buzzer_sound.wav: {e}")
        
    engine = pyttsx3.init()

    def eye_aspect_ratio(eye_points):
        A = np.linalg.norm(eye_points[1] - eye_points[5])
        B = np.linalg.norm(eye_points[2] - eye_points[4])
        C = np.linalg.norm(eye_points[0] - eye_points[3])
        return (A + B) / (2.0 * C)

    thresh       = 0.25
    frame_check  = 50 # 2.5 seconds at ~20 FPS
    frame_checks = 60 # Extended warning

    flag                 = 0
    drowsiness_count     = 0
    in_drowsy_event      = False
    email_sent           = False
    sms_sent             = False

    ensure_model()
    update_status("System: Loading Model...", "#ffcc00")
    fl_options = mp.tasks.vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=mp.tasks.vision.RunningMode.IMAGE,
        num_faces=1,
        min_face_detection_confidence=0.5,
        min_face_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    face_landmarker = mp.tasks.vision.FaceLandmarker.create_from_options(fl_options)

    update_status("System: Accessing Camera...", "#ffcc00")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        messagebox.showerror("Camera Error", "Could not access the webcam. Please ensure it's connected and not in use by another app.")
        start_btn.configure(state="normal")
        stop_btn.configure(state="disabled")
        update_status("System: Error", "#dc3545")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    update_status("System: Monitoring Active", "#28a745")
    LEFT_EYE_IDX  = [33,  160, 158, 133, 153, 144]
    RIGHT_EYE_IDX = [263, 387, 385, 362, 380, 373]

    def update_eye_gui(val, status, color):
        ear_label.configure(text=f"{val:.2f}")
        eye_status_label.configure(text=status, text_color=color)

    while monitoring_active:
        ret, frame = cap.read()
        if not ret:
            break

        frame     = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image  = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        result    = face_landmarker.detect(mp_image)

        if result.face_landmarks:
            for face_lm_list in result.face_landmarks:
                h, w, _ = frame.shape

                left_eye = np.array([
                    (int(face_lm_list[i].x * w),
                     int(face_lm_list[i].y * h))
                    for i in LEFT_EYE_IDX
                ])
                right_eye = np.array([
                    (int(face_lm_list[i].x * w),
                     int(face_lm_list[i].y * h))
                    for i in RIGHT_EYE_IDX
                ])

                ear = (eye_aspect_ratio(left_eye) + eye_aspect_ratio(right_eye)) / 2.0

                # Update GUI Eye Tracking Metrics
                if ear < thresh:
                    app.after(0, update_eye_gui, ear, "EYES CLOSED", "#e74c3c")
                else:
                    app.after(0, update_eye_gui, ear, "EYES OPEN", "#2ecc71")

                # Draw green tracking lines directly on the RGB frame for GUI visibility
                cv2.polylines(rgb_frame, [left_eye],  True, (0, 255, 0), 2)
                cv2.polylines(rgb_frame, [right_eye], True, (0, 255, 0), 2)

                cv2.putText(rgb_frame, f"Drowsy events: {drowsiness_count}",
                            (10, rgb_frame.shape[0] - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1)

                if ear < thresh:
                    flag += 1
                    if flag >= frame_check:
                        cv2.putText(rgb_frame, "ALERT! DROWSINESS DETECTED",
                                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                                    0.7, (255, 0, 0), 2) # Red in RGB
                        try:
                            if not mixer.music.get_busy():
                                mixer.music.play()
                        except: pass

                        if not in_drowsy_event:
                            in_drowsy_event  = True
                            drowsiness_count += 1
                            
                            recipient_email   = email_entry.get().strip()
                            recipient_sms     = emergency_num_entry.get().strip()
                            
                            if drowsiness_count >= 3:
                                loc_val = current_address or "Location unavailable"
                                print(f"[DEBUG] 3rd drowsiness event detected! Sending emergency alerts...")
                                
                                # Send Email (Only once per session to avoid spam)
                                # Note: Not including coordinates to prevent map link generation
                                if recipient_email and not email_sent:
                                    email_sent = True
                                    send_alert_email(
                                        recipient     = recipient_email,
                                        driver_name   = name_entry.get().strip(),
                                        reg_number    = VEHICLE_REG,
                                        driver_number = contact_entry.get().strip(),
                                        location      = loc_val,
                                        count         = drowsiness_count,
                                        lat           = None,
                                        lon           = None,
                                    )
                                
                                # Send SMS (Only once per session to avoid spam)
                                if recipient_sms and not sms_sent:
                                    sms_sent = True
                                    send_sms_alert(
                                        recipient_number = recipient_sms,
                                        driver_name      = name_entry.get().strip(),
                                        reg_number       = VEHICLE_REG,
                                        driver_number    = contact_entry.get().strip(),
                                        location         = loc_val,
                                        lat              = None,
                                        lon              = None,
                                    )

                    if flag >= frame_checks:
                        engine.say("Wake up danger situation")
                        engine.runAndWait()
                else:
                    if in_drowsy_event:
                        in_drowsy_event = False
                    flag = 0

        # Reuse rgb_frame for GUI update to save one conversion step
        img       = Image.fromarray(rgb_frame)
        imgtk     = ImageTk.PhotoImage(image=img)
        
        def update_frame(img_tk):
            video_label.imgtk = img_tk
            video_label.configure(image=img_tk)
        
        app.after(0, update_frame, imgtk)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    
    monitoring_active = False
    start_btn.configure(state="normal")
    stop_btn.configure(state="disabled")
    update_status("System: Ready", "white")
    
    # Reset Eye Metrics
    app.after(0, lambda: ear_label.configure(text="0.00"))
    app.after(0, lambda: eye_status_label.configure(text="IDLE", text_color="#f1c40f"))

# ── GUI Setup ─────────────────────────────────────────────────────────────────
app = ctk.CTk()
app.title("Driver Drowsiness Detection System")
app.geometry("900x650")

# Create main container
main_container = ctk.CTkFrame(app)
main_container.pack(fill="both", expand=True, padx=20, pady=20)

# Left Column: Inputs
input_frame = ctk.CTkFrame(main_container, width=320)
input_frame.pack(side="left", fill="y", padx=10, pady=10)

ctk.CTkLabel(input_frame, text="System Setup", font=FONT_HEADER).pack(pady=(20, 30))

# Name Entry
ctk.CTkLabel(input_frame, text="Driver Name", font=FONT_BOLD).pack(anchor="w", padx=25)
name_entry = ctk.CTkEntry(input_frame, width=270, height=35, font=FONT_MAIN, placeholder_text="e.g. John Doe")
name_entry.pack(padx=20, pady=(5, 20))

# Contact Entry
ctk.CTkLabel(input_frame, text="Contact Number", font=FONT_BOLD).pack(anchor="w", padx=25)
contact_entry = ctk.CTkEntry(input_frame, width=270, height=35, font=FONT_MAIN, placeholder_text="e.g. +1 234 567 890")
contact_entry.pack(padx=20, pady=(5, 20))

# Emergency Email Entry
ctk.CTkLabel(input_frame, text="Emergency Email", font=FONT_BOLD).pack(anchor="w", padx=25)
email_entry = ctk.CTkEntry(input_frame, width=270, height=35, font=FONT_MAIN, placeholder_text="e.g. alert@example.com")
email_entry.pack(padx=20, pady=(5, 15))

# Emergency SMS Number Entry
ctk.CTkLabel(input_frame, text="Emergency Number (SMS)", font=FONT_BOLD).pack(anchor="w", padx=25)
emergency_num_entry = ctk.CTkEntry(input_frame, width=270, height=35, font=FONT_MAIN, placeholder_text="e.g. +919876543210")
emergency_num_entry.pack(padx=20, pady=(5, 20))

# Note: location input UI removed. App uses live geolocation (current_address).

# Start Button
start_btn = ctk.CTkButton(input_frame, text="START MONITORING", height=55, font=FONT_BOLD,
                         fg_color="#28a745", hover_color="#218838",
                         command=start_capture_thread)
start_btn.pack(padx=20, pady=10, fill="x")

# Stop Button
def stop_monitoring():
    global monitoring_active
    monitoring_active = False
    update_status("System: Stopping...", "#dc3545")
    print("[INFO] Monitoring stop requested.")

stop_btn = ctk.CTkButton(input_frame, text="STOP MONITORING", height=55, font=FONT_BOLD,
                        fg_color="#dc3545", hover_color="#c82333",
                        state="disabled",
                        command=stop_monitoring)
stop_btn.pack(padx=20, pady=10, fill="x")

# --- System Tests ---
test_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
test_frame.pack(padx=20, pady=10, fill="x")

def test_email():
    recipient = email_entry.get().strip()
    if not recipient or "@" not in recipient:
        messagebox.showerror("Test Error", "Please enter a valid Emergency Email first.")
        return
    send_alert_email(
        recipient     = recipient,
        driver_name   = name_entry.get().strip() or "Test Driver",
        reg_number    = VEHICLE_REG,
        driver_number = contact_entry.get().strip() or "N/A",
        location      = current_address or "Test Location",
        count         = 1,
        lat           = None,
        lon           = None
    )

def test_sms():
    num = emergency_num_entry.get().strip()
    if not num:
        messagebox.showerror("Test Error", "Please enter an Emergency Number (SMS) first.")
        return
    send_sms_alert(
        recipient_number = num,
        driver_name      = name_entry.get().strip() or "Test Driver",
        reg_number       = VEHICLE_REG,
        driver_number    = contact_entry.get().strip() or "N/A",
        location         = current_address or "Test Location",
        lat              = None,
        lon              = None,
        is_test          = True
    )

test_email_btn = ctk.CTkButton(test_frame, text="Test Email", height=35, font=FONT_BOLD,
                              fg_color="#3498db", hover_color="#2980b9",
                              command=test_email)
test_email_btn.pack(side="left", expand=True, padx=(0, 5), fill="x")

test_sms_btn = ctk.CTkButton(test_frame, text="Test SMS", height=35, font=FONT_BOLD,
                            fg_color="#2ecc71", hover_color="#27ae60",
                            command=test_sms)
test_sms_btn.pack(side="left", expand=True, padx=(5, 0), fill="x")

# Status Label
status_label = ctk.CTkLabel(input_frame, text="System: Ready", font=FONT_MAIN)
status_label.pack(side="bottom", pady=20)

# Do not auto-fill the driver form on startup.
# last_login = load_last_login()
# if last_login:
#     name_entry.insert(0, last_login.get("name", ""))
#     contact_entry.insert(0, last_login.get("contact", ""))
#     email_entry.insert(0, last_login.get("email", ""))
#     emergency_num_entry.insert(0, last_login.get("emergency_sms", ""))
#     print("[INFO] Restored last login details (location ignored).")

# Right Column: Video Feed
video_frame = ctk.CTkFrame(main_container)
video_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

ctk.CTkLabel(video_frame, text="Live Monitoring Feed", font=FONT_HEADER).pack(pady=(20, 10))

# Metrics Frame for Eye Tracking
metrics_frame = ctk.CTkFrame(video_frame, height=80)
metrics_frame.pack(fill="x", padx=10, pady=5)

# EAR Metric
ear_container = ctk.CTkFrame(metrics_frame, fg_color="transparent")
ear_container.pack(side="left", expand=True, fill="both")
ctk.CTkLabel(ear_container, text="Eye Aspect Ratio (EAR)", font=FONT_BOLD).pack(pady=(5, 0))
ear_label = ctk.CTkLabel(ear_container, text="0.00", font=(FONT_FAMILY, 24, "bold"), text_color="#3498db")
ear_label.pack(pady=(0, 5))

# Eye Status Metric
status_container = ctk.CTkFrame(metrics_frame, fg_color="transparent")
status_container.pack(side="left", expand=True, fill="both")
ctk.CTkLabel(status_container, text="Eye Status", font=FONT_BOLD).pack(pady=(5, 0))
eye_status_label = ctk.CTkLabel(status_container, text="DETECTING...", font=(FONT_FAMILY, 20, "bold"), text_color="#f1c40f")
eye_status_label.pack(pady=(0, 5))

# Using a standard tkinter Label for smoother video rendering within the CTkFrame
video_label = tk.Label(video_frame, bg="#2b2b2b")
video_label.pack(fill="both", expand=True, padx=10, pady=10)

def on_closing():
    global monitoring_active
    monitoring_active = False
    app.destroy()

# Initial background location resolve
run_initial_location_fetch()

app.protocol("WM_DELETE_WINDOW", on_closing)
app.mainloop()

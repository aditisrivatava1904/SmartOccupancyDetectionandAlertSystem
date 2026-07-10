"""
config.py
---------
Centralized configuration for the Smart Occupancy Detection and Alert System.

IMPORTANT (Gmail App Password setup):
1. Enable 2-Step Verification on the sending Gmail account.
2. Go to https://myaccount.google.com/apppasswords and generate a 16-character
   App Password (choose "Mail" as the app).
3. Do NOT hardcode the password here. Instead, set it as an environment
   variable before starting the app:

   Windows (PowerShell):
       $env:GMAIL_APP_PASSWORD="xxxx xxxx xxxx xxxx"
       $env:GMAIL_SENDER="youraddress@gmail.com"
       $env:GMAIL_RECEIVER="alertreceiver@gmail.com"

   macOS/Linux:
       export GMAIL_APP_PASSWORD="xxxx xxxx xxxx xxxx"
       export GMAIL_SENDER="youraddress@gmail.com"
       export GMAIL_RECEIVER="alertreceiver@gmail.com"

   Alternatively, create a ".env" file (see .env.example) and load it with
   python-dotenv (already wired up below if the package is installed).
"""

import os

# --- Try to load a local .env file if python-dotenv is available ---
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # .env support is optional; env vars can be set manually instead


# ---------------------------------------------------------------------------
# Video / Detection settings
# ---------------------------------------------------------------------------

# 0 = default webcam. Replace with a file path (e.g. "sample_video.mp4")
# or an RTSP/HTTP camera URL for a recorded/live IP feed.
VIDEO_SOURCE = os.getenv("VIDEO_SOURCE", 0)
try:
    VIDEO_SOURCE = int(VIDEO_SOURCE)  # allows "0" from env vars to become int 0
except (ValueError, TypeError):
    pass  # keep as string path/URL

# YOLO model weights. yolov8n.pt is small/fast and good enough for person
# detection; swap for yolov8s.pt / yolov8m.pt for higher accuracy.
MODEL_WEIGHTS = os.getenv("MODEL_WEIGHTS", "yolov8n.pt")

# COCO class id 0 = "person"
PERSON_CLASS_ID = 0

# Minimum confidence for a detection to be counted
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.5"))

# Occupancy threshold: alert fires when count EXCEEDS this number
OCCUPANCY_THRESHOLD = int(os.getenv("OCCUPANCY_THRESHOLD", "4"))

# JPEG quality for MJPEG streaming (1-100)
JPEG_QUALITY = int(os.getenv("JPEG_QUALITY", "80"))


# ---------------------------------------------------------------------------
# Email alert settings
# ---------------------------------------------------------------------------

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

GMAIL_SENDER = os.getenv("GMAIL_SENDER", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
GMAIL_RECEIVER = os.getenv("GMAIL_RECEIVER", "")

# Cooldown (seconds) before another alert can be sent for a NEW violation
# episode. Combined with the "duplicate alert" state machine in
# email_alert.py, this stops repeated emails while the same violation
# is ongoing frame after frame.
ALERT_COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN_SECONDS", "60"))

# Log file for sent alerts
ALERT_LOG_FILE = os.path.join("logs", "alert_log.csv")

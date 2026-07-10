# Smart Occupancy Detection and Alert System

Real-time person counting from a live/recorded video feed using YOLO, served
through Flask, with automated Gmail alerts when occupancy exceeds 4 people.

## Project Structure

```
occupancy_project/
├── app.py              # Flask backend: video feed + status API + capture thread
├── detection.py         # YOLO person detector wrapper
├── email_alert.py       # Gmail SMTP alerting with duplicate-alert suppression
├── config.py             # All settings (env-var driven)
├── requirements.txt
├── .env.example          # Copy to .env and fill in your credentials
├── templates/
│   └── index.html        # Frontend page
├── static/
│   ├── style.css
│   └── script.js          # Polls /occupancy_status every second
└── logs/
    └── alert_log.csv      # Auto-created log of every alert sent
```

## 1. Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

The first run of `app.py` will auto-download `yolov8n.pt` (~6 MB) via the
`ultralytics` package.

## 2. Configure Gmail App Password

1. Enable 2-Step Verification on the Gmail account you'll send from.
2. Generate an App Password: https://myaccount.google.com/apppasswords
3. Copy `.env.example` to `.env` and fill in:
   ```
   GMAIL_SENDER=youraddress@gmail.com
   GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
   GMAIL_RECEIVER=alertreceiver@gmail.com
   ```

To use a recorded video instead of a webcam, set in `.env`:
```
VIDEO_SOURCE=sample_video.mp4
```

## 3. Run

```bash
python app.py
```

Then open **http://localhost:5000** in a browser. You'll see:
- The live annotated video feed (bounding boxes + running count)
- A real-time occupancy counter card
- An alert status badge that turns red when count > 4

## 4. How duplicate-alert prevention works

`email_alert.py` uses a small state machine:
- The first frame where `count > 4` fires **one** email and sets `alert_active = True`.
- While the count stays above 4, no further emails are sent.
- Once the count drops back to ≤ 4, the system re-arms (`alert_active = False`)
  so the *next* violation triggers a new email.
- A configurable `ALERT_COOLDOWN_SECONDS` (default 60s) is layered on top as
  a safety net against rapid flickering around the threshold.

Every sent alert is appended to `logs/alert_log.csv` (timestamp, count, threshold).

## 5. Customizing

| Setting | File | Purpose |
|---|---|---|
| `OCCUPANCY_THRESHOLD` | `.env` / `config.py` | People count that triggers an alert (assignment fixes this at 4) |
| `CONFIDENCE_THRESHOLD` | `.env` / `config.py` | Minimum YOLO confidence to count a detection |
| `MODEL_WEIGHTS` | `.env` / `config.py` | Swap `yolov8n.pt` for `yolov8s.pt`/`yolov8m.pt` for higher accuracy |
| `VIDEO_SOURCE` | `.env` / `config.py` | `0` for webcam, or a file path / RTSP URL |

## 6. Demo checklist (for submission)

1. Start `app.py`, open the browser page, show live detection + count updating.
2. Walk into frame with 5+ people (or point the camera at a recorded clip with
   5+ people) to cross the threshold.
3. Show the alert badge turning red on the page.
4. Show the received email in the inbox (subject, count, timestamp).
5. Show that staying above 4 people does **not** send a second email, and that
   dropping below 4 then exceeding it again **does** send a new one.
6. Show `logs/alert_log.csv` as an audit trail of alerts sent.

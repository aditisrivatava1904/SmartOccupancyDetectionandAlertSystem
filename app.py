"""
app.py
------
Flask backend for the Smart Occupancy Detection and Alert System.

Endpoints:
    GET /                -> renders the frontend (index.html)
    GET /video_feed       -> MJPEG stream of the annotated live video
    GET /occupancy_status -> JSON with current people count + alert state
"""

import threading
import time

import cv2
from flask import Flask, Response, jsonify, render_template

import config
from detection import PersonDetector
from email_alert import AlertManager

app = Flask(__name__)

detector = PersonDetector()
alert_manager = AlertManager()

# Shared state between the capture thread and the Flask routes.
# A lock protects it since Flask can serve requests concurrently.
state_lock = threading.Lock()
shared_state = {
    "frame": None,          # latest annotated JPEG bytes
    "person_count": 0,
    "alert_active": False,
    "last_alert_sent": False,
    "last_updated": None,
}


def capture_loop():
    """
    Runs in a background thread: continuously reads frames from the video
    source, runs detection, updates the shared state, and evaluates the
    alert logic. Decoupling this from the Flask request/response cycle
    means multiple browser tabs can watch the same feed without each one
    triggering its own detection pass.
    """
    cap = cv2.VideoCapture(config.VIDEO_SOURCE)

    if not cap.isOpened():
        print(f"[app] ERROR: could not open video source {config.VIDEO_SOURCE!r}")
        return

    while True:
        success, frame = cap.read()
        if not success:
            print("[app] Video stream ended or frame grab failed. Retrying...")
            time.sleep(1)
            continue

        annotated_frame, person_count = detector.detect(frame)
        alert_result = alert_manager.evaluate(person_count)

        ok, buffer = cv2.imencode(
            ".jpg",
            annotated_frame,
            [int(cv2.IMWRITE_JPEG_QUALITY), config.JPEG_QUALITY],
        )
        if not ok:
            continue

        with state_lock:
            shared_state["frame"] = buffer.tobytes()
            shared_state["person_count"] = person_count
            shared_state["alert_active"] = alert_result["alert_active"]
            shared_state["last_alert_sent"] = alert_result["alert_sent"]
            shared_state["last_updated"] = time.strftime("%Y-%m-%d %H:%M:%S")

        # Small sleep avoids pegging a CPU core at 100% on fast sources.
        time.sleep(0.01)


def mjpeg_generator():
    """Yields multipart JPEG frames for the browser's <img> tag to consume."""
    while True:
        with state_lock:
            frame_bytes = shared_state["frame"]
        if frame_bytes is None:
            time.sleep(0.05)
            continue
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )
        time.sleep(0.03)  # ~30 fps cap on the streamed output


@app.route("/")
def index():
    return render_template("index.html", threshold=config.OCCUPANCY_THRESHOLD)


@app.route("/video_feed")
def video_feed():
    return Response(
        mjpeg_generator(), mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/occupancy_status")
def occupancy_status():
    with state_lock:
        return jsonify(
            {
                "person_count": shared_state["person_count"],
                "threshold": config.OCCUPANCY_THRESHOLD,
                "alert_active": shared_state["alert_active"],
                "last_updated": shared_state["last_updated"],
            }
        )


if __name__ == "__main__":
    capture_thread = threading.Thread(target=capture_loop, daemon=True)
    capture_thread.start()

    # threaded=True lets Flask handle /video_feed and /occupancy_status
    # requests concurrently.
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)

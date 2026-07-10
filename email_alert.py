"""
email_alert.py
--------------
Sends occupancy-violation alert emails via Gmail (SMTP + App Password),
reusing the same pattern as the earlier Gmail Automation module.

Duplicate-alert prevention:
    A single ongoing violation (count > threshold, frame after frame)
    must trigger only ONE email, not one per frame. This is done with a
    simple state machine:

        - alert_active = False initially
        - when count > threshold AND alert_active is False:
              send email, set alert_active = True
        - while count stays > threshold:
              do nothing (already alerted)
        - when count drops back to <= threshold:
              alert_active = False  (armed again for the next violation)

    A cooldown timer is layered on top as a safety net in case the count
    flickers rapidly around the threshold.
"""

import csv
import os
import smtplib
import ssl
import time
from datetime import datetime
from email.mime.text import MIMEText

import config


class AlertManager:
    def __init__(self):
        self.alert_active = False
        self.last_alert_time = 0.0
        self._ensure_log_file()

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def evaluate(self, person_count: int):
        """
        Call this once per processed frame with the current person count.
        Handles the alert/reset state machine and sends email when needed.

        Returns:
            dict with keys: alert_sent (bool), alert_active (bool)
        """
        threshold = config.OCCUPANCY_THRESHOLD
        alert_sent = False

        if person_count > threshold:
            now = time.time()
            cooldown_ok = (now - self.last_alert_time) >= config.ALERT_COOLDOWN_SECONDS

            if not self.alert_active and cooldown_ok:
                success = self._send_email(person_count)
                if success:
                    self.alert_active = True
                    self.last_alert_time = now
                    alert_sent = True
        else:
            # Occupancy back to normal -> re-arm for the next violation
            self.alert_active = False

        return {"alert_sent": alert_sent, "alert_active": self.alert_active}

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #
    def _send_email(self, person_count: int) -> bool:
        if not (config.GMAIL_SENDER and config.GMAIL_APP_PASSWORD and config.GMAIL_RECEIVER):
            print(
                "[email_alert] Missing GMAIL_SENDER / GMAIL_APP_PASSWORD / "
                "GMAIL_RECEIVER environment variables. Skipping email send."
            )
            return False

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        subject = "⚠️ Occupancy Alert: Threshold Exceeded"
        body = (
            f"Occupancy threshold exceeded.\n\n"
            f"Detected people count : {person_count}\n"
            f"Threshold             : {config.OCCUPANCY_THRESHOLD}\n"
            f"Timestamp             : {timestamp}\n\n"
            f"This is an automated alert from the Smart Occupancy "
            f"Detection and Alert System."
        )

        message = MIMEText(body)
        message["Subject"] = subject
        message["From"] = config.GMAIL_SENDER
        message["To"] = config.GMAIL_RECEIVER

        try:
            context = ssl.create_default_context()
            with smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT) as server:
                server.starttls(context=context)
                server.login(config.GMAIL_SENDER, config.GMAIL_APP_PASSWORD)
                server.sendmail(
                    config.GMAIL_SENDER, config.GMAIL_RECEIVER, message.as_string()
                )
            print(f"[email_alert] Alert email sent ({person_count} people, {timestamp}).")
            self._log_alert(person_count, timestamp)
            return True
        except Exception as exc:
            print(f"[email_alert] Failed to send alert email: {exc}")
            return False

    def _ensure_log_file(self):
        os.makedirs(os.path.dirname(config.ALERT_LOG_FILE), exist_ok=True)
        if not os.path.exists(config.ALERT_LOG_FILE):
            with open(config.ALERT_LOG_FILE, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "person_count", "threshold"])

    def _log_alert(self, person_count: int, timestamp: str):
        with open(config.ALERT_LOG_FILE, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([timestamp, person_count, config.OCCUPANCY_THRESHOLD])

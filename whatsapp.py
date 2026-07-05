"""
whatsapp.py
עטיפה לשליחת הודעות דרך Meta WhatsApp Cloud API.
"""

import os
import requests

WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.environ.get("PHONE_NUMBER_ID")
GRAPH_VERSION = os.environ.get("GRAPH_VERSION", "v20.0")

BASE_URL = f"https://graph.facebook.com/{GRAPH_VERSION}/{PHONE_NUMBER_ID}"


def _headers():
    return {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }


def _post(payload):
    url = f"{BASE_URL}/messages"
    resp = requests.post(url, headers=_headers(), json=payload, timeout=20)
    if resp.status_code >= 300:
        print("WhatsApp API error:", resp.status_code, resp.text)
    return resp


def send_text(to, body):
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": body},
    }
    return _post(payload)


def send_buttons(to, body_text, buttons):
    """
    buttons: list of tuples (id, title) - max 3, title max 20 characters
    """
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": body_text},
            "action": {
                "buttons": [
                    {"type": "reply", "reply": {"id": bid, "title": title[:20]}}
                    for bid, title in buttons
                ]
            },
        },
    }
    return _post(payload)


def send_list(to, body_text, button_text, rows, section_title="אפשרויות"):
    """
    rows: list of tuples (id, title, description) - max 10 total, title max 24 chars
    """
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": body_text},
            "action": {
                "button": button_text,
                "sections": [
                    {
                        "title": section_title,
                        "rows": [
                            {
                                "id": rid,
                                "title": title[:24],
                                "description": (desc or "")[:72],
                            }
                            for rid, title, desc in rows
                        ],
                    }
                ],
            },
        },
    }
    return _post(payload)


def upload_media(file_path, mime_type):
    url = f"{BASE_URL}/media"
    with open(file_path, "rb") as f:
        files = {"file": (os.path.basename(file_path), f, mime_type)}
        data = {"messaging_product": "whatsapp"}
        headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}"}
        resp = requests.post(url, headers=headers, files=files, data=data, timeout=60)
    if resp.status_code >= 300:
        print("Media upload error:", resp.status_code, resp.text)
        return None
    return resp.json().get("id")


def send_document(to, media_id, filename, caption=None):
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "document",
        "document": {"id": media_id, "filename": filename},
    }
    if caption:
        payload["document"]["caption"] = caption
    return _post(payload)

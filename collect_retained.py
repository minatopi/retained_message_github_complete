import json
import os
import ssl
import time
from pathlib import Path
import paho.mqtt.client as mqtt

BROKER = os.getenv("MQTT_HOST", "broker.hivemq.com")
PORT = int(os.getenv("MQTT_PORT", "8883"))
PREFIX = os.getenv("MQTT_TOPIC_PREFIX", "retained-chat-v1")
DATA_FILE = Path("data.json")
WAIT_SECONDS = int(os.getenv("COLLECT_WAIT_SECONDS", "12"))

received = {}
connected = False

def on_connect(client, userdata, flags, reason_code, properties=None):
    global connected
    connected = (int(reason_code) == 0)
    if connected:
        client.subscribe(f"{PREFIX}/#")

def on_message(client, userdata, msg):
    # 空 payload の retained tombstone は回収対象外
    if not msg.payload:
        return
    try:
        value = json.loads(msg.payload.decode("utf-8"))
    except Exception:
        return
    parts = msg.topic.split("/")
    if len(parts) < 4 or parts[0] != PREFIX:
        return
    room = parts[1]
    kind = parts[2]
    if kind not in ("messages", "accounts"):
        return
    received[msg.topic] = (room, kind, value)

def main():
    data = {"version": 1, "updatedAt": None, "rooms": {}}
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            print("Existing data.json is invalid; starting a fresh document.")
    data.setdefault("rooms", {})

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"github-collector-{int(time.time())}")
    client.on_connect = on_connect
    client.on_message = on_message
    client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
    client.connect(BROKER, PORT, 60)
    client.loop_start()
    time.sleep(WAIT_SECONDS)

    collected = 0
    for topic, (room, kind, value) in received.items():
        room_data = data["rooms"].setdefault(room, {"messages": [], "accounts": []})
        if kind == "messages":
            messages = room_data.setdefault("messages", [])
            if not any(x.get("id") == value.get("id") for x in messages):
                messages.append(value)
                messages.sort(key=lambda x: x.get("time", 0))
                room_data["messages"] = messages[-100:]
        elif kind == "accounts":
            accounts = room_data.setdefault("accounts", [])
            account_id = value.get("id")
            accounts[:] = [x for x in accounts if x.get("id") != account_id]
            accounts.append(value)
        # GitHubへの書き込みを確認した後に消す設計にするため、
        # ここでは削除予定トピックを記録するだけ。
        collected += 1

    data["updatedAt"] = int(time.time() * 1000)
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # GitHub Actions の後続ステップで commit 成功後に実行する
    Path("retained-topics.txt").write_text("\n".join(received.keys()) + ("\n" if received else ""), encoding="utf-8")
    print(f"Collected {collected} retained records.")

    client.loop_stop()
    client.disconnect()

if __name__ == "__main__":
    main()

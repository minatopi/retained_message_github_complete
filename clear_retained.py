import os
from pathlib import Path
import paho.mqtt.client as mqtt

BROKER=os.getenv("MQTT_HOST","broker.hivemq.com")
PORT=int(os.getenv("MQTT_PORT","8883"))
topics=[x.strip() for x in Path("retained-topics.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
if not topics:
    print("No retained topics to clear.")
    raise SystemExit(0)

client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="github-cleaner")
client.tls_set()
client.connect(BROKER,PORT,60)
client.loop_start()
for topic in topics:
    client.publish(topic,b"",qos=1,retain=True)
client.loop_stop()
client.disconnect()
print(f"Cleared {len(topics)} retained topics.")

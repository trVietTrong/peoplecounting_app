import requests
from requests.auth import HTTPDigestAuth
import xml.etree.ElementTree as ET

def connect_alert_stream(ip, username, password, port=80):
    url = f"http://{ip}:{port}/ISAPI/Event/notification/alertStream"
    auth = HTTPDigestAuth(username, password)

    print(f"[INFO] Kết nối tới camera {ip} ...")

    buffer = ""
    try:
        with requests.get(url, auth=auth, stream=True, timeout=60) as r:
            if r.status_code != 200:
                print(f"[ERROR] Kết nối thất bại ({r.status_code})")
                return
            for chunk in r.iter_content(chunk_size=None):
                if chunk:
                    buffer += chunk.decode("utf-8", errors="ignore")
                    # kiểm tra xem đã có XML nguyên khối chưa
                    if "</EventNotificationAlert>" in buffer:
                        xml_block, buffer = buffer.split("</EventNotificationAlert>", 1)
                        xml_block += "</EventNotificationAlert>"
                        try:
                            root = ET.fromstring(xml_block)
                            event_type = root.findtext("eventType")
                            date_time = root.findtext("dateTime")
                            channel = root.findtext("channelID")
                            entered = root.findtext(".//entered")
                            exited = root.findtext(".//exited")
                            print({
                                "event_type": event_type,
                                "date_time": date_time,
                                "channel": channel,
                                "entered": int(entered) if entered else None,
                                "exited": int(exited) if exited else None,
                            })
                        except Exception as e:
                            print("[WARN] Lỗi parse XML:", e)
                            buffer = ""
    except Exception as e:
        print("[ERROR] Lỗi kết nối:", e)


if __name__ == "__main__":
    connect_alert_stream(
        ip="192.168.20.136",
        username="admin",
        password="Futech@2025",
        port=80
    )

# app/xml_parser.py
import xml.etree.ElementTree as ET
NS = {"ns": "http://www.isapi.org/ver20/XMLSchema"}

def parse_event(xml_data: str):
    root = ET.fromstring(xml_data)
    ip = root.findtext("ns:ipAddress", namespaces=NS)
    port_text = root.findtext("ns:portNo", namespaces=NS)
    port = int(port_text) if port_text else 80
    channel_id_text = root.findtext("ns:channelID", namespaces=NS)
    channel_id = int(channel_id_text) if channel_id_text else 1
    channel_name = root.findtext("ns:channelName", namespaces=NS)

    event_state = root.findtext("ns:eventState", namespaces=NS)
    pc = root.find("ns:peopleCounting", namespaces=NS)
    if pc is None:
        return None
    method = pc.findtext("ns:statisticalMethods", namespaces=NS)
    if method != "realTime":
        return None
    event_time = pc.find("ns:RealTime/ns:time", namespaces=NS).text
    enter_text = pc.findtext("ns:enter", namespaces=NS) or "0"
    exit_text = pc.findtext("ns:exit", namespaces=NS) or "0"
    enter = int(enter_text)
    exit_ = int(exit_text)
    pass_count = enter + exit_
    return {
        "ip": ip,
        "port": port,
        "channel_id": channel_id,
        "channel_name": channel_name,
        "event_state": event_state,
        "event_time": event_time,
        "enter": enter,
        "exit": exit_,
        "pass_count": pass_count,
    }

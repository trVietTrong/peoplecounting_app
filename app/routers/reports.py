# app/routers/reports.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models
import requests
from requests.auth import HTTPDigestAuth
import xml.etree.ElementTree as ET

router = APIRouter(prefix="/reports", tags=["reports"])

# helper: parse XML trả về (nếu có các <matchElement>)
def parse_counting_xml(xml_text):
    ns = {"ns": "http://www.hikvision.com/ver20/XMLSchema"}
    try:
        root = ET.fromstring(xml_text)
    except Exception:
        return []  # không parse được
    elems = root.findall(".//ns:matchElement", ns)
    if not elems:
        elems = root.findall(".//matchElement")
    rows = []
    for e in elems:
        def get(path):
            # thử namespace rồi fallback
            node = e.find(path, ns)
            if node is None:
                node = e.find(path.replace("ns:", ""))
            return node.text if node is not None else None

        start = get("ns:timeSpan/ns:startTime")
        end = get("ns:timeSpan/ns:endTime")
        enter = get("ns:enterCount") or get("enterCount")
        exit_ = get("ns:exitCount") or get("exitCount")
        # convert số nếu có thể
        try:
            enter_v = int(enter) if enter is not None else None
        except:
            enter_v = enter
        try:
            exit_v = int(exit_) if exit_ is not None else None
        except:
            exit_v = exit_
        rows.append({"start": start, "end": end, "enter": enter_v, "exit": exit_v})
    return rows


@router.get("/{report_type}/{device_id}")
def get_report(
    device_id: int,
    report_type: str,
    start: str = Query(..., description="ISO time: YYYY-MM-DDTHH:MM:SS"),
    end: str = Query(..., description="ISO time: YYYY-MM-DDTHH:MM:SS"),
    db: Session = Depends(get_db)
):
    """
    report_type: daily | weekly | monthly | annual (or yearly)
    """
    # chấp nhận cả "annual" và "yearly"
    if report_type not in ["daily", "weekly", "monthly", "annual", "yearly"]:
        raise HTTPException(status_code=400, detail="Invalid report_type")

    # chuẩn hóa report_type cho camera nếu cần (một số firmware dùng 'yearly')
    send_report_type = "yearly" if report_type in ["annual", "yearly"] else report_type

    start = start.strip()
    end = end.strip()

    device = db.query(models.Device).filter(models.Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    ip = device.device_ip
    channel = getattr(device, "channel_id", 1) or 1

    # danh sách endpoint thử (ưu tiên endpoint bạn đã dùng thành công)
    endpoints = [
        # endpoint channel-specific (the one bạn có code thành công)
        (f"http://{ip}/ISAPI/System/Video/inputs/channels/{channel}/counting/search",
         """<?xml version="1.0" encoding="UTF-8"?>
<CountingStatisticsDescription>
    <statisticType>all</statisticType>
    <reportType>{rt}</reportType>
    <timeSpanList>
        <timeSpan>
            <startTime>{start}</startTime>
            <endTime>{end}</endTime>
        </timeSpan>
    </timeSpanList>
    <child>false</child>
    <regionID/>
</CountingStatisticsDescription>
"""),
        # other common ISAPI endpoints (fallbacks)
        (f"http://{ip}/ISAPI/Statistics/Counting/Query",
         """<?xml version="1.0" encoding="UTF-8"?>
<CountingStatisticsDescription>
  <reportType>{rt}</reportType>
  <timeSpanList>
    <timeSpan>
      <startTime>{start}</startTime>
      <endTime>{end}</endTime>
    </timeSpan>
  </timeSpanList>
</CountingStatisticsDescription>
"""),
        (f"http://{ip}/ISAPI/PeopleCounting/CountingData/Query",
         """<?xml version="1.0" encoding="UTF-8"?>
<CountingStatisticsDescription>
  <reportType>{rt}</reportType>
  <timeSpanList>
    <timeSpan>
      <startTime>{start}</startTime>
      <endTime>{end}</endTime>
    </timeSpan>
  </timeSpanList>
</CountingStatisticsDescription>
"""),
    ]

    auth = HTTPDigestAuth(device.username, device.password)

    last_error = []
    resp = None
    used_url = None

    for url, template in endpoints:
        body = template.format(rt=send_report_type, start=start, end=end)
        try:
            r = requests.post(url, headers={"Content-Type": "application/xml"},
                              data=body, auth=auth, timeout=10)
        except requests.exceptions.RequestException as e:
            last_error.append({"url": url, "error": str(e)})
            continue

        # nếu server trả 200 -> success
        if r.status_code == 200:
            resp = r
            used_url = url
            break
        else:
            # lưu lỗi để báo lại cho người dùng
            last_error.append({"url": url, "status": r.status_code, "text": r.text})

    if resp is None:
        # toàn bộ endpoints đều thất bại
        raise HTTPException(status_code=502, detail={"message": "All endpoints failed", "errors": last_error})

    # parse xml (nếu có cấu trúc matchElement)
    parsed = parse_counting_xml(resp.text)

    return {
        "device_id": device_id,
        "device_ip": ip,
        "used_url": used_url,
        "report_type_sent": send_report_type,
        "start": start,
        "end": end,
        #"report_xml": resp.text,
        "parsed": parsed
    }

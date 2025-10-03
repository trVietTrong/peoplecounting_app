# app/routers/hikvision.py
from fastapi import APIRouter, Request, Depends
from sqlalchemy.orm import Session
from ..xml_parser import parse_event
from .. import crud
from ..database import get_db

router = APIRouter()

@router.post("/hikvision")
async def hikvision_event(request: Request, db: Session = Depends(get_db)):
    body = await request.body()
    xml_data = body.decode("utf-8", errors="ignore")

    print("\n===== 📡 Nhận sự kiện từ camera =====")
    print(xml_data)
    print("=====================================\n")

    parsed = parse_event(xml_data)
    if not parsed:
        return {"status": "ignored", "reason": "not realtime or invalid"}

    device_id = crud.get_device_id(db, parsed["ip"], parsed["channel_id"])
    if not device_id:
        device_id = crud.create_device(
            db=db,
            ip=parsed["ip"],
            port=parsed["port"],
            channel_id=parsed["channel_id"],
            channel_name=parsed["channel_name"]
        )
        print(f"➕ Thiết bị mới được thêm vào DB: {parsed['ip']} (channel {parsed['channel_id']}, name {parsed['channel_name']})")

    crud.insert_event(
        db=db,
        device_id=device_id,
        channel_id=parsed["channel_id"],
        event_time=parsed["event_time"],
        event_state=parsed["event_state"],
        enter=parsed["enter"],
        exit_=parsed["exit"],
        pass_count=parsed["pass_count"],
        xml_data=xml_data,
    )

    return {"status": "ok", "device_id": device_id, "enter": parsed["enter"], "exit": parsed["exit"]}

# app/crud.py
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select, update, delete
from . import models

def _get_period_start_dt(event_time: datetime, granularity: str) -> datetime:
    if granularity == "hour":
        return event_time.replace(minute=0, second=0, microsecond=0)
    elif granularity == "day":
        return event_time.replace(hour=0, minute=0, second=0, microsecond=0)
    elif granularity == "week":
        start = event_time - timedelta(days=event_time.weekday())
        return start.replace(hour=0, minute=0, second=0, microsecond=0)
    elif granularity == "month":
        return event_time.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        raise ValueError(f"Unknown granularity: {granularity}")

def get_device_id(db: Session, ip: str, channel_id: int):
    stmt = select(models.Device.id).where(
        models.Device.device_ip == ip,
        models.Device.channel_id == channel_id
    )
    res = db.execute(stmt).scalar_one_or_none()
    return res

def create_device(db: Session, ip, port, channel_id, channel_name=None,
                  model=None, username=None, password=None, is_https=False, org_id=None):
    device = models.Device(
        device_ip=ip,
        port=port,
        channel_id=channel_id,
        channel_name=channel_name,
        model=model,
        username=username,
        password=password,
        is_https=is_https,
        org_id=org_id
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return device.id

def get_last_event(db: Session, device_id: int, channel_id: int):
    stmt = select(models.PcEventRaw).where(
        models.PcEventRaw.device_id == device_id,
        models.PcEventRaw.channel_id == channel_id
    ).order_by(models.PcEventRaw.id.desc()).limit(1)
    res = db.execute(stmt).scalars().first()
    if not res:
        return None
    return {
        "event_time": res.event_time_tz,
        "enter_count": res.enter_count,
        "exit_count": res.exit_count,
        "pass_count": res.pass_count
    }

def insert_event(db: Session, device_id, channel_id, event_time, event_state,
                 enter, exit_, pass_count, xml_data):
    # Tính delta so với event trước
    last_event = get_last_event(db, device_id, channel_id)
    delta_enter = delta_exit = delta_pass = 0
    if last_event:
        delta_enter = max(0, enter - last_event["enter_count"])
        delta_exit  = max(0, exit_ - last_event["exit_count"])
        delta_pass  = max(0, pass_count - last_event["pass_count"])

    # Insert raw event
    ev = models.PcEventRaw(
        device_id=device_id,
        channel_id=channel_id,
        event_time_tz=event_time,
        event_state=event_state,
        enter_count=enter,
        exit_count=exit_,
        pass_count=pass_count,
        payload_xml=xml_data
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)

    # Cập nhật pc_agg bằng delta
    update_pc_agg(db, device_id, event_time, delta_enter, delta_exit, delta_pass)
    update_pc_agg_with_path(db, device_id, event_time, delta_enter, delta_exit, delta_pass)


def update_pc_agg(db: Session, device_id: int, event_time: str, delta_enter: int, delta_exit: int, delta_pass: int):
    dt = datetime.fromisoformat(event_time)

    for granularity in ["hour", "day", "week", "month"]:
        start_dt = _get_period_start_dt(dt, granularity)
        period_start = start_dt.isoformat()

        # Try to fetch existing row
        stmt = select(models.PcAgg).where(
            models.PcAgg.device_id == device_id,
            models.PcAgg.granularity == granularity,
            models.PcAgg.period_start == period_start
        )
        existing = db.execute(stmt).scalars().first()
        if existing:
            # update sums
            existing.enter_sum += delta_enter
            existing.exit_sum += delta_exit
            existing.pass_sum += delta_pass
            db.add(existing)
        else:
            new_row = models.PcAgg(
                device_id=device_id,
                granularity=granularity,
                period_start=period_start,
                enter_sum=delta_enter,
                exit_sum=delta_exit,
                pass_sum=delta_pass
            )
            db.add(new_row)
    db.commit()

def update_pc_agg_with_path(db: Session, device_id: int, event_time: str,
                            delta_enter: int, delta_exit: int, delta_pass: int):
    dt = datetime.fromisoformat(event_time)

    # Lấy path từ device -> org_node
    device = db.query(models.Device).filter(models.Device.id == device_id).first()
    path = device.org.path if device and device.org else None
    if not path:
        path = "/unknown"

    for granularity in ["hour", "day", "week", "month"]:
        start_dt = _get_period_start_dt(dt, granularity)
        period_start = start_dt.isoformat()

        stmt = select(models.PcAggWithPath).where(
            models.PcAggWithPath.device_id == device_id,
            models.PcAggWithPath.path == path,
            models.PcAggWithPath.granularity == granularity,
            models.PcAggWithPath.period_start == period_start
        )
        existing = db.execute(stmt).scalars().first()
        if existing:
            existing.enter_sum += delta_enter
            existing.exit_sum += delta_exit
            existing.pass_sum += delta_pass
            db.add(existing)
        else:
            new_row = models.PcAggWithPath(
                device_id=device_id,
                path=path,
                granularity=granularity,
                period_start=period_start,
                enter_sum=delta_enter,
                exit_sum=delta_exit,
                pass_sum=delta_pass
            )
            db.add(new_row)
    db.commit()

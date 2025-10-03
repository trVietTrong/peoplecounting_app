# app/routers/devices.py
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List
from sqlalchemy.orm import Session
from .. import crud, models
from ..database import get_db

router = APIRouter(prefix="/devices", tags=["devices"])

class DeviceCreate(BaseModel):
    device_ip: str
    port: int = 80
    channel_id: int = 1
    channel_name: Optional[str] = None
    model: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    is_https: bool = False
    org_id: Optional[int] = None

class DeviceOut(DeviceCreate):
    id: int

@router.post("/", response_model=DeviceOut)
def create_device(device: DeviceCreate, db: Session = Depends(get_db)):
    try:
        device_id = crud.create_device(
            db=db,
            ip=device.device_ip,
            port=device.port,
            channel_id=device.channel_id,
            channel_name=device.channel_name,
            model=device.model,
            username=device.username,
            password=device.password,
            is_https=device.is_https,
            org_id=device.org_id
        )
        return {**device.dict(), "id": device_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=List[DeviceOut])
def list_devices(db: Session = Depends(get_db)):
    rows = db.query(models.Device).all()
    return [
        {
            "id": r.id,
            "device_ip": r.device_ip,
            "port": r.port,
            "channel_id": r.channel_id,
            "channel_name": r.channel_name,
            "model": r.model,
            "username": r.username,
            "password": r.password,
            "is_https": bool(r.is_https),
            "org_id": r.org_id,
        }
        for r in rows
    ]

@router.get("/{device_id}", response_model=DeviceOut)
def get_device(device_id: int, db: Session = Depends(get_db)):
    r = db.query(models.Device).filter(models.Device.id == device_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Device not found")
    return {
        "id": r.id,
        "device_ip": r.device_ip,
        "port": r.port,
        "channel_id": r.channel_id,
        "channel_name": r.channel_name,
        "model": r.model,
        "username": r.username,
        "password": r.password,
        "is_https": bool(r.is_https),
        "org_id": r.org_id,
    }

@router.delete("/{device_id}")
def delete_device(device_id: int, db: Session = Depends(get_db)):
    deleted = db.query(models.Device).filter(models.Device.id == device_id).delete()
    db.commit()
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Device not found")
    return {"status": "deleted", "device_id": device_id}

@router.put("/{device_id}", response_model=DeviceOut)
def update_device(device_id: int, device: DeviceCreate, db: Session = Depends(get_db)):
    r = db.query(models.Device).filter(models.Device.id == device_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Device not found")
    r.device_ip = device.device_ip
    r.port = device.port
    r.channel_id = device.channel_id
    r.channel_name = device.channel_name
    r.model = device.model
    r.username = device.username
    r.password = device.password
    r.is_https = device.is_https
    r.org_id = device.org_id
    db.add(r)
    db.commit()
    db.refresh(r)
    return {
        "id": r.id,
        "device_ip": r.device_ip,
        "port": r.port,
        "channel_id": r.channel_id,
        "channel_name": r.channel_name,
        "model": r.model,
        "username": r.username,
        "password": r.password,
        "is_https": bool(r.is_https),
        "org_id": r.org_id,
    }

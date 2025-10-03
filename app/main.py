# app/main.py
from fastapi import FastAPI
from .routers import hikvision, devices, reports
from .database import engine, Base

# Tạo schema (nếu chưa có)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="PeopleCounting App (PostgreSQL)")

app.include_router(hikvision.router)
app.include_router(devices.router)
app.include_router(reports.router)
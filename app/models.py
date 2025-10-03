# app/models.py
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Text, BigInteger
from sqlalchemy.orm import relationship
from .database import Base

class OrgNode(Base):
    __tablename__ = "org_node"

    id = Column(Integer, primary_key=True, index=True)
    path = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    parent_id = Column(Integer, ForeignKey("org_node.id"), nullable=True)

    children = relationship("OrgNode", backref="parent", remote_side=[id])
    devices = relationship("Device", back_populates="org")


class Device(Base):
    __tablename__ = "device"

    id = Column(Integer, primary_key=True, index=True)
    device_ip = Column(String, nullable=False)
    port = Column(Integer, nullable=False, default=80)
    channel_id = Column(Integer, nullable=False, default=1)
    channel_name = Column(String, nullable=True)
    model = Column(String, nullable=True)
    username = Column(String, nullable=True)
    password = Column(String, nullable=True)
    is_https = Column(Boolean, default=False)
    org_id = Column(Integer, ForeignKey("org_node.id"), nullable=True)

    org = relationship("OrgNode", back_populates="devices")
    events = relationship("PcEventRaw", back_populates="device")


class PcEventRaw(Base):
    __tablename__ = "pc_event_raw"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("device.id"), nullable=False)
    channel_id = Column(Integer, nullable=False)
    event_time_tz = Column(String, nullable=False)
    event_state = Column(String, nullable=False)
    enter_count = Column(Integer, nullable=False)
    exit_count = Column(Integer, nullable=False)
    pass_count = Column(Integer, nullable=False)
    payload_xml = Column(Text, nullable=False)

    device = relationship("Device", back_populates="events")


class PcAgg(Base):
    __tablename__ = "pc_agg"

    device_id = Column(Integer, ForeignKey("device.id"), primary_key=True)
    granularity = Column(String, primary_key=True)  # hour/day/week/month
    period_start = Column(String, primary_key=True)
    enter_sum = Column(BigInteger, nullable=False)
    exit_sum = Column(BigInteger, nullable=False)
    pass_sum = Column(BigInteger, nullable=False)

class PcAggWithPath(Base):
    __tablename__ = "pc_agg_with_path"

    device_id = Column(Integer, ForeignKey("device.id"), primary_key=True)
    path = Column(String, primary_key=True)   # path của org_node
    granularity = Column(String, primary_key=True)  # hour/day/week/month
    period_start = Column(String, primary_key=True)
    enter_sum = Column(BigInteger, nullable=False)
    exit_sum = Column(BigInteger, nullable=False)
    pass_sum = Column(BigInteger, nullable=False)

# class PcAggWithPath(Base):
#     __tablename__ = "pc_agg_with_path"
#     __table_args__ = {"autoload_with": Base.metadata.bind}  # Load từ DB

#     device_id = Column(Integer, primary_key=True)
#     path = Column(String, primary_key=True)
#     granularity = Column(String, primary_key=True)
#     period_start = Column(String, primary_key=True)
#     enter_sum = Column(BigInteger)
#     exit_sum = Column(BigInteger)
#     pass_sum = Column(BigInteger)
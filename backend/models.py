from sqlalchemy import Column, Integer, Float, String, DateTime
from database import Base
import datetime

class Pothole(Base):
    __tablename__ = "potholes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    detected_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    image_path = Column(String, nullable=True)
    source_video = Column(String, nullable=True)
    status = Column(String, default="unverified", nullable=False)

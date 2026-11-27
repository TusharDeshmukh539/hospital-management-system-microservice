from datetime import time

from sqlalchemy import Integer, Time
from sqlalchemy.orm import Mapped, mapped_column

from services.schedule_service.app.database import Base
from shared.models import TimestampMixin


# weekly working window
class AvailabilityTemplate(Base, TimestampMixin):

    __tablename__ = "availability_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    doctor_id: Mapped[int] = mapped_column(Integer, index=True)  # id from doctor service
    weekday: Mapped[int] = mapped_column(Integer)  # monday is 0
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    slot_minutes: Mapped[int] = mapped_column(Integer)

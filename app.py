import json
import os

from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel, Field, StrictInt

ID_PATTERN = r"^[A-Za-z0-9_-]+$"

ERROR_STATUS = {
    "duplicate_id": 409,
    "unknown_room": 404,
    "invalid_interval": 422,
    "overlap": 409,
    "not_active": 404,
}

class Booking(BaseModel):
    id: str = Field(pattern=ID_PATTERN)
    room: str
    start: StrictInt
    end: StrictInt

class BookingService:
    def __init__(self, rooms):
        self.rooms = rooms
        self.bookings = {}
        self.used_ids = set()

    def create_booking(self, book_id, room, start, end):
        if book_id in self.used_ids:
            return "duplicate_id"

        if room not in self.rooms:
            return "unknown_room"

        if not (0 <= start < end <= 24):
            return "invalid_interval"

        for old in self.bookings.values():
            if old["room"] == room and start < old["end"] and old["start"] < end:
                return "overlap"

        self.bookings[book_id] = {"room": room, "start": start, "end": end}
        self.used_ids.add(book_id)
        return "ok"

    def delete_booking(self, book_id):
        if book_id not in self.bookings:
            return "not_active"
        del self.bookings[book_id]
        return "ok"

    def get_state(self):
        return {"active_ids": sorted(self.bookings)}

folder = os.path.dirname(__file__)
default_path = os.path.join(folder, "examples", "config.json")
config_path = os.environ.get("APP_CONFIG", default_path)

with open(config_path, encoding="utf-8") as file:
    config = json.load(file)

service = BookingService(config["rooms"])
app = FastAPI(title="Meeting Room Booking API")

@app.get("/state")
def get_state():
    return service.get_state()

@app.post("/bookings", status_code=201)
def create_booking(booking: Booking):
    result = service.create_booking(
        booking.id, booking.room, booking.start, booking.end
    )
    if result != "ok":
        raise HTTPException(status_code=ERROR_STATUS[result], detail=result)
    return {"id": booking.id}

@app.delete("/bookings/{booking_id}", status_code=204)
def delete_booking(booking_id: str = Path(pattern=ID_PATTERN)):
    result = service.delete_booking(booking_id)
    if result != "ok":
        raise HTTPException(status_code=ERROR_STATUS[result], detail=result)
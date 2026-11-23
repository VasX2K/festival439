"""ПР3. Объектная модель и взаимодействие сущностей."""
from dataclasses import dataclass, asdict
from stages.pr02 import overlaps
from stages.storage import load_json, save_json


@dataclass
class Festival:
    id: int
    name: str
    slug: str
    city: str
    start_date: str
    end_date: str
    description: str

    def __str__(self):
        return self.name


@dataclass
class Venue:
    id: int
    name: str
    slug: str
    capacity: int
    address: str
    description: str

    def accepts(self, guests: int) -> bool:
        return 0 <= guests <= self.capacity

    def __str__(self):
        return f'{self.name} ({self.capacity} мест)'


@dataclass
class Event:
    id: int
    festival_id: int
    title: str
    kind: str
    expected_guests: int
    description: str

    def __str__(self):
        return self.title


@dataclass
class TimeSlot:
    id: int
    event_id: int
    venue_id: int
    start: str
    end: str
    status: str

    def conflicts(self, other) -> bool:
        return (self.status == other.status == 'ACTIVE' and self.venue_id == other.venue_id
                and overlaps(self.start, self.end, other.start, other.end))

    def cancel(self):
        self.status = 'CANCELLED'

    def __str__(self):
        return f'{self.start} — {self.end}'


def load_objects(path, model):
    return [model(**row) for row in load_json(path)]


def save_objects(path, objects):
    save_json(path, [asdict(obj) for obj in objects])

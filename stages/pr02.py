"""ПР2. Коллекции, генератор, поиск, проверка пересечений."""
from pathlib import Path
from stages.storage import load_json


def overlaps(start: str, end: str, other_start: str, other_end: str) -> bool:
    if start >= end or other_start >= other_end:
        raise ValueError('Неверный временной интервал')
    return start < other_end and end > other_start


def search_events(events: list[dict], query: str) -> list[dict]:
    return [event for event in events if query.casefold() in event['title'].casefold()]


def active_program(slots: list[dict]):
    for slot in sorted(slots, key=lambda row: row['start']):
        if slot['status'] == 'ACTIVE':
            yield slot


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1] / 'data'
    print('Мероприятия:', len(load_json(root / 'events.json')))
    print('Активные интервалы:', len(list(active_program(load_json(root / 'slots.json')))))
    print('Поиск:', search_events(load_json(root / 'events.json'), 'музык'))

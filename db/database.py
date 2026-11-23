"""ПР7. Отдельный SQL-слой; пользовательские значения параметризованы."""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / 'data' / 'festival.sqlite'


def connect(path=DATABASE):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys=ON')
    return connection


def rows(entity):
    if entity not in {'festivals', 'venues', 'events', 'slots'}:
        raise ValueError('Неизвестная таблица')
    with connect() as connection:
        return [dict(row) for row in connection.execute(f'SELECT * FROM {entity} ORDER BY id')]


def program(search=''):
    with connect() as connection:
        return [dict(row) for row in connection.execute(
            'SELECT s.*, e.title, v.name AS venue FROM slots s '
            'JOIN events e ON e.id=s.event_id JOIN venues v ON v.id=s.venue_id '
            'WHERE e.title LIKE ? ORDER BY s.start', (f'%{search}%',))]


def available(start, end):
    if start >= end:
        raise ValueError('Неверный интервал')
    with connect() as connection:
        return [dict(row) for row in connection.execute(
            'SELECT * FROM venues v WHERE NOT EXISTS ('
            "SELECT 1 FROM slots s WHERE s.venue_id=v.id AND s.status='ACTIVE' "
            'AND s.start < ? AND s.end > ?) ORDER BY v.capacity', (end, start))]

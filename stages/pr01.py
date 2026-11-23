"""ПР1. Три начальные функции программы фестиваля."""
from datetime import datetime


def duration_minutes(start: str, end: str) -> int:
    minutes = int((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds() / 60)
    if minutes <= 0:
        raise ValueError('Окончание должно быть позже начала')
    return minutes


def fits_capacity(guests: int, capacity: int) -> bool:
    if guests < 0 or capacity <= 0:
        raise ValueError('Некорректная вместимость')
    return guests <= capacity


def interval_status(start: str, end: str) -> str:
    if duration_minutes(start, end) > 240:
        return 'Продолжительное мероприятие'
    return 'Стандартное мероприятие'


if __name__ == '__main__':
    print('Фестиваль «Ритм города»')
    print('Продолжительность:', duration_minutes('2026-12-05T12:00', '2026-12-05T13:30'), 'минут')
    print('Площадка подходит:', fits_capacity(80, 150))
    print(interval_status('2026-12-05T12:00', '2026-12-05T13:30'))

"""Консольное приложение ПР3; python main.py --demo для демонстрации."""
import sys
from pathlib import Path
from stages.domain import Event, TimeSlot, Venue, load_objects, save_objects


def main():
    root = Path(__file__).resolve().parent / 'data'
    events = {e.id: e for e in load_objects(root / 'events.json', Event)}
    venues = {v.id: v for v in load_objects(root / 'venues.json', Venue)}
    slots = load_objects(root / 'slots.json', TimeSlot)
    while True:
        print('\n1 — программа; 2 — отменить интервал; 0 — выход')
        choice = '1' if '--demo' in sys.argv else input('Выбор: ').strip()
        if choice == '0':
            break
        if choice == '1':
            for slot in sorted(slots, key=lambda s: s.start):
                print(slot.id, events[slot.event_id], venues[slot.venue_id], slot, slot.status)
        elif choice == '2':
            try:
                number = int(input('Номер интервала: '))
                slot = next(s for s in slots if s.id == number)
                slot.cancel()
                save_objects(root / 'slots.json', slots)
            except (ValueError, StopIteration):
                print('Интервал не найден')
        else:
            print('Неизвестная команда')
        if '--demo' in sys.argv:
            break


if __name__ == '__main__':
    main()

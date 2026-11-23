"""Идемпотентный импорт JSON → legacy SQLite, одна транзакция."""
from db.database import ROOT, connect
from stages.storage import load_json


def import_data():
    with connect() as connection:
        connection.executescript((ROOT / 'sql/schema.sql').read_text(encoding='utf-8'))
        for entity in ('festivals', 'venues', 'events', 'slots'):
            for row in load_json(ROOT / 'data' / f'{entity}.json'):
                columns = ', '.join(row)
                markers = ', '.join('?' for _ in row)
                connection.execute(f'INSERT OR IGNORE INTO {entity} ({columns}) VALUES ({markers})',
                                   tuple(row.values()))
    return True


if __name__ == '__main__':
    import_data()
    print('JSON → SQLite: данные импортированы')

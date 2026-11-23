"""ПР2. JSON-хранилище с атомарным сохранением."""
import json
from pathlib import Path


def load_json(path: Path) -> list[dict]:
    try:
        result = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return []
    except json.JSONDecodeError as exc:
        raise ValueError(f'Поврежден JSON: {path.name}') from exc
    if not isinstance(result, list):
        raise ValueError('Ожидается список записей')
    return result


def save_json(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    with temporary.open('w', encoding='utf-8') as stream:
        json.dump(rows, stream, ensure_ascii=False, indent=2)
    temporary.replace(path)

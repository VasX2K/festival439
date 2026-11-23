"""ПР5. Получение данных из JSON, HTML в view-функциях."""
from html import escape
from django.conf import settings
from django.http import HttpResponse, Http404
from stages.storage import load_json


def page(request, entity='events', pk=None):
    rows = load_json(settings.BASE_DIR / 'data' / f'{entity}.json')
    if pk is not None:
        rows = [row for row in rows if row['id'] == pk]
        if not rows:
            raise Http404
    items = ''.join(f'<li>{escape(str(row.get("title", row.get("name", row))))}</li>' for row in rows)
    return HttpResponse('<!doctype html><html lang="ru"><meta charset="utf-8">'
                        '<title>Программа фестиваля</title><h1>Программа фестиваля</h1>'
                        '<nav><a href="/">Главная</a> | <a href="/events/">Мероприятия</a> | '
                        '<a href="/venues/">Площадки</a></nav><ul>' + items + '</ul></html>')

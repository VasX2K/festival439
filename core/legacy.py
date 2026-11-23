"""ПР6. Представления и шаблоны, JSON-хранилище."""
from django.conf import settings
from django.http import Http404
from django.shortcuts import render
from stages.storage import load_json


def load_rows(entity):
    return load_json(settings.BASE_DIR / 'data' / f'{entity}.json')


def page(request, entity='events', pk=None):
    rows = load_rows(entity)
    if pk is not None:
        rows = [row for row in rows if row['id'] == pk]
        if not rows:
            raise Http404
    return render(request, 'legacy.html', {'rows': rows, 'title': 'Сервис программы фестиваля'})

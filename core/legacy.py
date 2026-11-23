"""ПР6. Представления и шаблоны, JSON-хранилище."""
from django.http import Http404
from django.shortcuts import render
from db.database import rows


def load_rows(entity):
    return rows(entity)


def page(request, entity='events', pk=None):
    rows = load_rows(entity)
    if pk is not None:
        rows = [row for row in rows if row['id'] == pk]
        if not rows:
            raise Http404
    return render(request, 'legacy.html', {'rows': rows, 'title': 'Сервис программы фестиваля'})

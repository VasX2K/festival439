import csv
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from .models import TimeSlot


def filtered(request):
    return TimeSlot.objects.with_details().filter(
        Q(event__title__icontains=request.GET.get('q', '')) |
        Q(venue__name__icontains=request.GET.get('q', '')))


def index(request):
    slots = filtered(request)
    return render(request, 'program/list.html', {'page_obj': Paginator(slots, 6).get_page(request.GET.get('page'))})


def detail(request, pk):
    return render(request, 'program/detail.html', {'object': get_object_or_404(TimeSlot.objects.with_details(), pk=pk)})


def export_csv(request):
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="festival-program.csv"'
    response.write('\ufeff')
    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Фестиваль', 'Мероприятие', 'Площадка', 'Начало', 'Окончание', 'Статус'])
    for slot in filtered(request):
        row = [slot.event.festival.name, slot.event.title, slot.venue.name,
               timezone.localtime(slot.start).strftime('%d.%m.%Y %H:%M'),
               timezone.localtime(slot.end).strftime('%d.%m.%Y %H:%M'), slot.get_status_display()]
        writer.writerow(["'" + str(v) if str(v).startswith(('=', '+', '-', '@')) else v for v in row])
    return response

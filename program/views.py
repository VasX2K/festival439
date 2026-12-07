import csv
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError, OperationalError
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from core.permissions import staff_required
from events.models import Event
from venues.models import Venue
from .forms import ProgramFilterForm, TimeSlotForm, AvailabilityForm
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from .models import TimeSlot


def filtered(request):
    form = ProgramFilterForm(request.GET)
    slots = TimeSlot.objects.with_details()
    if not form.is_valid():
        return slots.none(), form
    data = form.cleaned_data
    if data.get('q'):
        slots = slots.filter(Q(event__title__icontains=data['q']) | Q(venue__name__icontains=data['q']))
    if data.get('festival'):
        slots = slots.filter(event__festival=data['festival'])
    if data.get('venue'):
        slots = slots.filter(venue=data['venue'])
    if data.get('date'):
        slots = slots.filter(start__date=data['date'])
    if data.get('status'):
        slots = slots.filter(status=data['status'])
    return slots.order_by(data.get('sort') or 'start', 'pk'), form


def index(request):
    slots, form = filtered(request)
    query = request.GET.copy()
    query.pop('page', None)
    return render(request, 'program/list.html', {
        'filter_form': form, 'page_obj': Paginator(slots, 6).get_page(request.GET.get('page')),
        'page_query': query.urlencode(), 'export_query': query.urlencode(),
    })


def detail(request, pk):
    # ПР9: event и venue загружаются вместе с интервалом через JOIN.
    # Добавили event__festival: название фестиваля тоже нужно шаблону.
    # Только event, venue -> 2 запроса; с event__festival -> 1 запрос.
    slots = TimeSlot.objects.select_related('event', 'venue')
    slot = get_object_or_404(slots, pk=pk)
    return render(request, 'program/detail.html', {'object': slot})


def export_csv(request):
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="festival-program.csv"'
    response.write('\ufeff')
    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Фестиваль', 'Мероприятие', 'Площадка', 'Начало', 'Окончание', 'Статус'])
    for slot in filtered(request)[0]:
        row = [slot.event.festival.name, slot.event.title, slot.venue.name,
               timezone.localtime(slot.start).strftime('%d.%m.%Y %H:%M'),
               timezone.localtime(slot.end).strftime('%d.%m.%Y %H:%M'), slot.get_status_display()]
        writer.writerow(["'" + str(v) if str(v).startswith(('=', '+', '-', '@')) else v for v in row])
    return response


@staff_required
def edit(request, pk=None):
    instance = get_object_or_404(TimeSlot, pk=pk) if pk else None
    initial = {}
    event_id = request.GET.get('event', '')
    if event_id.isdigit() and Event.objects.filter(pk=event_id).exists():
        initial['event'] = event_id
    form = TimeSlotForm(request.POST if request.method == 'POST' else None, instance=instance, initial=initial)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                slot = form.save(commit=False)
                # Блокировка изменения площадки при СУБД, поддерживающей SELECT FOR UPDATE.
                Venue.objects.select_for_update().get(pk=slot.venue_id)
                slot.full_clean()
                slot.save()
            messages.success(request, 'Интервал программы сохранён.')
            return redirect(slot)
        except ValidationError as exc:
            form.add_error(None, '; '.join(exc.messages))
        except (IntegrityError, OperationalError):
            form.add_error(None, 'Не удалось сохранить интервал. Обновите данные и повторите попытку.')
    context = {'form': form, 'title': 'Изменить интервал' if pk else 'Добавить в программу', 'back_url': '/program/'}
    return render(request, 'form.html', context)


@staff_required
@require_POST
def cancel(request, pk):
    slot = get_object_or_404(TimeSlot, pk=pk)
    if slot.status == TimeSlot.Status.ACTIVE:
        slot.status = TimeSlot.Status.CANCELLED
        slot.save(update_fields=['status'])
        messages.success(request, 'Мероприятие отменено. Площадка снова доступна.')
    return redirect(slot)


def available(request):
    form = AvailabilityForm(request.GET or None)
    venues = None
    if form.is_bound and form.is_valid():
        data = form.cleaned_data
        busy = TimeSlot.objects.overlapping(data['start'], data['end']).values('venue_id')
        venues = Venue.objects.filter(capacity__gte=data['guests']).exclude(pk__in=busy)
    return render(request, 'program/available.html', {'form': form, 'venues': venues})

import csv
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError, OperationalError
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from core.mixins import DataMixin
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from events.models import Event
from venues.models import Venue
from .forms import ProgramFilterForm, TimeSlotForm, AvailabilityForm
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from .models import TimeSlot


def filtered(request, default_ordering=('start', 'pk')):
    params = request.GET.copy()
    if 'status' not in params:
        params['status'] = TimeSlot.Status.ACTIVE
    form = ProgramFilterForm(params)
    slots = TimeSlot.objects.owned_by(request.user).with_details()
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
    ordering = (data['sort'], 'pk') if data.get('sort') else default_ordering
    return slots.order_by(*ordering), form


class ProgramListView(LoginRequiredMixin, DataMixin, ListView):
    model = TimeSlot
    template_name = 'program/list.html'
    context_object_name = 'slots'
    title_page = 'Программа фестиваля'
    paginate_by = 2
    ordering = ('start', 'pk')
    allow_empty = True
    extra_context = {'page_description': 'Расписание событий с учётом площадок и времени.'}

    def get_queryset(self):
        slots, self.filter_form = filtered(self.request, default_ordering=self.ordering)
        return slots

    def paginate_queryset(self, queryset, page_size):
        # Как и в прежнем FBV: неверный номер не ломает страницу.
        paginator = self.get_paginator(queryset, page_size, allow_empty_first_page=self.allow_empty)
        number = self.request.GET.get(self.page_kwarg, 1)
        page = paginator.get_page(paginator.num_pages if number == 'last' else number)
        return paginator, page, page.object_list, page.has_other_pages()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.copy()
        query.pop(self.page_kwarg, None)
        context.update(filter_form=self.filter_form, page_query=query.urlencode(),
                       export_query=query.urlencode(),
                       total_slots=context['paginator'].count,
                       active_count=TimeSlot.objects.owned_by(self.request.user).active().count())
        return context


class TimeSlotDetailView(LoginRequiredMixin, DataMixin, DetailView):
    model = TimeSlot
    template_name = 'program/detail.html'
    title_page = 'Интервал программы'

    def get_queryset(self):
        return TimeSlot.objects.owned_by(self.request.user).with_details().select_related('created_by')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(context, title=f'{self.object.event.title} — программа')


@login_required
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


class TimeSlotFormMixin(DataMixin):
    model = TimeSlot
    form_class = TimeSlotForm
    template_name = 'form.html'
    extra_context = {'back_url': '/program/'}

    def form_valid(self, form):
        try:
            with transaction.atomic():
                # Повторная модельная валидация нужна и после проверки формы.
                Venue.objects.select_for_update().get(pk=form.instance.venue_id)
                form.instance.full_clean()
                response = super().form_valid(form)
        except ValidationError as exc:
            form.add_error(None, '; '.join(exc.messages))
            return self.form_invalid(form)
        except (IntegrityError, OperationalError):
            form.add_error(None, 'Не удалось сохранить интервал. Обновите данные и повторите попытку.')
            return self.form_invalid(form)
        messages.success(self.request, 'Интервал программы сохранён.')
        return response


class TimeSlotCreateView(LoginRequiredMixin, TimeSlotFormMixin, CreateView):
    title_page = 'Добавить в программу'

    def get_initial(self):
        initial = super().get_initial()
        event_id = self.request.GET.get('event', '')
        if event_id.isdigit() and Event.objects.filter(pk=event_id).exists():
            initial['event'] = event_id
        return initial

    def form_valid(self, form):
        # Автор назначается сервером; подменить его через POST нельзя.
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class TimeSlotUpdateView(LoginRequiredMixin, TimeSlotFormMixin, UpdateView):
    title_page = 'Изменить интервал'

    def get_queryset(self):
        return TimeSlot.objects.owned_by(self.request.user).with_details()


@login_required
@require_POST
def cancel(request, pk):
    slot = get_object_or_404(TimeSlot.objects.owned_by(request.user), pk=pk)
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

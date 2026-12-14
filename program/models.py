from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F
from django.urls import reverse
from django.utils import timezone


class TimeSlotQuerySet(models.QuerySet):
    def owned_by(self, user):
        return self.filter(created_by=user) if user.is_authenticated else self.none()

    def active(self):
        return self.filter(status='ACTIVE')

    def with_details(self):
        return self.select_related('event__festival', 'venue').annotate(
            event_title=F('event__title'),
            venue_name=F('venue__name'),
            festival_name=F('event__festival__name'),
            capacity_margin=F('venue__capacity') - F('event__expected_guests'),
        )

    def overlapping(self, start, end):
        return self.active().filter(start__lt=end, end__gt=start)


class TimeSlot(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Запланировано'
        CANCELLED = 'CANCELLED', 'Отменено'
        COMPLETED = 'COMPLETED', 'Завершено'

    event = models.ForeignKey('events.Event', verbose_name='Мероприятие',
                              on_delete=models.PROTECT, related_name='slots')
    venue = models.ForeignKey('venues.Venue', verbose_name='Площадка',
                              on_delete=models.PROTECT, related_name='slots')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='Автор записи',
                                   null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name='created_time_slots', editable=False)
    start = models.DateTimeField('Начало')
    end = models.DateTimeField('Окончание')
    status = models.CharField('Статус', max_length=12, choices=Status.choices, default=Status.ACTIVE)
    objects = TimeSlotQuerySet.as_manager()

    class Meta:
        verbose_name = 'Временной интервал'
        verbose_name_plural = 'Программа фестиваля'
        permissions = [('cancel_timeslot', 'Может отменять интервал программы')]
        ordering = ['start', 'id']
        indexes = [models.Index(fields=['venue', 'start', 'end'], name='program_venue_time')]
        constraints = [models.CheckConstraint(condition=models.Q(end__gt=models.F('start')), name='slot_valid_time'),
                       models.CheckConstraint(condition=models.Q(status__in=['ACTIVE', 'CANCELLED', 'COMPLETED']),
                                              name='slot_valid_status')]

    def __str__(self):
        return f'{self.event} · {timezone.localtime(self.start):%d.%m %H:%M}'

    def get_absolute_url(self):
        return reverse('program:detail', args=[self.pk])

    @property
    def duration(self):
        return int((self.end - self.start).total_seconds() // 60)

    def clean(self):
        errors = {}
        if self.start and self.end and self.end <= self.start:
            errors['end'] = 'Окончание должно быть позже начала.'
        if self.status == self.Status.ACTIVE and self.start and self.start < timezone.now():
            errors['start'] = 'Нельзя планировать мероприятие в прошлом.'
        if self.event_id and self.start and self.end:
            festival = self.event.festival
            first = timezone.localtime(self.start).date()
            last = timezone.localtime(self.end).date()
            if first < festival.start_date or last > festival.end_date:
                errors['start'] = 'Время мероприятия должно входить в даты фестиваля.'
        if self.event_id and self.venue_id and self.event.expected_guests > self.venue.capacity:
            errors['venue'] = 'Вместимость площадки меньше ожидаемого числа гостей.'
        if self.start and self.end and self.end > self.start and self.status == self.Status.ACTIVE:
            others = TimeSlot.objects.overlapping(self.start, self.end).exclude(pk=self.pk)
            if self.venue_id and others.filter(venue_id=self.venue_id).exists():
                errors['venue'] = 'Площадка занята в выбранное время.'
            if self.event_id and others.filter(event_id=self.event_id).exists():
                errors['event'] = 'Мероприятие уже назначено на это время.'
        if errors:
            raise ValidationError(errors)

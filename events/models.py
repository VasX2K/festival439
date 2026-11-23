from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse


class Event(models.Model):
    class Kind(models.TextChoices):
        CONCERT = 'concert', 'Концерт'
        TALK = 'talk', 'Лекция'
        WORKSHOP = 'workshop', 'Мастер-класс'
        EXHIBITION = 'exhibition', 'Выставка'

    festival = models.ForeignKey('festivals.Festival', verbose_name='Фестиваль',
                                 on_delete=models.PROTECT, related_name='events')
    title = models.CharField('Название', max_length=160)
    kind = models.CharField('Формат', max_length=20, choices=Kind.choices)
    expected_guests = models.PositiveIntegerField('Ожидается гостей', validators=[MinValueValidator(1)])
    description = models.TextField('Описание', blank=True)

    class Meta:
        verbose_name = 'Мероприятие'
        verbose_name_plural = 'Мероприятия'
        ordering = ['title', 'id']
        constraints = [models.CheckConstraint(condition=models.Q(expected_guests__gt=0), name='event_positive_guests')]

    def clean(self):
        if self.pk and self.expected_guests:
            if self.slots.filter(status='ACTIVE', venue__capacity__lt=self.expected_guests).exists():
                raise ValidationError({'expected_guests': 'Вместимость назначенной площадки меньше числа гостей.'})
            if self.festival_id and self.slots.filter(status='ACTIVE').filter(
                    models.Q(start__date__lt=self.festival.start_date) |
                    models.Q(end__date__gt=self.festival.end_date)).exists():
                raise ValidationError({'festival': 'Назначенные интервалы вне дат этого фестиваля.'})

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('events:detail', args=[self.pk])

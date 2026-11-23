from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse


class Festival(models.Model):
    name = models.CharField('Название', max_length=150)
    slug = models.SlugField('Адрес', unique=True)
    city = models.CharField('Город', max_length=100)
    start_date = models.DateField('Начало')
    end_date = models.DateField('Окончание')
    description = models.TextField('Описание', blank=True)

    class Meta:
        verbose_name = 'Фестиваль'
        verbose_name_plural = 'Фестивали'
        ordering = ['start_date', 'id']
        constraints = [models.CheckConstraint(condition=models.Q(end_date__gte=models.F('start_date')),
                                               name='festival_valid_dates')]

    def clean(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({'end_date': 'Окончание не может быть раньше начала.'})
        if self.pk and self.start_date and self.end_date:
            outside = self.events.filter(slots__status='ACTIVE').filter(
                models.Q(slots__start__date__lt=self.start_date) | models.Q(slots__end__date__gt=self.end_date))
            if outside.exists():
                raise ValidationError('Изменение дат исключит активные мероприятия из фестиваля.')

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('festivals:detail', args=[self.slug])

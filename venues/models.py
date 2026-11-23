import uuid
from pathlib import Path
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, FileExtensionValidator
from django.db import models
from django.urls import reverse


def image_path(instance, filename):
    return f'venues/{uuid.uuid4().hex}{Path(filename).suffix.lower()}'


def validate_size(value):
    if value.size > 3 * 1024 * 1024:
        raise ValidationError('Изображение должно быть не больше 3 МБ.')


class Venue(models.Model):
    name = models.CharField('Название', max_length=150)
    slug = models.SlugField('Адрес', unique=True)
    capacity = models.PositiveIntegerField('Вместимость', validators=[MinValueValidator(1)])
    address = models.CharField('Адрес площадки', max_length=250)
    description = models.TextField('Описание', blank=True)
    image = models.ImageField('Изображение', upload_to=image_path, blank=True,
                              validators=[validate_size, FileExtensionValidator(['jpg', 'jpeg', 'png'])])

    class Meta:
        verbose_name = 'Площадка'
        verbose_name_plural = 'Площадки'
        ordering = ['name', 'id']
        constraints = [models.CheckConstraint(condition=models.Q(capacity__gt=0), name='venue_positive_capacity')]

    def clean(self):
        if self.pk and self.capacity:
            if self.slots.filter(status='ACTIVE', event__expected_guests__gt=self.capacity).exists():
                raise ValidationError({'capacity': 'На площадке запланированы мероприятия с большим числом гостей.'})

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('venues:detail', args=[self.slug])

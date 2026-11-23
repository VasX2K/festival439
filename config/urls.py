from django.contrib import admin
from django.urls import path
from core.legacy import page

urlpatterns = [
    path('admin/', admin.site.urls), path('', page, name='home'),
    path('events/', page, name='events'),
    path('events/<int:pk>/', page, name='event'),
    path('venues/', page, {'entity': 'venues'}, name='venues'),
]

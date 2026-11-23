from django.urls import path
from . import views
app_name = 'events'
urlpatterns = [path('', views.index, name='list'),
               path('new/', views.edit, name='create'),
               path('<int:pk>/', views.detail, name='detail'),
               path('<int:pk>/edit/', views.edit, name='edit')]

from django.urls import path
from . import views
app_name = 'venues'
urlpatterns = [path('', views.index, name='list'),

               path('<slug:slug>/', views.VenueDetailView.as_view(), name='detail'),
               path('<slug:slug>/edit/', views.edit, name='edit')]

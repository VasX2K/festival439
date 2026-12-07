from django.urls import path
from . import views

app_name = 'program'
urlpatterns = [
    path('', views.ProgramListView.as_view(), name='list'),
    path('export/', views.export_csv, name='export'),
    path('new/', views.TimeSlotCreateView.as_view(), name='create'),
    path('available/', views.available, name='available'),
    path('<int:pk>/', views.TimeSlotDetailView.as_view(), name='detail'),
    path('<int:pk>/edit/', views.TimeSlotUpdateView.as_view(), name='edit'),
    path('<int:pk>/cancel/', views.cancel, name='cancel'),
]

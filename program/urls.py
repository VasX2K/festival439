from django.urls import path
from . import views
app_name = 'program'
urlpatterns = [path('', views.index, name='list'), path('export/', views.export_csv, name='export'),
               path('new/', views.edit, name='create'), path('available/', views.available, name='available'),
               path('<int:pk>/', views.detail, name='detail'), path('<int:pk>/edit/', views.edit, name='edit'),
               path('<int:pk>/cancel/', views.cancel, name='cancel')]

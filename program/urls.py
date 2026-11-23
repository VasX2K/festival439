from django.urls import path
from . import views
app_name = 'program'
urlpatterns = [path('', views.index, name='list'), path('export/', views.export_csv, name='export'),
               path('<int:pk>/', views.detail, name='detail')]

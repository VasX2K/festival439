from django.contrib.auth.views import LoginView
from django.urls import include, path
from django.views.generic import TemplateView
from .forms import LoginForm
from .views import ProfileView, RegisterView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('register/done/', TemplateView.as_view(template_name='registration/register_done.html'),
         name='register_done'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('login/', LoginView.as_view(authentication_form=LoginForm), name='login'),
    path('', include('django.contrib.auth.urls')),
]

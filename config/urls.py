from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from core import views

urlpatterns = [
    path('', views.HomePageView.as_view(), name='home'),
    path('about/', views.AboutPageView.as_view(), name='about'),
    path('statistics/', views.statistics, name='statistics'),
    path('festivals/', include('festivals.urls')), path('venues/', include('venues.urls')),
    path('events/', include('events.urls')), path('program/', include('program.urls')),
    path('accounts/', include('django.contrib.auth.urls')), path('admin/', admin.site.urls),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
handler404 = 'core.views.not_found'

if 'debug_toolbar' in settings.INSTALLED_APPS:
    urlpatterns += [path('__debug__/', include('debug_toolbar.urls'))]

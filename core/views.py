from django.db.models import Count, Sum
from django.shortcuts import render
from django.views.generic import TemplateView
from .mixins import DataMixin
from festivals.models import Festival
from venues.models import Venue
from events.models import Event
from program.models import TimeSlot


class HomePageView(DataMixin, TemplateView):
    template_name = 'home.html'
    title_page = 'Обзор фестивалей'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            festival_count=Festival.objects.count(), event_count=Event.objects.count(),
            venue_count=Venue.objects.count(), active_count=TimeSlot.objects.active().count(),
            next_slots=TimeSlot.objects.owned_by(self.request.user).active().with_details()[:5],
            festivals=Festival.objects.annotate(total=Count('events'))[:2],
        )
        return context


class AboutPageView(DataMixin, TemplateView):
    template_name = 'about.html'
    title_page = 'О проекте'


def statistics(request):
    return render(request, 'statistics.html', {
        'statuses': TimeSlot.objects.values('status').annotate(total=Count('id')).order_by('status'),
        'venues': Venue.objects.annotate(total=Count('slots')).order_by('-total', 'id'),
        'capacity': Venue.objects.aggregate(total=Sum('capacity'))['total'] or 0,
        'total': TimeSlot.objects.count(), 'active': TimeSlot.objects.active().count(),
    })


def not_found(request, exception):
    return render(request, '404.html', status=404)

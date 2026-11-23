from django.db.models import Count, Sum
from django.shortcuts import render
from festivals.models import Festival
from venues.models import Venue
from events.models import Event
from program.models import TimeSlot


def home(request):
    return render(request, 'home.html', {
        'festival_count': Festival.objects.count(), 'event_count': Event.objects.count(),
        'venue_count': Venue.objects.count(), 'active_count': TimeSlot.objects.active().count(),
        'next_slots': TimeSlot.objects.active().with_details()[:5],
        'festivals': Festival.objects.annotate(total=Count('events'))[:2],
    })


def statistics(request):
    return render(request, 'statistics.html', {
        'statuses': TimeSlot.objects.values('status').annotate(total=Count('id')).order_by('status'),
        'venues': Venue.objects.annotate(total=Count('slots')).order_by('-total', 'id'),
        'capacity': Venue.objects.aggregate(total=Sum('capacity'))['total'] or 0,
        'total': TimeSlot.objects.count(), 'active': TimeSlot.objects.active().count(),
    })


def about(request):
    return render(request, 'about.html')


def not_found(request, exception):
    return render(request, '404.html', status=404)

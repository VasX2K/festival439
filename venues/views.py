from django.shortcuts import render, get_object_or_404
from .models import Venue


def index(request):
    return render(request, 'venues/list.html', {'objects': Venue.objects.all()})


def detail(request, slug):
    obj = get_object_or_404(Venue, slug=slug)
    return render(request, 'venues/detail.html', {'object': obj})

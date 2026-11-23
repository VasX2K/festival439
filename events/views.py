from django.shortcuts import render, get_object_or_404
from .models import Event


def index(request):
    return render(request, 'events/list.html', {'objects': Event.objects.select_related("festival").all()})


def detail(request, pk):
    obj = get_object_or_404(Event, pk=pk)
    return render(request, 'events/detail.html', {'object': obj})

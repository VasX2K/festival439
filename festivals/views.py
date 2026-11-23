from django.shortcuts import render, get_object_or_404
from .models import Festival


def index(request):
    return render(request, 'festivals/list.html', {'objects': Festival.objects.all()})


def detail(request, slug):
    obj = get_object_or_404(Festival, slug=slug)
    return render(request, 'festivals/detail.html', {'object': obj})

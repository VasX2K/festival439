from django.shortcuts import render, get_object_or_404
from django.contrib import messages
from django.shortcuts import redirect
from core.permissions import staff_required
from .forms import VenueForm
from .models import Venue


def index(request):
    return render(request, 'venues/list.html', {'objects': Venue.objects.all()})


def detail(request, slug):
    obj = get_object_or_404(Venue, slug=slug)
    return render(request, 'venues/detail.html', {'object': obj})



@staff_required
def edit(request, slug=None):
    instance = get_object_or_404(Venue, slug=slug) if slug else None
    form = VenueForm(request.POST if request.method == 'POST' else None, request.FILES or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, 'Данные сохранены.')
        return redirect(obj)
    return render(request, 'form.html', {'form': form, 'title': 'Площадка',
                                        'back_url': '/venues/'})

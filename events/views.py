from django.shortcuts import render, get_object_or_404
from django.contrib import messages
from django.shortcuts import redirect
from core.permissions import staff_required
from .forms import EventForm
from .models import Event


def index(request):
    return render(request, 'events/list.html', {'objects': Event.objects.select_related("festival").all()})


def detail(request, pk):
    obj = get_object_or_404(Event, pk=pk)
    return render(request, 'events/detail.html', {
        'object': obj, 'slots': obj.slots.owned_by(request.user).with_details(),
    })


@staff_required
def edit(request, pk=None):
    instance = get_object_or_404(Event, pk=pk) if pk else None
    form = EventForm(request.POST if request.method == 'POST' else None, request.FILES or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, 'Данные сохранены.')
        return redirect(obj)
    context = {'form': form, 'title': 'Мероприятие', 'back_url': '/events/'}
    return render(request, 'form.html', context)

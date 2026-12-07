from django.shortcuts import render, get_object_or_404
from django.contrib import messages
from django.shortcuts import redirect
from core.permissions import staff_required
from .forms import VenueForm
from .models import Venue
from django.views.generic import DetailView
from core.mixins import DataMixin


def index(request):
    return render(request, 'venues/list.html', {'objects': Venue.objects.all()})


class VenueDetailView(DataMixin, DetailView):
    model = Venue
    template_name = 'venues/detail.html'
    title_page = 'Площадка'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(context, title=f'{self.object.name} — площадка')


@staff_required
def edit(request, slug=None):
    instance = get_object_or_404(Venue, slug=slug) if slug else None
    form = VenueForm(request.POST if request.method == 'POST' else None, request.FILES or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, 'Данные сохранены.')
        return redirect(obj)
    context = {'form': form, 'title': 'Площадка', 'back_url': '/venues/'}
    return render(request, 'form.html', context)

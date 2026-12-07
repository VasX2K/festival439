from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import redirect_to_login


class DataMixin:
    """Общие заголовки, контекст и размер страницы без общего изменяемого словаря."""

    title_page = None
    paginate_by = 6
    extra_context = None

    def get_mixin_context(self, context, **kwargs):
        context = dict(context)
        if self.title_page:
            context['title'] = self.title_page
        context.update(kwargs)
        return context

    def get_context_data(self, **kwargs):
        return self.get_mixin_context(super().get_context_data(**kwargs))


class StaffRequiredMixin(UserPassesTestMixin):
    """Сохраняет право редактирования программы только для сотрудников."""

    def test_func(self):
        return self.request.user.is_active and self.request.user.is_staff

    def handle_no_permission(self):
        return redirect_to_login(self.request.get_full_path(), self.get_login_url(),
                                 self.get_redirect_field_name())

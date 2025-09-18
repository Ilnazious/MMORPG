from .forms import AdvertForm
from .models import Advert, Response, Profile
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.core.cache import cache
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.contrib import messages

# Create your views here.

class AdvertsList(ListView):
    model = Advert
    ordering = 'creationDate'
    template_name = 'adverts.html'
    context_object_name = 'adverts'
    paginate_by = 10

class AdvertDetail(DetailView):
    model = Advert
    template_name = 'advert.html'
    context_object_name = 'advert'

    def get_object(self, queryset= None):
        pk = self.kwargs.get('pk')
        cache_key = f'advert-{pk}'
        obj = cache.get(cache_key)

        if not obj:
            obj = get_object_or_404(Advert, pk=pk)
            cache.set(cache_key, obj, timeout=300)

        return obj

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['responses'] = Response.objects.filter(responseAdvert=self.object)
        return context


class AdvertCreateView(LoginRequiredMixin, CreateView):
    permission_required = ('board.add_advert',)
    model = Advert
    form_class = AdvertForm
    template_name = 'advert_form.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('adverts_list') + '?page=1'

class AdvertUpdateView(UpdateView):
    permission_required = ('board.change_advert',)
    model= Advert
    form_class= AdvertForm
    template_name= 'advert_form.html'

    def get_queryset(self):
        return Advert.objects.filter(author=self.request.user)

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.author != self.request.user:
            raise Http404("Вы не автор этого объявления")
        return obj

    def get_success_url(self):
        return reverse_lazy('advert_detail', kwargs={'pk': self.object.pk})

class AdvertDeleteView(DeleteView):
    permission_required = ('board.delete_advert',)
    model = Advert
    template_name = 'advert_confirm_delete.html'

    def get_queryset(self):
        return Advert.objects.filter(author=self.request.user)

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.author != self.request.user:
            raise Http404("Вы не автор этого объявления")
        return obj

    def get_success_url(self):
        return reverse_lazy('adverts_list') + '?page=1'


@login_required
def add_response(request, advert_id):
    advert = get_object_or_404(Advert, id=advert_id)

    existing_response = Response.objects.filter(
        responseAdvert=advert,
        responseUser=request.user
    ).exists()

    if existing_response:
        messages.error(request, 'Вы уже оставляли отклик на это объявление')
        return redirect('advert_detail', pk=advert_id)

    if request.method == 'POST':
        text = request.POST.get('text')
        if text:
            Response.objects.create(
                text=text,
                responseUser=request.user,
                responseAdvert=advert,
                status=Response.STATUS_PENDING
            )
            messages.success(request, 'Ваш отклик успешно отправлен на модерацию')

    return redirect('advert_detail', pk=advert_id)
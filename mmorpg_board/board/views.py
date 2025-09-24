from .forms import AdvertForm, RegisterForm, LoginForm
from .models import Advert, Response, Profile, OneTimeCode, Newsletter, NewsletterSubscriber
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.core.cache import cache
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.contrib import messages

from django.core.mail import send_mail, send_mass_mail
from django.conf import settings

from django.contrib.auth import login, authenticate
from django.contrib.auth.models import User
from django.db.models import Q
from .forms import ResponseFilterForm

from django.contrib.admin.views.decorators import staff_member_required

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
        advert = self.object
        context['responses'] = Response.objects.filter(responseAdvert=advert)

        user_has_response = False
        if self.request.user.is_authenticated:
            user_has_response = Response.objects.filter(
                responseAdvert=advert,
                responseUser=self.request.user
            ).exists()

        context['user_has_response'] = user_has_response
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


def register(request):
    if request.method == 'POST':
        if 'code' in request.POST:
            return handle_code_verification(request)
        else:
            return handle_user_creation(request)
    else:
        form = RegisterForm()

    return render(request, 'register.html', {'form': form})


def handle_user_creation(request):
    form = RegisterForm(request.POST)
    if form.is_valid():
        user = form.save(commit=False)
        user.is_active = False
        user.save()

        one_time_code = OneTimeCode.create_code_for_user(user)

        send_mail(
            'Код подтверждения регистрации',
            f'Ваш код подтверждения: {one_time_code.code}',
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )

        return render(request, 'register_confirm.html', {
            'user_id': user.id,
            'email': user.email,
        })

    return render(request, 'register.html', {'form': form})


def handle_code_verification(request):
    code = request.POST.get('code')
    user_id = request.POST.get('user_id')

    try:
        user = User.objects.get(id=user_id)
        one_time_code = OneTimeCode.objects.get(user=user)

        if one_time_code.code == code and one_time_code.is_valid():
            user.is_active = True
            user.save()
            one_time_code.delete()

            login(request, user)
            return redirect('adverts_list')
        else:
            return render(request, 'register_confirm.html', {
                'user_id': user_id,
                'email': user.email,
                'error': 'Неверный или устаревший код'
            })

    except (User.DoesNotExist, OneTimeCode.DoesNotExist):
        return redirect('register')

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            from django.contrib.auth import login
            user = form.get_user()
            login(request, user)
            return redirect('adverts_list')
    else:
        form = LoginForm()

    return render(request, 'login.html', {'form': form})


def logout_view(request):
    from django.contrib.auth import logout
    logout(request)
    return redirect('adverts_list')


class ResponseListView(LoginRequiredMixin, ListView):
    model = Response
    template_name = 'responses.html'
    context_object_name = 'responses'
    paginate_by = 10

    def get_queryset(self):
        queryset = Response.objects.filter(
            responseAdvert__author=self.request.user
        ).select_related('responseAdvert', 'responseUser')

        form = ResponseFilterForm(self.request.GET)
        if form.is_valid():
            advert = form.cleaned_data.get('advert')
            status = form.cleaned_data.get('status')

            if advert:
                queryset = queryset.filter(responseAdvert=advert)
            if status:
                queryset = queryset.filter(status=status)

        return queryset.order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = ResponseFilterForm(initial=self.request.GET)
        context['form'].fields['advert'].queryset = Advert.objects.filter(
            author=self.request.user
        )
        return context


@login_required
def accept_response(request, response_id):
    response = get_object_or_404(Response, id=response_id)

    if response.responseAdvert.author != request.user:
        raise Http404("Доступ запрещен")

    response.accept()
    messages.success(request, 'Отклик принят! Пользователь получил уведомление.')
    return redirect('responses')


@login_required
def reject_response(request, response_id):
    response = get_object_or_404(Response, id=response_id)

    if response.responseAdvert.author != request.user:
        raise Http404("Доступ запрещен")

    response.reject()
    messages.success(request, 'Отклик отклонен.')
    return redirect('responses')


@login_required
def delete_response(request, response_id):
    response = get_object_or_404(Response, id=response_id)

    if response.responseAdvert.author != request.user:
        raise Http404("Доступ запрещен")

    response.delete()
    messages.success(request, 'Отклик удален.')
    return redirect('responses')


@staff_member_required
def send_newsletter(request):
    if request.method == 'POST':
        subject = request.POST.get('subject')
        message = request.POST.get('message')

        if subject and message:
            subscribers = NewsletterSubscriber.objects.filter(subscribed=True)
            recipient_list = [subscriber.user.email for subscriber in subscribers if subscriber.user.email]

            if recipient_list:
                newsletter = Newsletter.objects.create(
                    subject=subject,
                    message=message,
                    sent_by=request.user,
                    recipients_count=len(recipient_list)
                )

                email_message = (subject, message, settings.DEFAULT_FROM_EMAIL, recipient_list)

                try:
                    send_mass_mail((email_message,))
                    messages.success(request, f'Рассылка отправлена {len(recipient_list)} подписчикам')
                except Exception as e:
                    newsletter.delete()
                    messages.error(request, f'Ошибка отправки рассылки: {e}')

    return render(request, 'board/newsletter_form.html')
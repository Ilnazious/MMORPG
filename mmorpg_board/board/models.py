from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from ckeditor_uploader.fields import RichTextUploadingField
import random
import string
from django.utils import  timezone
from datetime import timedelta

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    email_confirmed = models.BooleanField(default=False)

    def __str__(self):
        return self.user.username


class Advert(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    TANKS = 'TK'
    HEALERS = 'HL'
    DAMAGE_DEALERS = 'DD'
    MERCHANTS = 'MS'
    GUILD_MASTERS = 'GM'
    QUEST_GIVERS = 'QG'
    BLACKSMITHS = 'BS'
    TANNERS = 'TS'
    POTION_MAKERS = 'PM'
    SPELLMASTERS = 'SM'

    CATEGORY_CHOICES = (
        (TANKS, 'Танки'),
        (HEALERS, 'Хилы'),
        (DAMAGE_DEALERS, 'ДД'),
        (MERCHANTS, 'Торговцы'),
        (GUILD_MASTERS, 'Гилдмастеры'),
        (QUEST_GIVERS, 'Квестгиверы'),
        (BLACKSMITHS, 'Кузнецы'),
        (TANNERS, 'Кожевники'),
        (POTION_MAKERS, 'Зельевары'),
        (SPELLMASTERS, 'Мастера заклинаний'),
    )
    categoryType = models.CharField(max_length=2, choices=CATEGORY_CHOICES, default=TANKS, verbose_name='Категория')
    creationDate = models.DateTimeField(auto_now_add=True)
    title = models.CharField(max_length=128, verbose_name='Заголовок')
    text = RichTextUploadingField(verbose_name='Содержание')

    def __str__(self):
        return self.title

    def get_responses(self):
        """Получить все отклики на объявление"""
        return self.response_set.all()

    def get_pending_responses(self):
        """Получить отклики ожидающие рассмотрения"""
        return self.response_set.filter(status=Response.STATUS_PENDING)


class Response(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Ожидает рассмотрения'),
        (STATUS_ACCEPTED, 'Принят'),
        (STATUS_REJECTED, 'Отклонен'),
    ]
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING, verbose_name='Статус')
    responseAdvert = models.ForeignKey(Advert, on_delete=models.CASCADE)
    responseUser = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Отклик {self.responseUser} на {self.responseAdvert.title}"

    def accept(self):
        """Принять отклик и отправить уведомление"""
        self.status = self.STATUS_ACCEPTED
        self.save()

        if hasattr(self.responseUser, 'email') and self.responseUser.email:
            from django.core.mail import send_mail
            from django.conf import settings

            send_mail(
                'Ваш отклик принят!',
                f'Ваш отклик на объявление "{self.responseAdvert.title}" был принят.',
                settings.DEFAULT_FROM_EMAIL,
                [self.responseUser.email],
                fail_silently=False,
            )

    def reject(self):
        """Отклонить отклик"""
        self.status = self.STATUS_REJECTED
        self.save()

    def save(self, *args, **kwargs):
        if self.pk:
            try:
                old_instance = Response.objects.get(pk=self.pk)
                self._old_status = old_instance.status
            except Response.DoesNotExist:
                self._old_status = None
        super().save(*args, **kwargs)


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()

# Модель для одноразовых кодов
class OneTimeCode(models.Model):
    user= models.OneToOneField(User, on_delete=models.CASCADE)
    code= models.CharField(max_length=6)
    created_at= models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}: {self.code}"

    def is_valid(self):
        return timezone.now() < self.created_at + timedelta(minutes=10)

    @classmethod
    def generate_code(cls):
        return ''.join(random.choices(string.digits, k=6))

    @classmethod
    def create_code_for_user(cls, user):
        cls.objects.filter(user=user).delete()

        code = cls.generate_code()
        return cls.objects.create(user=user, code=code)

#  Модели для рассылок
class Newsletter(models.Model):
    subject = models.CharField(max_length=200)
    message = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)
    sent_by = models.ForeignKey(User, on_delete=models.CASCADE)
    recipients_count = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.subject} ({self.sent_at.date()})"


class NewsletterSubscriber(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    subscribed = models.BooleanField(default=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    unsubscribed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} - {'Subscribed' if self.subscribed else 'Unsubscribed'}"
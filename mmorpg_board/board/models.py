from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from ckeditor_uploader.fields import RichTextUploadingField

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


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
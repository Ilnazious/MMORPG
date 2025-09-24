# board/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from .models import Response, NewsletterSubscriber, Advert, User
from django.core.mail import send_mass_mail
from django.contrib.auth.models import User


@receiver(post_save, sender=Response)
def send_response_notification(sender, instance, created, **kwargs):
    if created:
        advert = instance.responseAdvert
        response_author = instance.responseUser
        advert_author = advert.author

        subject = f'Новый отклик на ваше объявление: {advert.title}'

        html_message = render_to_string('email/response_notification.html', {
            'advert_author': advert_author,
            'response_author': response_author,
            'advert': advert,
            'response': instance,
            'site_url': 'http://127.0.0.1:8000'
        })

        plain_message = f'''
Пользователь {response_author.username} оставил отклик на ваше объявление "{advert.title}".

Текст отклика: {instance.text}

Посмотреть все отклики: http://127.0.0.1:8000/advert/{advert.id}/
'''

        try:
            send_mail(
                subject,
                plain_message,
                settings.DEFAULT_FROM_EMAIL,
                [advert_author.email],
                html_message=html_message,
                fail_silently=False,
            )
        except Exception as e:
            print(f"Error sending email: {e}")


@receiver(post_save, sender=User)
def create_newsletter_subscription(sender, instance, created, **kwargs):
    if created:
        NewsletterSubscriber.objects.get_or_create(
            user=instance,
            defaults={'subscribed': True}
        )


@receiver(post_save, sender=Response)
def send_response_status_notification(sender, instance, **kwargs):
    if not kwargs.get('created'):
        old_status = getattr(instance, '_old_status', None)
        if old_status != instance.status:
            subject = f'Статус вашего отклика изменен'

            html_message = render_to_string('email/response_status_update.html', {
                'response': instance,
                'old_status': old_status,
                'new_status': instance.status,
                'site_url': 'http://127.0.0.1:8000'
            })

            plain_message = f'''
Статус вашего отклика на объявление "{instance.responseAdvert.title}" изменен.

Было: {instance.get_status_display() if old_status else 'Новый'}
Стало: {instance.get_status_display()}

Посмотреть отклик: http://127.0.0.1:8000/advert/{instance.responseAdvert.id}/
'''

            try:
                send_mail(
                    subject,
                    plain_message,
                    settings.DEFAULT_FROM_EMAIL,
                    [instance.responseUser.email],
                    html_message=html_message,
                    fail_silently=False,
                )
            except Exception as e:
                print(f"Error sending status email: {e}")


@receiver(post_save, sender=Response)
def save_old_status(sender, instance, **kwargs):
    if instance.pk:
        try:
            old_instance = Response.objects.get(pk=instance.pk)
            instance._old_status = old_instance.status
        except Response.DoesNotExist:
            instance._old_status = None
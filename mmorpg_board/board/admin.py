from django.contrib import admin

# Register your models here.

from django.contrib import admin
from .models import Advert, Profile

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'email_confirmed']
    list_filter = ['email_confirmed']
    search_fields = ['user__username', 'user__email']

@admin.register(Advert)
class AdvertAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'categoryType', 'creationDate']
    list_filter = ['categoryType', 'creationDate']
    search_fields = ['title', 'author__username']

    fields = ['title', 'author', 'categoryType', 'text']
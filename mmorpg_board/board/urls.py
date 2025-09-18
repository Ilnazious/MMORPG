from django.urls import path
from . import views

# app_name = 'board'

urlpatterns = [
    path('', views.AdvertsList.as_view(), name='adverts_list'),
    path('advert/<int:pk>/', views.AdvertDetail.as_view(), name='advert_detail'),

    path('advert/create/', views.AdvertCreateView.as_view(), name='advert_create'),
    path('advert/<int:pk>/edit/', views.AdvertUpdateView.as_view(), name='advert_update'),
    path('advert/<int:pk>/delete', views.AdvertDeleteView.as_view(), name='advert_delete'),
]
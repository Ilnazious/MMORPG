from django.urls import path
from . import views

# app_name = 'board'

urlpatterns = [
    path('', views.AdvertsList.as_view(), name='adverts_list'),
    path('advert/<int:pk>/', views.AdvertDetail.as_view(), name='advert_detail'),
    path('advert/<int:advert_id>/response/', views.add_response, name='add_response'),

    path('advert/create/', views.AdvertCreateView.as_view(), name='advert_create'),
    path('advert/<int:pk>/edit/', views.AdvertUpdateView.as_view(), name='advert_update'),
    path('advert/<int:pk>/delete', views.AdvertDeleteView.as_view(), name='advert_delete'),

    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('responses/', views.ResponseListView.as_view(), name='responses'),
    path('response/<int:response_id>/accept/', views.accept_response, name='accept_response'),
    path('response/<int:response_id>/reject/', views.reject_response, name='reject_response'),
    path('response/<int:response_id>/delete/', views.delete_response, name='delete_response'),
]
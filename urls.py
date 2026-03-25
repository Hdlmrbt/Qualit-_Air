# airquality/urls.py
from django.urls import path
from . import views


urlpatterns = [
    path('', views.acceuil, name='acceuil'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path("add-to-favorites/", views.add_to_favorites, name="add_to_favorites"),
    path('historique-recherche/', views.historique_meteo_view, name='historique_recherche'),
    path('map/',views.map_view, name='map'),
    path('profil/', views.profil_view, name='profil'),
    path('weather/', views.weather_view, name='weather'),
    path('recherche-qualite/', views.recherche_qualite_view, name='recherche_qualite'),
]
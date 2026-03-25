from django.shortcuts import render
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from django.db.models import Count
from django.utils import timezone
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
import requests
from .models import UserProfile
from .models import RechercheUtilisateur
from collections import Counter
import statistics
from django.db.models import Count, Avg
from django.contrib import messages
from .models import Meteo, Prevision, Pollution, AlerteMeteo, VilleFavorite


API_KEY = '055b7fe3ce51be3ca57e757e2bee533a'  # Ton API key OpenWeatherMap


def login_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('/weather')  
        else:
            return render(request, 'airquality/login.html', {
                'error': "Nom d'utilisateur ou mot de passe incorrect."
            })
    else:
        return render(request, 'airquality/login.html')
    
def register_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        telephone = request.POST.get('telephone')
        ville = request.POST.get('ville')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')

        # Vérifications simples
        if password1 != password2:
            return render(request, 'register.html', {'error': "Les mots de passe ne correspondent pas."})

        if User.objects.filter(username=username).exists():
            return render(request, 'register.html', {'error': "Ce nom d'utilisateur est déjà pris."})

        if User.objects.filter(email=email).exists():
            return render(request, 'register.html', {'error': "Cet email est déjà utilisé."})

        # Création de l'utilisateur Django
        user = User.objects.create_user(username=username, email=email, password=password1)
        user.save()

        # Création du profil utilisateur lié
        profile = UserProfile(user=user, telephone=telephone, ville=ville)
        profile.save()

        # Connexion automatique
        login(request, user)

        # Redirection vers la page d'accueil (à adapter)
        return redirect('/login')

    return render(request, 'airquality/register.html')

def logout_view(request):
    logout(request)
    return redirect('/') 

@login_required
def profil_view(request):
    user = request.user
    profile, created = UserProfile.objects.get_or_create(user=user)

    if request.method == 'POST':
        # Mise à jour du username et email
        user.username = request.POST.get('username', '')
        user.email = request.POST.get('email', '')

        # Mise à jour des champs UserProfile
        profile.telephone = request.POST.get('telephone', '')
        profile.ville = request.POST.get('ville', '')

        user.save()
        profile.save()
        messages.success(request, "Profil mis à jour avec succès.")
        return redirect('profil')

    context = {
        'user': user,
        'profile': profile
    }
    return render(request, 'airquality/profil.html', context)



@login_required
def weather_view(request):
    user = request.user
    weather_data = None
    forecast_data = None
    air_pollution = None
    alerts = None
    error = None
    favorites_data = []

    # Récupération des statistiques pour les graphiques
    meteo_qs = (
        Meteo.objects
             .filter(utilisateur=user)
             .select_related('pollution')
             .prefetch_related('previsions', 'alertes')
             .order_by('-date_recherche')
    )

    # Statistiques des villes
    villes_stats = (
        meteo_qs.values("ville")
                .annotate(count=Count("id"))
                .order_by("-count")
    )
    villes = [v["ville"] for v in villes_stats]
    nb_recherches = [v["count"] for v in villes_stats]

    # Statistiques AQI par ville
    aqi_par_ville = (
        meteo_qs.values("ville")
                .annotate(aqi_moyen=Avg("pollution__aqi"))
                .filter(aqi_moyen__isnull=False)
                .order_by("-aqi_moyen")
    )
    villes_aqi = [v["ville"] for v in aqi_par_ville]
    aqi_moyens = [round(v["aqi_moyen"], 2) for v in aqi_par_ville]

    # Récupération des villes favorites
    for fav in VilleFavorite.objects.filter(user=user):
        api_key = "bfb3ff7bcdd2e662fc729c97011b81d5"
        
        # Appel météo pour chaque ville favorite
        weather_url = f"https://api.openweathermap.org/data/2.5/weather?q={fav.ville}&appid={api_key}&units=metric&lang=fr"
        weather_res = requests.get(weather_url)
        
        if weather_res.status_code == 200:
            weather_json = weather_res.json()
            lat = weather_json['coord']['lat']
            lon = weather_json['coord']['lon']
            
            # Appel qualité de l'air
            pollution_url = f"https://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={api_key}"
            pollution_res = requests.get(pollution_url)
            
            if pollution_res.status_code == 200:
                pollution_json = pollution_res.json()
                aqi = pollution_json['list'][0]['main']['aqi'] if pollution_json.get('list') else None
                
                temperature = weather_json.get('main', {}).get('temp')
                description = weather_json.get('weather', [{}])[0].get('description')
                humidite = weather_json.get('main', {}).get('humidity')
                vent = weather_json.get('wind', {}).get('speed')

                favorites_data.append({
                    "ville": fav.ville,
                    "aqi": aqi,
                    "temperature": temperature,
                    "description": description,
                    "humidite": humidite,
                    "vent": vent,
                })

    if request.method == "POST":
        city = request.POST.get("city")
        api_key = "bfb3ff7bcdd2e662fc729c97011b81d5"

        # 1. Appel météo actuelle
        weather_url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric&lang=fr"
        weather_res = requests.get(weather_url)

        if weather_res.status_code == 200:
            weather_data = weather_res.json()
            lat = weather_data['coord']['lat']
            lon = weather_data['coord']['lon']

            # 2. Appel prévisions
            forecast_url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={api_key}&units=metric&lang=fr"
            forecast_res = requests.get(forecast_url)
            if forecast_res.status_code == 200:
                forecast_data = forecast_res.json()

            # 3. Appel pollution
            pollution_url = f"https://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={api_key}"
            pollution_res = requests.get(pollution_url)
            if pollution_res.status_code == 200:
                air_pollution = pollution_res.json()

            # 4. Appel alertes
            alerts_url = f"https://api.openweathermap.org/data/2.5/onecall?lat={lat}&lon={lon}&exclude=current,minutely,hourly,daily&appid={api_key}"
            alerts_res = requests.get(alerts_url)
            if alerts_res.status_code == 200:
                alerts_data = alerts_res.json()
                alerts = alerts_data.get('alerts', [])

            # Sauvegarde des données
            meteo = Meteo.objects.create(
                utilisateur=user,
                ville=city,
                temperature=weather_data['main']['temp'],
                description=weather_data['weather'][0]['description'],
                date_recherche=timezone.now()
            )

            if air_pollution and 'list' in air_pollution:
                pollution = Pollution.objects.create(
                    meteo=meteo,
                    aqi=air_pollution['list'][0]['main']['aqi'],
                    composants=json.dumps(air_pollution['list'][0]['components'])
                )

            if forecast_data:
                for prev in forecast_data['list'][:5]:  # Limite aux 5 premières prévisions
                    Prevision.objects.create(
                        meteo=meteo,
                        temperature=prev['main']['temp'],
                        description=prev['weather'][0]['description'],
                        date_prevision=prev['dt_txt']
                    )

            if alerts:
                for alert in alerts:
                    AlerteMeteo.objects.create(
                        meteo=meteo,
                        evenement=alert.get('event', 'Alerte'),
                        description=alert.get('description', '')
                    )

        else:
            error = "Ville non trouvée ou erreur API"

    return render(request, "airquality/meteo.html", {
        "weather": weather_data,
        "forecast": forecast_data,
        "pollution": air_pollution,
        "alerts": alerts,
        "error": error,
        "favorites_data": favorites_data,
        "searched_city": request.POST.get("city") if request.method == "POST" else None,
        "is_favorite": VilleFavorite.objects.filter(user=user, ville=request.POST.get("city")).exists() if request.method == "POST" else False,
        # Ajout des données pour les graphiques
        "villes": json.dumps(villes),
        "nb_recherches": json.dumps(nb_recherches),
        "villes_aqi": json.dumps(villes_aqi),
        "aqi_moyens": json.dumps(aqi_moyens),
    })

@login_required
def add_to_favorites(request):
    if request.method == "POST":
        ville = request.POST.get("ville")
        VilleFavorite.objects.get_or_create(user=request.user, ville=ville)
    return redirect("weather")  # ou le nom URL de ta page météo

@login_required
def historique_meteo_view(request):
    meteo_qs = (
        Meteo.objects
             .filter(utilisateur=request.user)
             .select_related('pollution')
             .prefetch_related('previsions', 'alertes')
             .order_by('-date_recherche')
    )

    historiques = []
    for meteo in meteo_qs:
        pollution = getattr(meteo, 'pollution', None)
        aqi = "-"
        polluants_dict = {}

        if pollution:
            aqi = pollution.aqi
            try:
                polluants_dict = pollution.get_composants()
            except Exception:
                polluants_dict = {}

        historiques.append({
            "date":        meteo.date_recherche,
            "ville":       meteo.ville,
            "description": meteo.description,
            "temperature": meteo.temperature,
            "aqi":         aqi,
            "polluants":   polluants_dict,
            "alertes":     [a.evenement for a in meteo.alertes.all()],
        })

    villes_stats = (
        meteo_qs.values("ville")
                .annotate(count=Count("id"))
                .order_by("-count")
    )
    villes = [v["ville"] for v in villes_stats]
    nb_recherches = [v["count"] for v in villes_stats]

    aqi_par_ville = (
        meteo_qs.values("ville")
                .annotate(aqi_moyen=Avg("pollution__aqi"))
                .filter(aqi_moyen__isnull=False)
                .order_by("-aqi_moyen")
    )
    villes_aqi = [v["ville"] for v in aqi_par_ville]
    aqi_moyens = [round(v["aqi_moyen"], 2) for v in aqi_par_ville]

    context = {
        "historiques": historiques,
        "villes": json.dumps(villes),
        "nb_recherches": json.dumps(nb_recherches),
        "villes_aqi": json.dumps(villes_aqi),
        "aqi_moyens": json.dumps(aqi_moyens),
    }

    return render(request, "airquality/historique_recherche.html", context)

def map_view(request):
    context = {
        'lat': 33.9716,  # Coordonnées du Maroc
        'lon': -6.8498,  # Coordonnées du Maroc
        'zoom': 6,  # Zoom pour voir le Maroc
        'waqi_token': '7f9fe0675ec5f723369b637e43e74c94236a724c'  # Token WAQI
    }
    return render(request, 'airquality/map.html', context)




def acceuil(request):
    return render(request,"airquality/acceuil.html")


# Vue pour récupérer et afficher les données de qualité de l'air pour une ville donnée
def fetch_air_quality_by_city(request):
    if request.method == 'GET':
        city = request.GET.get('city')  # Récupère la ville depuis l'URL
        if not city:
            return JsonResponse({'error': 'Ville non spécifiée'}, status=400)

        try:
            # Récupération des coordonnées de la ville via OpenWeatherMap API
            coord_response = requests.get(f'http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=1&appid={API_KEY}')
            coord_data = coord_response.json()

            if not coord_data:
                return JsonResponse({'error': 'Ville introuvable'}, status=404)

            lat, lon = coord_data[0]['lat'], coord_data[0]['lon']

            # Récupération des données de qualité de l'air avec les coordonnées
            air_quality_response = requests.get(f'http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={API_KEY}')
            air_quality_data = air_quality_response.json()

            if not air_quality_data.get('list'):
                return JsonResponse({'error': 'Données de pollution introuvables'}, status=404)

            pollutants = air_quality_data['list'][0]['components']
            aqi = air_quality_data['list'][0]['main']['aqi']
            status = 'Bon' if aqi == 1 else 'Modéré' if aqi == 2 else 'Mauvais'

            return JsonResponse({
                'city': city,
                'pollutants': pollutants,
                'aqi': aqi,
                'status': status
            })

        except Exception as e:
            return JsonResponse({'error': f'Erreur lors de la récupération des données: {str(e)}'}, status=500)

    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)





@login_required
def recherche_qualite_view(request):
    error = None
    weather_data = None
    forecast_data = None
    air_pollution = None
    alerts = None

    if request.method == "POST":
        city = request.POST.get("city")
        api_key = "bfb3ff7bcdd2e662fc729c97011b81d5"

        # 1. Appel météo actuelle
        weather_url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric&lang=fr"
        weather_res = requests.get(weather_url)

        if weather_res.status_code == 200:
            weather_data = weather_res.json()
            lat = weather_data['coord']['lat']
            lon = weather_data['coord']['lon']

            # 2. Appel prévisions
            forecast_url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={api_key}&units=metric&lang=fr"
            forecast_res = requests.get(forecast_url)
            if forecast_res.status_code == 200:
                forecast_data = forecast_res.json()

            # 3. Appel pollution
            pollution_url = f"https://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={api_key}"
            pollution_res = requests.get(pollution_url)
            if pollution_res.status_code == 200:
                air_pollution = pollution_res.json()

            # 4. Appel alertes
            alerts_url = f"https://api.openweathermap.org/data/2.5/onecall?lat={lat}&lon={lon}&exclude=current,minutely,hourly,daily&appid={api_key}"
            alerts_res = requests.get(alerts_url)
            if alerts_res.status_code == 200:
                alerts_data = alerts_res.json()
                alerts = alerts_data.get('alerts', [])

            # Sauvegarde des données avec l'humidité et le vent
            meteo = Meteo.objects.create(
                utilisateur=request.user,
                ville=city,
                temperature=weather_data['main']['temp'],
                description=weather_data['weather'][0]['description'],
                humidite=weather_data['main']['humidity'],  # Ajout de l'humidité
                vent=weather_data['wind']['speed'],  # Ajout du vent
                date_recherche=timezone.now()
            )

            if air_pollution and 'list' in air_pollution:
                pollution = Pollution.objects.create(
                    meteo=meteo,
                    aqi=air_pollution['list'][0]['main']['aqi'],
                    composants_json=json.dumps(air_pollution['list'][0]['components'])
                )

            if forecast_data:
                for prev in forecast_data['list'][:5]:  # Limite aux 5 premières prévisions
                    Prevision.objects.create(
                        meteo=meteo,
                        temperature=prev['main']['temp'],
                        description=prev['weather'][0]['description'],
                        date_heure=prev['dt_txt']
                    )

            if alerts:
                for alert in alerts:
                    AlerteMeteo.objects.create(
                        meteo=meteo,
                        evenement=alert.get('event', 'Alerte'),
                        description=alert.get('description', '')
                    )

        else:
            error = "Ville non trouvée ou erreur API"

    return render(request, "airquality/recherche_qualite.html", {
        "weather": weather_data,
        "forecast": forecast_data,
        "pollution": air_pollution,
        "alerts": alerts,
        "error": error,
        "searched_city": request.POST.get("city") if request.method == "POST" else None,
        "is_favorite": VilleFavorite.objects.filter(user=request.user, ville=request.POST.get("city")).exists() if request.method == "POST" else False,
    })

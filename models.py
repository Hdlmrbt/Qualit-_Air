from django.db import models
from django.contrib.auth.models import User
import json
from django.db.models import TextField

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    telephone = models.CharField(max_length=20)
    ville = models.CharField(max_length=100)



class Meteo(models.Model):
    utilisateur = models.ForeignKey(User, on_delete=models.CASCADE)
    ville = models.CharField(max_length=100)
    description = models.CharField(max_length=255)
    temperature = models.FloatField()
    humidite = models.IntegerField()
    vent = models.FloatField()
    date_recherche = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Météo à {self.ville} ({self.date_recherche.strftime('%Y-%m-%d %H:%M')})"

class Prevision(models.Model):
    meteo = models.ForeignKey(Meteo, on_delete=models.CASCADE, related_name='previsions')
    date_heure = models.DateTimeField()
    description = models.CharField(max_length=255)
    temperature = models.FloatField()

    def __str__(self):
        return f"Prévision {self.date_heure} - {self.temperature}°C"

class AlerteMeteo(models.Model):
    meteo = models.ForeignKey(Meteo, on_delete=models.CASCADE, related_name='alertes')
    evenement = models.CharField(max_length=255)
    description = models.TextField()

    def __str__(self):
        return f"Alerte : {self.evenement}"

class Pollution(models.Model):
    meteo = models.OneToOneField(Meteo, on_delete=models.CASCADE, related_name='pollution')
    aqi = models.IntegerField()
    composants_json = models.TextField(blank=True)  # JSON des composants polluants

    def set_composants(self, data_dict):
        self.composants_json = json.dumps(data_dict)

    def get_composants(self):
        try:
            return json.loads(self.composants_json)
        except:
            return {}

    def __str__(self):
        return f"Pollution AQI : {self.aqi} pour {self.meteo.ville}"
    
    
class VilleFavorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    ville = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.user.username} - {self.ville}"
    
    # stocker les recherches     
class RechercheUtilisateur(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    ville = models.CharField(max_length=100)
    aqi = models.IntegerField()
    polluant_dominant = models.CharField(max_length=50)
    polluants_mesures = TextField(blank=True)  # on stockera un JSON string
    date_recherche = models.DateTimeField(auto_now_add=True)

    def set_polluants(self, data_dict):
        self.polluants_mesures = json.dumps(data_dict)

    def get_polluants(self):
        try:
            return json.loads(self.polluants_mesures)
        except:
            return {}

    def __str__(self):
        return f"{self.ville} - AQI: {self.aqi} ({self.user.username})"

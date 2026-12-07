from django import forms
from .models import GrupoPorra
from .models import Pronostico

#Formulario para crear un nuevo grupo de porra.
class GrupoPorraForm(forms.ModelForm):
    class Meta:
        model = GrupoPorra
        fields = ["nombre", "descripcion"]

#Formulario para registrar pronosticos
class PronosticoForm(forms.ModelForm):
    class Meta:
        model = Pronostico
        fields = ["goles_local", "goles_visitante"]
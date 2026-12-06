from django import forms
from .models import GrupoPorra

#Formulario para crear un nuevo grupo de porra.
class GrupoPorraForm(forms.ModelForm):
    class Meta:
        model = GrupoPorra
        fields = ["nombre", "descripcion"]

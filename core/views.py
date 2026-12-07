from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.http import HttpResponseForbidden


from .forms import GrupoPorraForm, PronosticoForm
from .models import GrupoPorra, Partido, Pronostico




"""
UserCreationForm es un formulario incorporado de Django que proporciona una forma de crear nuevos usuarios.
La función registro maneja la lógica para registrar un nuevo usuario. Si la solicitud es un POST
, se crea un formulario con los datos enviados. Si el formulario es válido, se guarda el nuevo usuario y se inicia sesión automáticamente.
Luego, se redirige al usuario a la página de inicio. Si la solicitud no es
 un POST, se crea un formulario vacío y se renderiza la plantilla de registro.
"""

# Create your views here.

def registro(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            return redirect("/")
    else:
        form = UserCreationForm()
    return render(request, "registration/registro.html", {"form": form})

"""
Incorporamos restricciones con @login_required para que 
solo los usuarios autenticados puedan acceder a ciertas vistas.
"""

#Grupos en los que participa el usuario ordenados por fecha de creación.
@login_required
def inicio(request):
    grupos = GrupoPorra.objects.filter(miembros=request.user).order_by("fecha_creacion")
    return render(request, "core/inicio.html", {"grupos": grupos})

#Vista para crear un nuevo grupo de porra.
@login_required
def crear_grupo(request):
    if request.method == "POST":
        form = GrupoPorraForm(request.POST)
        if form.is_valid():
            #Crea el objeto del grupo sin guardarlo en la base de datos aún (commit=False)
            grupo = form.save(commit=False)
            grupo.creador = request.user
            #Guardamos el grupo en la base de datos
            grupo.save()
            grupo.miembros.add(request.user)  # Agregar al creador como miembro del grupo
            return redirect("inicio")
    else:
        form = GrupoPorraForm()
    
    return render(request, "core/crear_grupo.html", {"form": form})

#Vista para mostrar los detalles de un grupo específico.
@login_required
def detalle_grupo(request, pk):
    #Busamos el grupo por su ID (404 si no se encuentra)
    grupo = get_object_or_404(GrupoPorra, pk=pk)

    #Control de acceso para que sólo miembros o creador puedan ver el grupo
    if request.user not in grupo.miembros.all() and grupo.creador != request.user:
        return HttpResponseForbidden("No tienes permiso para ver este grupo.")

    #Identificamos el partido y el pronóstico del usuario actual para ese partido.
    if request.method == "POST":
        partido = get_object_or_404(Partido, pk=request.POST.get("partido_id"))
        form = PronosticoForm(request.POST)

        if form.is_valid():
            Pronostico.objects.update_or_create(
                usuario=request.user,
                grupo=grupo,
                partido=partido,
                defaults={
                    "goles_local": form.cleaned_data["goles_local"],
                    "goles_visitante": form.cleaned_data["goles_visitante"],
                },
            )
            return redirect("detalle_grupo", pk=grupo.pk)
    else:
        form = PronosticoForm()


    miembros = grupo.miembros.all()
    partidos = Partido.objects.all()

    #Diccionario que mapea el ID del partido a su pronóstico correspondiente para el usuario actual.
    pronosticos_usuario = {
        p.partido_id: p
        for p in Pronostico.objects.filter(grupo=grupo, usuario=request.user)
    }

    return render(
        request,
        "core/detalle_grupo.html",
        {"grupo": grupo, "miembros": miembros, "partidos": partidos, "pronosticos_usuario": pronosticos_usuario, "form": form},
    )

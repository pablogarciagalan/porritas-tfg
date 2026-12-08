from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.http import HttpResponseForbidden
from datetime import timedelta
from django.utils import timezone


from .forms import GrupoPorraForm, PronosticoForm
from .models import GrupoPorra, Partido, Pronostico

#Importamos el modelo de usuario para poder trabajar con él en nuestras vistas.
User = get_user_model()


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

#Para puntuar, creamos un sistema que asigne L si gana el local, y V si gana el visitante (else E)
def _signo_resultado(goles_local, goles_visitante):
    if goles_local > goles_visitante:
        return "L"
    elif goles_local < goles_visitante:
        return "V"
    else:
        return "E"

def calcular_puntos_pronostico(pronostico, partido):

    if partido.goles_local is None or partido.goles_visitante is None:
        return 0  # No se puede calcular puntos si el partido no tiene resultado

    if (
        pronostico.goles_local == partido.goles_local
        and pronostico.goles_visitante == partido.goles_visitante
    ):
        return 3  # Acierto exacto

    signo_real = _signo_resultado(partido.goles_local, partido.goles_visitante)
    signo_pronostico = _signo_resultado(
        pronostico.goles_local, pronostico.goles_visitante
    )

    if signo_real == signo_pronostico:
        return 1  # Acierto de signo

    return 0  # Pronóstico incorrecto

#Sistema para cerrar los pronósticos 1 hora antes del inicio del partido.
def pronosticos_cerrados(partido):
    if not partido.fecha_hora:
        return False
    hora_cierre = partido.fecha_hora - timedelta(hours=1)
    return timezone.now() >= hora_cierre

# Vista para mostrar los detalles de un grupo específico.
@login_required
def detalle_grupo(request, pk):
    # Buscamos el grupo por su ID (404 si no se encuentra)
    grupo = get_object_or_404(GrupoPorra, pk=pk)

    # Control de acceso para que sólo miembros o creador puedan ver el grupo
    if request.user not in grupo.miembros.all() and grupo.creador != request.user:
        return HttpResponseForbidden("No tienes permiso para ver este grupo.")

    # Inicializamos el formulario vacío por defecto (se usará en GET o si no aplica POST)
    form = PronosticoForm()

    # Identificamos qué acción se envió en la petición POST (invitar miembro o guardar pronóstico).
    if request.method == "POST":
        accion = request.POST.get("accion")

        # Añade un usuario existente al grupo por su nombre de usuario
        if accion == "invitar_miembro":
            username = request.POST.get("username", "").strip()
            usuario_invitado = User.objects.filter(username__iexact=username).first()

            if not usuario_invitado:
                messages.error(request, f"No existe ningún usuario llamado '{username}'.")
            elif usuario_invitado in grupo.miembros.all() or grupo.creador == usuario_invitado:
                messages.info(request, f"'{usuario_invitado.username}' ya forma parte del grupo.")
            else:
                grupo.miembros.add(usuario_invitado)
                messages.success(request, f"Se ha añadido a '{usuario_invitado.username}' al grupo.")

            return redirect("detalle_grupo", pk=grupo.pk)

        # Identificamos el partido y guardamos/actualizamos el pronóstico si aún no cerró el plazo (1h antes).
        if accion == "guardar_pronostico":
            partido = get_object_or_404(Partido, pk=request.POST.get("partido_id"))

            # Si falta 1 hora o menos para el inicio del partido, bloqueamos cambios en el pronóstico
            if pronosticos_cerrados(partido):
                messages.warning(
                    request,
                    "El plazo para guardar pronósticos para este partido ha finalizado. No se pueden realizar cambios.",
                )
                return redirect("detalle_grupo", pk=grupo.pk)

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

    miembros = grupo.miembros.all()
    partidos = Partido.objects.all()

    # Lista con los IDs de partidos cuyo plazo ya cerró (1 hora antes de su inicio)
    partidos_cerrados_ids = [
        partido.id for partido in partidos if pronosticos_cerrados(partido)
    ]

    # Diccionario que mapea el ID del partido a su pronóstico correspondiente para el usuario actual.
    pronosticos_usuario = {
        p.partido_id: p
        for p in Pronostico.objects.filter(grupo=grupo, usuario=request.user)
    }

    # Cálculo de puntuación acumulada para cada miembro del grupo
    participantes_dict = {m.pk: m for m in miembros}  # Creamos un diccionario para almacenar los miembros del grupo por su ID
    participantes_dict[grupo.creador.pk] = grupo.creador  # Aseguramos que el creador esté incluido

    # Diccionario para almacenar los puntos de cada usuario
    puntos_por_usuario = {user_id: 0 for user_id in participantes_dict}
    # Iteramos sobre todos los pronósticos del grupo para calcular los puntos de cada usuario
    pronosticos_grupo = Pronostico.objects.filter(grupo=grupo).select_related("usuario", "partido")

    # Bucle para calcular los puntos de cada pronóstico y sumarlos al total del usuario correspondiente
    for pronostico in pronosticos_grupo:
        if pronostico.usuario_id in puntos_por_usuario:
            puntos_por_usuario[pronostico.usuario_id] += calcular_puntos_pronostico(
                pronostico, pronostico.partido
            )

    # En clasificacion = sorted(...) se crea una lista de diccionarios, donde cada diccionario representa a un usuario y sus puntos acumulados.
    clasificacion = sorted(
        [
            {
                "usuario": participantes_dict[user_id],
                "puntos": puntos,
            }
            for user_id, puntos in puntos_por_usuario.items()
        ],
        # Ordenamos la lista de diccionarios por puntos (de mayor a menor) y, en caso de empate, por nombre de usuario en minúsculas.
        key=lambda fila: (-fila["puntos"], fila["usuario"].username.lower()),
    )

    return render(
        request,
        "core/detalle_grupo.html",
        {
            "grupo": grupo,
            "miembros": miembros,
            "partidos": partidos,
            "partidos_cerrados_ids": partidos_cerrados_ids,
            "pronosticos_usuario": pronosticos_usuario,
            "form": form,
            "clasificacion": clasificacion,
        },
    )
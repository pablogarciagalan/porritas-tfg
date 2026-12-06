"""
Los modelos de la aplicación core representan las entidades principales del sistema, 
como los grupos de porra y los partidos de fútbol.
"""

from django.db import models
from django.conf import settings

# Create your models here.

"""
Modelo para representar un grupo de la porra. Los grupos tienen un nombre,
un nombre, uncreador y una descripción.

El creador  (relación muchos a uno) es un usuario que ha creado el grupo.
Si se borra el usuario, se borrarán todos los grupos que haya creado.
related_name='grupos_creados' permite acceder a los grupos creados por un usuario
desde el modelo de usuario con user.grupos_creados.all()
"""
class GrupoPorra(models.Model):
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    creador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='grupos_creados'
    )

    """
    miembros (relación muchos a muchos) son los usuarios que forman parte del grupo.
    related_name='grupos_porra' permite acceder a los grupos a los que pertenece un
    usuario desde el modelo de usuario con user.grupos_porra.all()
    blank=True permite que un grupo pueda crearse sin miembros.
    """
    miembros = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="grupos_porra",
        blank=True,
    )

    # La fecha de creación del grupo se establece automáticamente al crear el grupo.
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    # Define cómo se muestra el objeto como texto, en este caso se mostrará el nombre del grupo.
    def __str__(self):
        return self.nombre

"""
Modelo para representar un partido de fútbol. Los partidos tienen un equipo local,
un equipo visitante, una fecha y hora, y los goles de cada equipo.
"""
class Partido (models.Model):
    equipo_local = models.CharField(max_length=100)
    equipo_visitante = models.CharField(max_length=100)
    fecha_hora = models.DateTimeField()
    goles_local = models.PositiveIntegerField(null=True, blank=True)
    goles_visitante = models.PositiveIntegerField(null=True, blank=True)

    """
    class Meta define el ordenamiento por defecto de los objetos Partido. En este caso,
    se ordenarán por fecha y hora de manera ascendente.
    """
    class Meta:
        ordering = ['fecha_hora']
    
    def __str__(self):
        return f"{self.equipo_local} vs {self.equipo_visitante}"

"""
Modelo para representar un pronóstico de un partido de fútbol. Los pronósticos tienen un usuario,
un grupo, un partido, y los goles pronosticados para cada equipo.
"""
class Pronostico(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='pronosticos'
    )
    grupo = models.ForeignKey(
        GrupoPorra,
        on_delete=models.CASCADE,
        related_name='pronosticos'
    )
    partido = models.ForeignKey(
        Partido,
        on_delete=models.CASCADE,
        related_name='pronosticos'
    )
    goles_local = models.PositiveIntegerField()
    goles_visitante = models.PositiveIntegerField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    """
    class Meta define que un usuario solo puede hacer un pronóstico por partido en un grupo.
    """
    class Meta: 
        unique_together = ('usuario', 'grupo', 'partido')

    def __str__(self):
        return (
            f"{self.usuario} - {self.partido}:"
            f" {self.goles_local}-{self.goles_visitante} ({self.grupo})"    
        )
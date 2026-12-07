"""
URL configuration for porritas project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

"""
Aquí configuraremos la conexión de las URLs de la App.
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from core import views as core_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", core_views.inicio, name="inicio"),
    path("grupos/nuevo/", core_views.crear_grupo, name="crear_grupo"),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("registro/", core_views.registro, name="registro"),
    path("grupos/<int:pk>/", core_views.detalle_grupo, name="detalle_grupo"),
]

from django.contrib import admin
from django.urls import include, path
from propiedades.views import home

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    path('propiedades/', include('propiedades.urls')),
    path('zonas/', include('zonas.urls')),
    path('usuarios/', include('usuarios.urls')),
    path('', home, name='home'),
]

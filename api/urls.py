# api/urls.py
from django.urls import path
from core import views as core_views
from . import views as api_views

urlpatterns = [
    # ====================== VISTAS PÚBLICAS ======================
    path('', core_views.home, name='home'),
    path('mapa/', core_views.mapa_view, name='mapa'),
    path('rutas/', core_views.rutas_view, name='rutas'),
    path('planificar/', core_views.planificar_ruta, name='planificar-ruta'),
    path('incidencias/', core_views.incidencias_view, name='incidencias'),
    path('reportes/', core_views.reportes_view, name='reportes'),

    # ====================== GESTIÓN ======================
    path('gestion/rutas-unidades/', core_views.gestion_rutas_unidades, name='gestion-rutas-unidades'),
    path('gestion/unidades/', core_views.gestion_unidades, name='gestion-unidades'),
    path('gestion/paraderos/', core_views.gestion_paraderos, name='gestion-paraderos'),
    path('gestion/asignaciones/', core_views.gestion_asignaciones, name='gestion-asignaciones'),
    path('gestion/empresas/', core_views.gestion_empresas, name='gestion-empresas'),
    path('gestion/conductores/', core_views.gestion_conductores, name='gestion-conductores'),

    # ====================== CRUD ======================
    # Empresas
    path('gestion/empresas/nuevo/', core_views.empresa_create, name='empresa-create'),
    path('gestion/empresas/editar/<int:pk>/', core_views.empresa_edit, name='empresa-edit'),
    path('gestion/empresas/eliminar/<int:pk>/', core_views.empresa_delete, name='empresa-delete'),

    # Conductores
    path('gestion/conductores/nuevo/', core_views.conductor_create, name='conductor-create'),
    path('gestion/conductores/editar/<int:pk>/', core_views.conductor_edit, name='conductor-edit'),
    path('gestion/conductores/eliminar/<int:pk>/', core_views.conductor_delete, name='conductor-delete'),

    # Unidades
    path('gestion/unidades/nuevo/', core_views.unidad_create, name='unidad-create'),
    path('gestion/unidades/editar/<int:pk>/', core_views.unidad_edit, name='unidad-edit'),
    path('gestion/unidades/eliminar/<int:pk>/', core_views.unidad_delete, name='unidad-delete'),

    # Rutas
    path('gestion/rutas/nuevo/', core_views.ruta_create, name='ruta-create'),
    path('gestion/rutas/eliminar/<int:pk>/', core_views.ruta_delete, name='ruta-delete'),

    # Paraderos
    path('gestion/paraderos/nuevo/', core_views.paradero_create, name='paradero-create'),
    path('gestion/paraderos/editar/<int:pk>/', core_views.paradero_edit, name='paradero-edit'),
    path('gestion/paraderos/eliminar/<int:pk>/', core_views.paradero_delete, name='paradero-delete'),

       # Asignaciones
    path('gestion/asignaciones/', core_views.gestion_asignaciones, name='gestion-asignaciones'),
    path('gestion/asignar-conductor/', core_views.asignar_conductor, name='asignar_conductor'),   # ← AGREGAR ESTA LÍNEA
    path('gestion/asignaciones/eliminar/<int:pk>/', core_views.asignacion_delete, name='asignacion-delete'),
    # Incidencias
    path('gestion/incidencias/nuevo/', core_views.incidencia_create, name='incidencia-create'),

    # ====================== AUTENTICACIÓN ======================
    path('login/', core_views.custom_login, name='login'),
    path('logout/', core_views.custom_logout, name='logout'),
    path('register/', core_views.register, name='register'),

    # ====================== GEOLOCALIZACIÓN ======================
    path('conductor/geolocalizacion/', core_views.conductor_geolocalizacion, name='conductor_geolocalizacion'),
    path('activar-geolocalizacion/', core_views.activar_geolocalizacion, name='activar-geolocalizacion'),
    path('api/ubicaciones/', core_views.obtener_ubicaciones, name='obtener-ubicaciones'),

    # ====================== API REST (opcional) ======================
    path('api/rutas/', api_views.RutaList.as_view(), name='ruta-list'),
    path('api/paraderos/', api_views.ParaderoList.as_view(), name='paradero-list'),
    path('api/unidades/', api_views.UnidadList.as_view(), name='unidad-list'),
]
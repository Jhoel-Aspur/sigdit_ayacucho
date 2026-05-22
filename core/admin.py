from django.contrib import admin
from .models import (
    Empresa, Usuario, Ruta, Paradero, RutaParadero,
    Unidad, Conductor, Incidencia, Ubicacion
)

# ====================== CONFIGURACIÓN AVANZADA ======================
class RutaParaderoInline(admin.TabularInline):
    model = RutaParadero
    extra = 1
    ordering = ['orden']
    fields = ('id_paradero', 'orden', 'tiempo_estimado_llegada')

@admin.register(Ruta)
class RutaAdmin(admin.ModelAdmin):
    list_display = ('nombre_ruta', 'origen', 'destino', 'tiempo_estimado', 'estado', 'id_empresa')
    list_filter = ('estado', 'id_empresa')
    search_fields = ('nombre_ruta', 'origen', 'destino')
    inlines = [RutaParaderoInline]   # ← Permite crear el trayecto directamente

@admin.register(Paradero)
class ParaderoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'latitud', 'longitud', 'estado')
    search_fields = ('nombre', 'descripcion')
    list_filter = ('estado',)

@admin.register(Unidad)
class UnidadAdmin(admin.ModelAdmin):
    list_display = ('placa', 'marca', 'modelo', 'capacidad', 'id_ruta', 'estado')
    list_filter = ('estado', 'id_ruta', 'id_empresa')
    search_fields = ('placa',)

@admin.register(Conductor)
class ConductorAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'apellido', 'dni', 'licencia', 'id_empresa', 'estado')
    search_fields = ('nombre', 'apellido', 'dni')

@admin.register(Incidencia)
class IncidenciaAdmin(admin.ModelAdmin):
    list_display = ('fecha_hora', 'tipo_incidencia', 'id_unidad', 'estado')
    list_filter = ('estado', 'tipo_incidencia')
    search_fields = ('descripcion',)

@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'ruc', 'estado')
    search_fields = ('nombre', 'ruc')

@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'apellido', 'correo', 'tipo_usuario', 'estado')
    list_filter = ('tipo_usuario', 'estado')

# Modelos sin inline
admin.site.register(RutaParadero)
admin.site.register(Ubicacion)
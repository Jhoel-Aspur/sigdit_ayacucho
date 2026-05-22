from django.shortcuts import render, redirect
from django.http import JsonResponse
from rest_framework import generics
from core.models import Ruta, Paradero, Unidad, Incidencia, RutaParadero, Ubicacion, Conductor, Empresa, Usuario
from .serializers import (
    RutaSerializer, ParaderoSerializer,
    UnidadSerializer, IncidenciaSerializer
)
import random
from datetime import datetime, timedelta

def get_current_user(request):
    if request.session.get('is_authenticated'):
        try:
            return Usuario.objects.get(id_usuario=request.session['user_id'])
        except:
            return None
    return None

# ====================== VISTAS PÚBLICAS ======================
def home(request):
    return redirect('mapa')

def mapa_view(request):
    paraderos = Paradero.objects.filter(estado=True)
    unidades = Unidad.objects.filter(estado=True).select_related('id_ruta')
    ubicaciones = Ubicacion.objects.filter(estado=True).select_related('id_unidad')

    return render(request, 'mapa.html', {
        'paraderos': paraderos,
        'unidades': unidades,
        'ubicaciones': ubicaciones,
        'centro_lat': -13.1638,
        'centro_lon': -74.2235,
        'user': get_current_user(request)
    })

def rutas_view(request):
    rutas = Ruta.objects.filter(estado=True).order_by('nombre_ruta')
    return render(request, 'rutas.html', {'rutas': rutas})

def planificar_ruta(request):
    if not request.session.get('is_authenticated'):
        return redirect('login')

    resultado = None
    if request.method == 'POST':
        origen = request.POST.get('origen', '').strip()
        destino = request.POST.get('destino', '').strip()
        preferencia = request.POST.get('preferencia', 'tiempo')

        rutas_posibles = list(Ruta.objects.filter(estado=True))
        if rutas_posibles:
            ruta_principal = random.choice(rutas_posibles)
            tiempo = random.randint(20, 45)
            distancia = round(random.uniform(6.5, 12.5), 1)

            resultado = {
                'origen': origen or "Plaza de Armas",
                'destino': destino or "Universidad UNSCH",
                'ruta_recomendada': f"{ruta_principal.nombre_ruta}",
                'tiempo': f"{tiempo} minutos",
                'distancia': f"{distancia} km",
                'paraderos': "Plaza de Armas → Av. Independencia → Hospital Regional → Terminal Terrestre",
                'preferencia': preferencia.capitalize(),
                'alternativas': [
                    {'ruta': 'Ruta 12', 'tiempo': f'{tiempo+7} min', 'transbordos': 1, 'distancia': f'{distancia+1.2} km'},
                    {'ruta': 'Ruta 7', 'tiempo': f'{tiempo+14} min', 'transbordos': 0, 'distancia': f'{distancia-0.8} km'},
                    {'ruta': 'Ruta 18', 'tiempo': f'{tiempo+5} min', 'transbordos': 2, 'distancia': f'{distancia+0.5} km'},
                ]
            }

    return render(request, 'planificar_ruta.html', {'resultado': resultado})

def incidencias_view(request):
    if not request.session.get('is_authenticated'):
        return redirect('login')
    incidencias = Incidencia.objects.all().order_by('-fecha_hora')
    return render(request, 'incidencias.html', {'incidencias': incidencias})

def reportes_view(request):
    if not request.session.get('is_authenticated'):
        return redirect('login')
    return render(request, 'reportes.html')

# ====================== NUEVAS VISTAS ADMINISTRATIVAS ======================

def gestion_rutas_unidades(request):
    """Vista principal: Muestra Rutas 1-21 con sus unidades y conductores agrupados"""
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')

    rutas = Ruta.objects.filter(estado=True).order_by('nombre_ruta').prefetch_related('unidad_set', 'conductor_set')

    contexto = {
        'rutas': rutas,
        'user': get_current_user(request)
    }
    return render(request, 'gestion_rutas_unidades.html', contexto)


def gestion_unidades(request):
    """Lista todas las unidades con opción de filtrar por ruta"""
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')

    ruta_id = request.GET.get('ruta')
    unidades = Unidad.objects.all().select_related('id_ruta', 'id_empresa')

    if ruta_id:
        unidades = unidades.filter(id_ruta_id=ruta_id)

    rutas = Ruta.objects.filter(estado=True)
    
    return render(request, 'gestion_unidades.html', {
        'unidades': unidades,
        'rutas': rutas,
        'ruta_seleccionada': ruta_id,
        'user': get_current_user(request)
    })


# ====================== API REST ======================
class RutaList(generics.ListAPIView):
    queryset = Ruta.objects.filter(estado=True)
    serializer_class = RutaSerializer

class ParaderoList(generics.ListAPIView):
    queryset = Paradero.objects.filter(estado=True)
    serializer_class = ParaderoSerializer

class UnidadList(generics.ListAPIView):
    queryset = Unidad.objects.filter(estado=True).select_related('id_ruta')
    serializer_class = UnidadSerializer

class IncidenciaList(generics.ListAPIView):
    queryset = Incidencia.objects.all().order_by('-fecha_hora')
    serializer_class = IncidenciaSerializer
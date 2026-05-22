# core/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.db.models.deletion import ProtectedError
from core.models import (
    Usuario, Ruta, Paradero, Unidad, 
    Incidencia, Ubicacion, Conductor, Empresa, Asignacion, RutaParadero
)
import json
from django.utils import timezone
from django.db.models import OuterRef, Subquery, Count
from datetime import timedelta


def get_current_user(request):
    if request.session.get('is_authenticated'):
        try:
            return Usuario.objects.get(id_usuario=request.session['user_id'])
        except Usuario.DoesNotExist:
            return None
    return None


# ====================== GEOLOCALIZACIÓN ======================
def conductor_geolocalizacion(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'conductor':
        return redirect('login')
    return render(request, 'conductor_geolocalizacion.html')


def obtener_ubicaciones(request):
    tiempo_limite = timezone.now() - timedelta(seconds=120)  # 2 minutos

    ubicaciones = Ubicacion.objects.filter(
        fecha_hora__gte=tiempo_limite,
        estado=True
    ).select_related('id_unidad__id_ruta').order_by('-fecha_hora')

    data = {}
    for ub in ubicaciones:
        key = f"unidad_{ub.id_unidad_id}"
        data[key] = {
            "lat": float(ub.latitud),
            "lon": float(ub.longitud),
            "velocidad": float(ub.velocidad or 0),
            "placa": ub.id_unidad.placa,
            "ruta": ub.id_unidad.id_ruta.nombre_ruta if ub.id_unidad.id_ruta else "Sin ruta",
            "timestamp": ub.fecha_hora.strftime("%H:%M:%S")
        }
    return JsonResponse(data)


def activar_geolocalizacion(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'conductor':
        return JsonResponse({'error': 'No autorizado'}, status=403)

    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)

    try:
        data = json.loads(request.body)
        lat = float(data.get('lat'))
        lon = float(data.get('lon'))
        velocidad = float(data.get('velocidad', 0))

        user = get_current_user(request)
        if not user:
            return JsonResponse({'error': 'Sesión inválida'}, status=401)

        # === BÚSQUEDA MEJORADA ===
        conductor = Conductor.objects.filter(usuario=user).first()

        if not conductor:
            # Crear conductor automáticamente si no existe (para pruebas)
            print(f"⚠️ Creando conductor automático para {user.correo}")
            conductor = Conductor.objects.create(
                nombre=user.nombre,
                apellido=user.apellido,
                dni="99999999",
                licencia="TEMP",
                id_empresa_id=Empresa.objects.first().id_empresa,
                usuario=user,
                estado=True
            )

        # Buscar o crear asignación
        asignacion = Asignacion.objects.filter(id_conductor=conductor, estado=True).first()

        if not asignacion:
            unidad = Unidad.objects.filter(estado=True).first()
            if not unidad:
                return JsonResponse({'error': 'No hay unidades registradas'}, status=400)

            asignacion = Asignacion.objects.create(
                id_conductor=conductor,
                id_unidad=unidad,
                turno="Mañana",
                hora_inicio="08:00",
                hora_fin="18:00",
                estado=True
            )

        # Guardar ubicación
        Ubicacion.objects.create(
            id_unidad=asignacion.id_unidad,
            latitud=lat,
            longitud=lon,
            velocidad=velocidad,
            fecha_hora=timezone.now(),
            estado=True
        )

        return JsonResponse({'status': 'ok', 'message': 'Ubicación guardada correctamente'})

    except Exception as e:
        print("❌ Error geolocalización:", e)
        return JsonResponse({'error': str(e)}, status=500)

# ====================== VISTAS PÚBLICAS ======================
def home(request):
    return redirect('mapa')


def mapa_view(request):
    paraderos = Paradero.objects.filter(estado=True)
    return render(request, 'mapa.html', {'paraderos': paraderos})


def rutas_view(request):
    rutas = Ruta.objects.filter(estado=True).order_by('nombre_ruta')
    return render(request, 'rutas.html', {'rutas': rutas})


def planificar_ruta(request):
    if request.method == 'POST':
        origen = request.POST.get('origen', '').strip()
        destino = request.POST.get('destino', '').strip()
        preferencia = request.POST.get('preferencia', 'tiempo')

        if not origen or not destino:
            messages.error(request, 'Por favor ingresa origen y destino')
            return render(request, 'planificar_ruta.html')

        rutas_simuladas = [
            {
                'ruta': "Ruta 10 - Directa",
                'tiempo': "18 min" if preferencia == 'tiempo' else "25 min",
                'distancia': "4.8 km",
                'transbordos': 0,
                'precio': "S/ 1.50",
                'paraderos': "Plaza de Armas → Mercado Central → UNSCH",
                'recomendada': True
            },
            {
                'ruta': "Ruta 12 vía Alameda",
                'tiempo': "24 min",
                'distancia': "5.9 km",
                'transbordos': 1,
                'precio': "S/ 2.00",
                'paraderos': "Plaza → Alameda → Terminal → UNSCH",
                'recomendada': False
            }
        ]

        context = {
            'origen': origen,
            'destino': destino,
            'preferencia': preferencia,
            'resultado': rutas_simuladas[0],
            'alternativas': rutas_simuladas[1:],
            'title': 'Planificador de Rutas'
        }
        return render(request, 'planificar_ruta.html', context)

    return render(request, 'planificar_ruta.html', {'title': 'Planificador de Rutas'})


def incidencias_view(request):
    incidencias = Incidencia.objects.all().order_by('-fecha_hora')
    return render(request, 'incidencias.html', {'incidencias': incidencias})

def incidencia_create(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')

    unidades = Unidad.objects.filter(estado=True).select_related('id_ruta')
    conductores = Conductor.objects.filter(estado=True)
    rutas = Ruta.objects.filter(estado=True)

    if request.method == 'POST':
        try:
            # ✅ Conversión obligatoria de coma a punto
            lat_str = str(request.POST.get('latitud', '')).strip().replace(',', '.')
            lon_str = str(request.POST.get('longitud', '')).strip().replace(',', '.')

            lat = float(lat_str) if lat_str else None
            lon = float(lon_str) if lon_str else None

            Incidencia.objects.create(
                tipo_incidencia=request.POST.get('tipo_incidencia'),
                descripcion=request.POST.get('descripcion', ''),
                id_unidad_id=request.POST.get('id_unidad'),
                id_conductor_id=request.POST.get('id_conductor') or None,
                id_ruta_id=request.POST.get('id_ruta') or None,
                latitud=lat,
                longitud=lon,
                estado='pendiente'
            )
            messages.success(request, '✅ Incidencia registrada correctamente')
            return redirect('incidencias')

        except ValueError:
            messages.error(request, '❌ Error en las coordenadas. Usa punto (.) o coma (,) correctamente.')
        except Exception as e:
            messages.error(request, f'Error al guardar incidencia: {str(e)}')

    return render(request, 'incidencia_form.html', {
        'unidades': unidades,
        'conductores': conductores,
        'rutas': rutas,
        'title': 'Registrar Nueva Incidencia'
    })

# ====================== REPORTES ======================
def reportes_view(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')

    # Estadísticas principales
    total_unidades = Unidad.objects.count()
    unidades_activas = Unidad.objects.filter(estado=True).count()
    total_conductores = Conductor.objects.count()
    conductores_activos = Conductor.objects.filter(estado=True).count()
    total_rutas = Ruta.objects.count()
    total_paraderos = Paradero.objects.count()
    total_incidencias = Incidencia.objects.count()
    incidencias_pendientes = Incidencia.objects.filter(estado='pendiente').count()

    # Nuevas estadísticas
    empresas_activas = Empresa.objects.filter(estado=True).count()
    unidades_por_empresa = Unidad.objects.values('id_empresa__nombre').annotate(total=Count('id_unidad'))

    ultimas_incidencias = Incidencia.objects.select_related('id_unidad', 'id_conductor')\
        .order_by('-fecha_hora')[:10]

    incidencias_por_tipo = Incidencia.objects.values('tipo_incidencia')\
        .annotate(total=Count('id_incidencia')).order_by('-total')

    context = {
        'total_unidades': total_unidades,
        'unidades_activas': unidades_activas,
        'total_conductores': total_conductores,
        'conductores_activos': conductores_activos,
        'total_rutas': total_rutas,
        'total_paraderos': total_paraderos,
        'total_incidencias': total_incidencias,
        'incidencias_pendientes': incidencias_pendientes,
        'empresas_activas': empresas_activas,
        'ultimas_incidencias': ultimas_incidencias,
        'incidencias_por_tipo': incidencias_por_tipo,
        'title': 'Reportes y Estadísticas',
    }
    return render(request, 'reportes.html', context)

# ====================== GESTIÓN ======================
def gestion_asignaciones(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')

    # Listado de asignaciones
    asignaciones = Asignacion.objects.filter(estado=True).select_related(
        'id_conductor', 'id_unidad__id_ruta'
    )

    if request.method == 'POST':
        id_conductor = request.POST.get('id_conductor')
        id_unidad = request.POST.get('id_unidad')

        if id_conductor and id_unidad:
            try:
                # Verificar si la unidad ya tiene asignación activa
                if Asignacion.objects.filter(id_unidad_id=id_unidad, estado=True).exists():
                    messages.error(request, '❌ Esta unidad ya tiene un conductor asignado.')
                    return redirect('gestion-asignaciones')

                Asignacion.objects.create(
                    id_conductor_id=id_conductor,
                    id_unidad_id=id_unidad,
                    turno=request.POST.get('turno', 'Mañana'),
                    hora_inicio=request.POST.get('hora_inicio', '08:00'),
                    hora_fin=request.POST.get('hora_fin', '18:00'),
                    estado=True
                )
                messages.success(request, '✅ Conductor asignado correctamente a la unidad')
                return redirect('gestion-asignaciones')
            except Exception as e:
                messages.error(request, f'Error al asignar: {str(e)}')

    conductores = Conductor.objects.filter(estado=True)
    unidades = Unidad.objects.filter(estado=True).select_related('id_ruta')

    return render(request, 'gestion_asignaciones.html', {
        'asignaciones': asignaciones,
        'conductores': conductores,
        'unidades': unidades
    })


def gestion_conductores(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    conductores = Conductor.objects.all().order_by('apellido', 'nombre')
    return render(request, 'gestion_conductores.html', {'conductores': conductores})


def conductor_create(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    empresas = Empresa.objects.filter(estado=True)
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        apellido = request.POST.get('apellido')
        dni = request.POST.get('dni')
        licencia = request.POST.get('licencia')
        categoria_licencia = request.POST.get('categoria_licencia')
        telefono = request.POST.get('telefono')
        id_empresa = request.POST.get('id_empresa')
        correo = request.POST.get('correo')
        password = request.POST.get('password')
        estado = request.POST.get('estado') == 'on'

        if not all([nombre, apellido, dni, licencia, id_empresa, correo, password]):
            messages.error(request, 'Todos los campos son obligatorios')
            return render(request, 'conductor_form.html', {'title': 'Nuevo Conductor', 'empresas': empresas})

        if Usuario.objects.filter(correo=correo).exists():
            messages.error(request, 'Ya existe un usuario con ese correo')
            return render(request, 'conductor_form.html', {'title': 'Nuevo Conductor', 'empresas': empresas})

        try:
            usuario = Usuario.objects.create(
                nombre=nombre, apellido=apellido, correo=correo,
                contrasena=password, tipo_usuario='conductor', estado=True
            )

            Conductor.objects.create(
                nombre=nombre, apellido=apellido, dni=dni, licencia=licencia,
                categoria_licencia=categoria_licencia or '', telefono=telefono,
                id_empresa_id=id_empresa, usuario=usuario, estado=estado
            )

            messages.success(request, '✅ Conductor creado correctamente')
            return redirect('gestion-conductores')

        except Exception as e:
            messages.error(request, f'Error al guardar: {str(e)}')
            return render(request, 'conductor_form.html', {'title': 'Nuevo Conductor', 'empresas': empresas})

    return render(request, 'conductor_form.html', {'title': 'Nuevo Conductor', 'empresas': empresas})


def conductor_edit(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    conductor = get_object_or_404(Conductor, id_conductor=pk)
    empresas = Empresa.objects.filter(estado=True)
    if request.method == 'POST':
        conductor.nombre = request.POST.get('nombre')
        conductor.apellido = request.POST.get('apellido')
        conductor.dni = request.POST.get('dni')
        conductor.licencia = request.POST.get('licencia')
        conductor.categoria_licencia = request.POST.get('categoria_licencia')
        conductor.telefono = request.POST.get('telefono')
        conductor.id_empresa_id = request.POST.get('id_empresa')
        conductor.estado = request.POST.get('estado') == 'on'
        conductor.save()
        messages.success(request, '✅ Conductor actualizado correctamente')
        return redirect('gestion-conductores')
    return render(request, 'conductor_form.html', {
        'conductor': conductor, 'empresas': empresas, 'title': 'Editar Conductor'
    })
    
def conductor_delete(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    conductor = get_object_or_404(Conductor, id_conductor=pk)
    nombre_completo = f"{conductor.nombre} {conductor.apellido}"
    
    if request.method == 'POST':
        try:
            conductor.delete()
            messages.success(request, f'✅ Conductor "{nombre_completo}" eliminado correctamente')
            return redirect('gestion-conductores')
        
        except ProtectedError:
            count = conductor.asignacion_set.count()
            messages.error(request, 
                f'❌ No se puede eliminar "{nombre_completo}". '
                f'Tiene {count} asignación(es) activa(s). '
                f'Ve a "Gestión de Asignaciones" y elimínalas primero.')
        except Exception as e:
            messages.error(request, f'Error al eliminar: {str(e)}')
    
    return redirect('gestion-conductores')


def asignar_conductor(request):
    if request.method == 'POST':
        id_conductor = request.POST.get('id_conductor')
        id_unidad = request.POST.get('id_unidad')
        
        try:
            conductor = Conductor.objects.get(id_conductor=id_conductor)
            unidad = Unidad.objects.get(id_unidad=id_unidad)
            
            # ← Aquí suele estar el problema
            Asignacion.objects.create(
                id_conductor=conductor,
                id_unidad=unidad,
                turno="Mañana",      # o lo que corresponda
                hora_inicio="08:00",
                hora_fin="18:00"
            )
            messages.success(request, "Conductor asignado correctamente")
            return redirect('gestion-asignaciones')
            
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
    
    # GET: mostrar formulario
    conductores = Conductor.objects.filter(estado=True)
    unidades = Unidad.objects.filter(estado=True)
    return render(request, 'asignar_conductor.html', {
        'conductores': conductores,
        'unidades': unidades
    })
    
def incidencia_create(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')

    unidades = Unidad.objects.filter(estado=True).select_related('id_ruta')
    conductores = Conductor.objects.filter(estado=True)
    rutas = Ruta.objects.filter(estado=True)

    if request.method == 'POST':
        Incidencia.objects.create(
            tipo_incidencia=request.POST.get('tipo_incidencia'),
            descripcion=request.POST.get('descripcion', ''),
            id_unidad_id=request.POST.get('id_unidad'),
            id_conductor_id=request.POST.get('id_conductor') or None,
            id_ruta_id=request.POST.get('id_ruta') or None,
            latitud=request.POST.get('latitud') or None,
            longitud=request.POST.get('longitud') or None,
            estado='pendiente'
        )
        messages.success(request, '✅ Incidencia registrada correctamente')
        return redirect('incidencias')

    return render(request, 'incidencia_form.html', {
        'unidades': unidades, 'conductores': conductores, 'rutas': rutas,
        'title': 'Registrar Nueva Incidencia'
    })


def gestion_empresas(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    empresas = Empresa.objects.all().order_by('nombre')
    return render(request, 'gestion_empresas.html', {'empresas': empresas})


def empresa_create(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        ruc = request.POST.get('ruc')
        direccion = request.POST.get('direccion')
        telefono = request.POST.get('telefono')
        correo = request.POST.get('correo')
        estado = request.POST.get('estado') == 'on'

        try:
            Empresa.objects.create(
                nombre=nombre,
                ruc=ruc,
                direccion=direccion,
                telefono=telefono,
                correo=correo,
                estado=estado
            )
            messages.success(request, '✅ Empresa creada correctamente')
            return redirect('gestion-empresas')
        
        except Exception as e:
            if 'duplicate key' in str(e).lower() or 'UQ__EMPRESA' in str(e):
                messages.error(request, '❌ Error: El RUC ya está registrado. Usa otro RUC.')
            else:
                messages.error(request, f'Error al guardar: {str(e)}')
            
            return render(request, 'empresa_form.html', {
                'title': 'Nueva Empresa',
                'error': 'El RUC ya existe o hay datos inválidos'
            })

    return render(request, 'empresa_form.html', {'title': 'Nueva Empresa'})


def empresa_delete(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    empresa = get_object_or_404(Empresa, id_empresa=pk)
    
    if request.method == 'POST':
        try:
            nombre = empresa.nombre
            empresa.delete()
            messages.success(request, f'✅ Empresa "{nombre}" eliminada correctamente')
            return redirect('gestion-empresas')
        
        except ProtectedError:
            messages.error(request, 
                f'❌ No se puede eliminar "{empresa.nombre}". '
                f'Tiene unidades o conductores asociados. Elimínelos primero.')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    return redirect('gestion-empresas')

def empresa_edit(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    empresa = get_object_or_404(Empresa, id_empresa=pk)
    
    if request.method == 'POST':
        empresa.nombre = request.POST.get('nombre')
        empresa.ruc = request.POST.get('ruc')
        empresa.direccion = request.POST.get('direccion')
        empresa.telefono = request.POST.get('telefono')
        empresa.correo = request.POST.get('correo')
        empresa.estado = request.POST.get('estado') == 'on'
        empresa.save()
        messages.success(request, '✅ Empresa actualizada correctamente')
        return redirect('gestion-empresas')
    
    return render(request, 'empresa_form.html', {
        'empresa': empresa,
        'title': 'Editar Empresa'
    })

def gestion_rutas_unidades(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')

    rutas = Ruta.objects.filter(estado=True).order_by('nombre_ruta').prefetch_related('unidad_set')

    for ruta in rutas:
        for unidad in ruta.unidad_set.all():
            # Consulta siempre fresca (importante después de eliminar)
            asignacion = Asignacion.objects.filter(
                id_unidad=unidad,
                estado=True
            ).select_related('id_conductor').order_by('-fecha_asignacion').first()
            
            if asignacion and asignacion.id_conductor:
                unidad.asignacion_activa = asignacion
            else:
                unidad.asignacion_activa = None   # Limpia completamente

    return render(request, 'gestion_rutas_unidades.html', {'rutas': rutas})


def paradero_create(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    rutas = Ruta.objects.filter(estado=True).order_by('nombre_ruta')
    
    if request.method == 'POST':
        try:
            lat_str = str(request.POST.get('latitud', '')).replace(',', '.')
            lon_str = str(request.POST.get('longitud', '')).replace(',', '.')
            
            paradero = Paradero.objects.create(
                nombre=request.POST.get('nombre'),
                descripcion=request.POST.get('descripcion', ''),
                latitud=float(lat_str),
                longitud=float(lon_str),
                estado=request.POST.get('estado') == 'on'
            )
            
            rutas_seleccionadas = request.POST.getlist('rutas')
            for i, ruta_id in enumerate(rutas_seleccionadas):
                if ruta_id:
                    RutaParadero.objects.create(
                        id_ruta_id=ruta_id,
                        id_paradero=paradero,
                        orden=i + 1
                    )
            
            messages.success(request, '✅ Paradero creado correctamente')
            return redirect('gestion-paraderos')
        
        except Exception as e:
            messages.error(request, f'Error: Usa punto (.) en coordenadas. Detalle: {str(e)}')
            return render(request, 'paradero_form.html', {'title': 'Nuevo Paradero', 'rutas': rutas})
    
    return render(request, 'paradero_form.html', {
        'title': 'Nuevo Paradero',
        'rutas': rutas
    })


def paradero_edit(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    paradero = get_object_or_404(Paradero, id_paradero=pk)
    rutas = Ruta.objects.filter(estado=True).order_by('nombre_ruta')
    
    if request.method == 'POST':
        try:
            lat_str = str(request.POST.get('latitud', '')).replace(',', '.')
            lon_str = str(request.POST.get('longitud', '')).replace(',', '.')
            
            paradero.nombre = request.POST.get('nombre')
            paradero.descripcion = request.POST.get('descripcion', '')
            paradero.latitud = float(lat_str)
            paradero.longitud = float(lon_str)
            paradero.estado = request.POST.get('estado') == 'on'
            paradero.save()
            
            RutaParadero.objects.filter(id_paradero=paradero).delete()
            
            rutas_seleccionadas = request.POST.getlist('rutas')
            for i, ruta_id in enumerate(rutas_seleccionadas):
                if ruta_id:
                    RutaParadero.objects.create(
                        id_ruta_id=ruta_id,
                        id_paradero=paradero,
                        orden=i + 1
                    )
            
            messages.success(request, '✅ Paradero actualizado correctamente')
            return redirect('gestion-paraderos')
        
        except Exception as e:
            messages.error(request, f'Error: Usa punto (.) en coordenadas. Detalle: {str(e)}')
    
    rutas_actuales = [rp.id_ruta_id for rp in paradero.rutaparadero_set.all()]
    
    return render(request, 'paradero_form.html', {
        'paradero': paradero,
        'title': 'Editar Paradero',
        'rutas': rutas,
        'rutas_actuales': rutas_actuales
    })


def paradero_delete(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    paradero = get_object_or_404(Paradero, id_paradero=pk)
    if request.method == 'POST':
        nombre = paradero.nombre
        paradero.delete()
        messages.success(request, f'✅ Paradero "{nombre}" eliminado correctamente')
        return redirect('gestion-paraderos')
    return redirect('gestion-paraderos')


def gestion_unidades(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    unidades = Unidad.objects.all().select_related('id_ruta', 'id_empresa')
    return render(request, 'gestion_unidades.html', {'unidades': unidades})


def gestion_paraderos(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    paraderos = Paradero.objects.all().order_by('nombre').prefetch_related('rutaparadero_set__id_ruta')
    return render(request, 'gestion_paraderos.html', {'paraderos': paraderos})


def unidad_create(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    rutas = Ruta.objects.filter(estado=True)
    empresas = Empresa.objects.filter(estado=True)
    if request.method == 'POST':
        Unidad.objects.create(
            placa=request.POST.get('placa'),
            marca=request.POST.get('marca'),
            modelo=request.POST.get('modelo'),
            anio=request.POST.get('anio'),
            capacidad=request.POST.get('capacidad'),
            id_empresa_id=request.POST.get('id_empresa'),
            id_ruta_id=request.POST.get('id_ruta'),
            estado=request.POST.get('estado') == 'on'
        )
        messages.success(request, '✅ Unidad creada correctamente')
        return redirect('gestion-unidades')
    return render(request, 'unidad_form.html', {
        'title': 'Nueva Unidad', 'rutas': rutas, 'empresas': empresas
    })


def unidad_edit(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    unidad = get_object_or_404(Unidad, id_unidad=pk)
    rutas = Ruta.objects.filter(estado=True)
    empresas = Empresa.objects.filter(estado=True)
    if request.method == 'POST':
        unidad.placa = request.POST.get('placa')
        unidad.marca = request.POST.get('marca')
        unidad.modelo = request.POST.get('modelo')
        unidad.anio = request.POST.get('anio')
        unidad.capacidad = request.POST.get('capacidad')
        unidad.id_empresa_id = request.POST.get('id_empresa')
        unidad.id_ruta_id = request.POST.get('id_ruta')
        unidad.estado = request.POST.get('estado') == 'on'
        unidad.save()
        messages.success(request, '✅ Unidad actualizada correctamente')
        return redirect('gestion-unidades')
    return render(request, 'unidad_form.html', {
        'title': 'Editar Unidad', 'unidad': unidad, 'rutas': rutas, 'empresas': empresas
    })


def unidad_delete(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    unidad = get_object_or_404(Unidad, id_unidad=pk)
    
    if request.method == 'POST':
        try:
            placa = unidad.placa
            unidad.delete()
            messages.success(request, f'✅ Unidad "{placa}" eliminada correctamente')
            return redirect('gestion-unidades')
        
        except ProtectedError:
            messages.error(request, 
                f'❌ No se puede eliminar la unidad "{unidad.placa}". '
                f'Tiene asignaciones activas. Elimina primero las asignaciones.')
        except Exception as e:
            messages.error(request, f'Error al eliminar: {str(e)}')
    
    return redirect('gestion-unidades')


def ruta_create(request):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    empresas = Empresa.objects.filter(estado=True)
    if request.method == 'POST':
        Ruta.objects.create(
            nombre_ruta=request.POST.get('nombre_ruta'),
            descripcion=request.POST.get('descripcion'),
            origen=request.POST.get('origen'),
            destino=request.POST.get('destino'),
            distancia_km=request.POST.get('distancia_km'),
            tiempo_estimado=request.POST.get('tiempo_estimado'),
            id_empresa_id=request.POST.get('id_empresa'),
            estado=request.POST.get('estado') == 'on'
        )
        messages.success(request, '✅ Ruta creada correctamente')
        return redirect('gestion-rutas-unidades')
    return render(request, 'ruta_form.html', {'title': 'Nueva Ruta', 'empresas': empresas})


def ruta_delete(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    ruta = get_object_or_404(Ruta, id_ruta=pk)
    
    if request.method == 'POST':
        try:
            nombre = ruta.nombre_ruta
            ruta.delete()
            messages.success(request, f'✅ Ruta "{nombre}" eliminada correctamente')
            return redirect('gestion-rutas-unidades')
        except ProtectedError:
            messages.error(request, 
                f'❌ No se puede eliminar la ruta "{ruta.nombre_ruta}". '
                f'Tiene unidades o asignaciones asociadas. Elimínelas primero.')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    return redirect('gestion-rutas-unidades')


def conductor_delete(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    conductor = get_object_or_404(Conductor, id_conductor=pk)
    nombre_completo = f"{conductor.nombre} {conductor.apellido}"
    
    if request.method == 'POST':
        try:
            conductor.delete()
            messages.success(request, f'✅ Conductor "{nombre_completo}" eliminado correctamente')
            return redirect('gestion-conductores')
        
        except ProtectedError:
            count = conductor.asignacion_set.count()
            messages.error(request, 
                f'❌ No se puede eliminar "{nombre_completo}". '
                f'Tiene {count} asignación(es) activa(s). '
                f'Ve a "Gestión de Asignaciones" y elimínalas primero.')
        except Exception as e:
            messages.error(request, f'Error al eliminar: {str(e)}')
    
    return redirect('gestion-conductores')


def asignacion_delete(request, pk):
    if not request.session.get('is_authenticated') or request.session.get('user_tipo') != 'administrador':
        return redirect('login')
    
    asignacion = get_object_or_404(Asignacion, id_asignacion=pk)
    
    if request.method == 'POST':
        try:
            conductor = f"{asignacion.id_conductor.nombre} {asignacion.id_conductor.apellido}"
            unidad = asignacion.id_unidad.placa
            asignacion.delete()
            messages.success(request, f'✅ Asignación eliminada: {conductor} → {unidad}')
            return redirect('gestion-asignaciones')
        except Exception as e:
            messages.error(request, f'Error al eliminar asignación: {str(e)}')
    
    return redirect('gestion-asignaciones')


# ====================== AUTENTICACIÓN ======================
def register(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        apellido = request.POST.get('apellido')
        correo = request.POST.get('correo')
        password = request.POST.get('password')
        tipo_usuario = request.POST.get('tipo_usuario', 'usuario')

        if Usuario.objects.filter(correo=correo).exists():
            messages.error(request, 'Este correo ya está registrado')
            return render(request, 'register.html')

        try:
            user = Usuario.objects.create(
                nombre=nombre, apellido=apellido, correo=correo,
                contrasena=password, tipo_usuario=tipo_usuario, estado=True
            )
            request.session.update({
                'user_id': user.id_usuario,
                'user_correo': user.correo,
                'user_tipo': user.tipo_usuario,
                'is_authenticated': True
            })
            messages.success(request, 'Registro exitoso')
            return redirect('home')
        except Exception as e:
            messages.error(request, f'Error al registrar: {str(e)}')

    return render(request, 'register.html')


def custom_login(request):
    if request.method == 'POST':
        correo = request.POST.get('username')
        password = request.POST.get('password')
        try:
            user = Usuario.objects.get(correo=correo, contrasena=password, estado=True)
            request.session.update({
                'user_id': user.id_usuario,
                'user_correo': user.correo,
                'user_tipo': user.tipo_usuario,
                'is_authenticated': True
            })
            return redirect('home')
        except Usuario.DoesNotExist:
            messages.error(request, 'Usuario o contraseña incorrectos')
            return render(request, 'login.html')
    return render(request, 'login.html')


def custom_logout(request):
    request.session.flush()
    messages.success(request, 'Sesión cerrada')
    return redirect('home')
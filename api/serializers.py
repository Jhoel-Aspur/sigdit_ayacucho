from rest_framework import serializers
from core.models import Ruta, Paradero, Unidad, Incidencia, Conductor, Empresa

class EmpresaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Empresa
        fields = '__all__'

class RutaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ruta
        fields = '__all__'

class ParaderoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Paradero
        fields = '__all__'

class UnidadSerializer(serializers.ModelSerializer):
    ruta_nombre = serializers.CharField(source='id_ruta.nombre_ruta', read_only=True)
    empresa_nombre = serializers.CharField(source='id_empresa.nombre', read_only=True)
    conductor_nombre = serializers.SerializerMethodField()

    class Meta:
        model = Unidad
        fields = ['id_unidad', 'placa', 'marca', 'modelo', 'anio', 'capacidad',
                  'estado', 'ruta_nombre', 'empresa_nombre', 'conductor_nombre']

    def get_conductor_nombre(self, obj):
        conductor = Conductor.objects.filter(id_unidad=obj).first()
        return f"{conductor.nombre} {conductor.apellido}" if conductor else None

class ConductorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Conductor
        fields = '__all__'

class IncidenciaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Incidencia
        fields = '__all__'
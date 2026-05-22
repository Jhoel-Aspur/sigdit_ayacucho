# core/models.py
from django.db import models
from django.utils import timezone

# ==================== EMPRESA ====================
class Empresa(models.Model):
    id_empresa = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    ruc = models.CharField(max_length=11, unique=True)
    direccion = models.CharField(max_length=200, blank=True, null=True)
    telefono = models.CharField(max_length=15, blank=True, null=True)
    correo = models.CharField(max_length=100, blank=True, null=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    estado = models.BooleanField(default=True)

    class Meta:
        db_table = 'EMPRESA'
        managed = False

    def __str__(self):
        return self.nombre


# ==================== USUARIO ====================
class Usuario(models.Model):
    id_usuario = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    correo = models.EmailField(unique=True)
    contrasena = models.CharField(max_length=255)
    tipo_usuario = models.CharField(max_length=20, choices=[
        ('administrador', 'Administrador'),
        ('autoridad', 'Autoridad'),
        ('usuario', 'Usuario'),
        ('conductor', 'Conductor'),
    ])
    fecha_registro = models.DateTimeField(auto_now_add=True)
    estado = models.BooleanField(default=True)

    class Meta:
        db_table = 'USUARIO'
        managed = False

    def __str__(self):
        return f"{self.nombre} {self.apellido} ({self.tipo_usuario})"


# ==================== RESTO DE MODELOS ====================
class Ruta(models.Model):
    id_ruta = models.AutoField(primary_key=True)
    nombre_ruta = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=300, blank=True, null=True)
    origen = models.CharField(max_length=150)
    destino = models.CharField(max_length=150)
    distancia_km = models.DecimalField(max_digits=6, decimal_places=2, blank=True, null=True)
    tiempo_estimado = models.IntegerField(blank=True, null=True)
    id_empresa = models.ForeignKey(Empresa, on_delete=models.PROTECT, db_column='id_empresa')
    estado = models.BooleanField(default=True)

    class Meta:
        db_table = 'RUTA'
        managed = False

    def __str__(self):
        return self.nombre_ruta


class Paradero(models.Model):
    id_paradero = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    descripcion = models.CharField(max_length=200, blank=True, null=True)
    latitud = models.DecimalField(max_digits=10, decimal_places=7)
    longitud = models.DecimalField(max_digits=10, decimal_places=7)
    estado = models.BooleanField(default=True)

    class Meta:
        db_table = 'PARADERO'
        managed = False

    def __str__(self):
        return self.nombre


class RutaParadero(models.Model):
    id_ruta_paradero = models.AutoField(primary_key=True)
    id_ruta = models.ForeignKey(Ruta, on_delete=models.CASCADE, db_column='id_ruta')
    id_paradero = models.ForeignKey(Paradero, on_delete=models.CASCADE, db_column='id_paradero')
    orden = models.IntegerField()
    tiempo_estimado_llegada = models.IntegerField(blank=True, null=True)

    class Meta:
        db_table = 'RUTA_PARADERO'
        managed = False
        unique_together = ('id_ruta', 'orden')


class Unidad(models.Model):
    id_unidad = models.AutoField(primary_key=True)
    placa = models.CharField(max_length=10, unique=True)
    marca = models.CharField(max_length=50)
    modelo = models.CharField(max_length=50, blank=True, null=True)
    anio = models.IntegerField()
    capacidad = models.IntegerField()
    id_empresa = models.ForeignKey(Empresa, on_delete=models.PROTECT, db_column='id_empresa')
    id_ruta = models.ForeignKey(Ruta, on_delete=models.SET_NULL, null=True, blank=True, db_column='id_ruta')
    estado = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'UNIDAD'
        managed = False

    def __str__(self):
        return self.placa


class Conductor(models.Model):
    id_conductor = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    dni = models.CharField(max_length=8, unique=True)
    licencia = models.CharField(max_length=20, unique=True)
    categoria_licencia = models.CharField(max_length=5)
    telefono = models.CharField(max_length=15, blank=True, null=True)
    id_empresa = models.ForeignKey(Empresa, on_delete=models.PROTECT, db_column='id_empresa')
    
    # === RELACIÓN CORREGIDA ===
    usuario = models.OneToOneField(
        Usuario, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='conductor',
        db_column='usuario_id'          # ← CORRECCIÓN PRINCIPAL
    )
    
    estado = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'CONDUCTOR'
        managed = False

    def __str__(self):
        return f"{self.nombre} {self.apellido}"


# ====================== ASIGNACION (NÚCLEO DEL SISTEMA) ======================
class Asignacion(models.Model):
    id_asignacion = models.AutoField(primary_key=True)
    id_conductor = models.ForeignKey(Conductor, on_delete=models.PROTECT, db_column='id_conductor')
    id_unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT, db_column='id_unidad')
    fecha_asignacion = models.DateField(default=timezone.now)
    turno = models.CharField(max_length=20, choices=[
        ('mañana', 'Mañana'),
        ('tarde', 'Tarde'),
        ('noche', 'Noche')
    ])
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    estado = models.BooleanField(default=True)

    class Meta:
        db_table = 'ASIGNACION'
        managed = False

    def __str__(self):
        return f"{self.id_conductor} → {self.id_unidad} ({self.turno})"


class Incidencia(models.Model):
    id_incidencia = models.AutoField(primary_key=True)
    tipo_incidencia = models.CharField(max_length=50)
    descripcion = models.CharField(max_length=500, blank=True, null=True)
    fecha_hora = models.DateTimeField(default=timezone.now)
    id_unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT, db_column='id_unidad')
    id_conductor = models.ForeignKey(Conductor, on_delete=models.SET_NULL, null=True, blank=True, db_column='id_conductor')
    id_ruta = models.ForeignKey(Ruta, on_delete=models.SET_NULL, null=True, blank=True, db_column='id_ruta')
    latitud = models.DecimalField(max_digits=10, decimal_places=7, blank=True, null=True)
    longitud = models.DecimalField(max_digits=10, decimal_places=7, blank=True, null=True)
    estado = models.CharField(max_length=20, default='pendiente')
    fecha_resolucion = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'INCIDENCIA'
        managed = False


class Ubicacion(models.Model):
    id_ubicacion = models.AutoField(primary_key=True)
    id_unidad = models.ForeignKey(Unidad, on_delete=models.CASCADE, db_column='id_unidad')
    latitud = models.DecimalField(max_digits=10, decimal_places=7)
    longitud = models.DecimalField(max_digits=10, decimal_places=7)
    velocidad = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    fecha_hora = models.DateTimeField(default=timezone.now)
    estado = models.BooleanField(default=True)

    class Meta:
        db_table = 'UBICACION'
        managed = False
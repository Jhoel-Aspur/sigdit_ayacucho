# SIGDIT-AYACUCHO

**Sistema de Gestión Digital Inteligente para el Transporte Público de Ayacucho**

![Banner SIGDIT](https://via.placeholder.com/1200x300/0A3D62/FFFFFF?text=SIGDIT+AYACUCHO+-+Gestión+Inteligente+del+Transporte)

## 📋 Descripción del Proyecto

**SIGDIT-AYACUCHO** es un sistema web integral diseñado para modernizar y optimizar la gestión del transporte público urbano en la ciudad de Ayacucho. El sistema permite el seguimiento en **tiempo real** de las unidades de microbús mediante geolocalización, la administración eficiente de rutas, paraderos, conductores y empresas, y ofrece herramientas útiles tanto para pasajeros como para autoridades y operadores del transporte.

Este proyecto fue desarrollado como trabajo de investigación y titulación para la carrera de **Ingeniería de Sistemas de Información** en la **Escuela Superior Tecnológica La Pontificia - Ayacucho**.

---

## ✨ Características Principales

### 🌍 Para Pasajeros
- Mapa interactivo en tiempo real con ubicación de unidades
- Consulta de rutas y paraderos
- Planificador inteligente de rutas (con alternativas)
- Información detallada de horarios y tiempos estimados

### 🚌 Para Conductores
- Sistema de **GPS en Vivo** (geolocalización automática)
- Registro de ubicación cada pocos segundos
- Interfaz sencilla y enfocada en movilidad

### ⚙️ Para Administradores
- Gestión completa de **Empresas de Transporte**
- Administración de **Rutas y Unidades**
- Gestión de **Paraderos** con asignación a múltiples rutas
- Control de **Conductores** y **Asignaciones**
- Registro y seguimiento de **Incidencias**
- **Reportes y Estadísticas** avanzados (dashboards)

### 🔒 Seguridad y Usabilidad
- Sistema de autenticación por roles
- Protección contra accesos no autorizados
- Interfaz responsive y amigable

---

## 🛠️ Tecnologías Utilizadas

| Capa              | Tecnología                          |
|-------------------|-------------------------------------|
| Backend           | Django (Python)                     |
| Base de Datos     | Microsoft SQL Server                |
| Frontend          | HTML5, CSS3, JavaScript             |
| Mapas             | Leaflet.js + OpenStreetMap          |
| Autenticación     | Sesiones Django                     |
| API               | Django REST Framework               |
| Entorno           | Compatible con Ngrok                |

---

## 📁 Estructura del Proyecto

```bash
sigdit_ayacucho/
├── manage.py
├── requirements.txt
├── README.md
│
├── sigdit_ayacucho/              # Configuración principal
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── core/                         # Aplicación principal
│   ├── models.py                 # Modelos de base de datos
│   ├── views.py                  # Vistas y lógica de negocio
│   ├── admin.py
│   └── migrations/
│
├── api/                          # APIs REST
│   ├── views.py
│   ├── serializers.py
│   └── urls.py
│
├── frontend/
│   ├── templates/                # Plantillas HTML
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── mapa.html
│   │   ├── planificar_ruta.html
│   │   ├── gestion_empresas.html
│   │   ├── gestion_conductores.html
│   │   └── ...
│   └── static/
│       ├── css/
│       ├── js/
│       │   ├── mapa.js
│       │   ├── main.js
│       │   └── charts.js
│       └── img/
│
└── media/                        # Archivos subidos (opcional)
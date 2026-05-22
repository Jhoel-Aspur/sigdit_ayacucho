document.addEventListener('DOMContentLoaded', function () {
    console.log("🚀 SIGDIT Mapa iniciado correctamente");

    const map = L.map('map').setView([-13.1638, -74.2235], 15.8);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; SIGDIT Ayacucho',
        maxZoom: 19,
    }).addTo(map);

    // Icono Paradero (mediano y visible)
    const stopIcon = L.divIcon({
        html: '<span style="font-size: 50px; line-height: 1; text-shadow: 0 0 6px white, 2px 2px 4px rgba(0,0,0,0.5);">📍</span>',
        iconSize: [50, 50],
        iconAnchor: [25, 50],
        className: 'paradero-marker'
    });

    // Icono Bus
    const busIcon = L.divIcon({
        html: '<span style="font-size: 52px; line-height: 1;">🚌</span>',
        iconSize: [52, 52],
        iconAnchor: [26, 26],
        className: 'bus-marker'
    });

    let busMarkers = {};
    let paraderoLayer = L.layerGroup().addTo(map);   // ← Nuevo: grupo para paraderos

    function cargarParaderos() {
        paraderoLayer.clearLayers();   // Limpia los anteriores

        if (!window.paraderosData || window.paraderosData.length === 0) {
            console.warn("⚠️ No hay paraderos");
            return;
        }

        console.log(`📍 Agregando ${window.paraderosData.length} paraderos`);

        window.paraderosData.forEach(p => {
            let lat = parseFloat(p.lat);
            let lon = parseFloat(p.lon);

            if (isNaN(lat) || isNaN(lon)) return;

            // Corrección de coordenadas
            if (lat > 0 && lon < 0) [lat, lon] = [lon, lat];
            if (lat > 0) lat = -lat;
            if (lon > 0) lon = -lon;

            L.marker([lat, lon], { icon: stopIcon })
                .bindPopup(`<b>📍 ${p.nombre}</b><br>${p.desc || 'Paradero'}`)
                .addTo(paraderoLayer);
        });
    }

    function actualizarUbicacionesReales() {
        fetch('/api/ubicaciones/')
            .then(res => res.json())
            .then(data => {
                const keys = Object.keys(data);
                console.log(`🚌 ${keys.length} unidades en vivo`);

                // Actualizar buses...
                Object.keys(busMarkers).forEach(key => {
                    if (!keys.includes(key)) {
                        map.removeLayer(busMarkers[key]);
                        delete busMarkers[key];
                    }
                });

                keys.forEach(key => {
                    const loc = data[key];
                    if (busMarkers[key]) {
                        busMarkers[key].setLatLng([loc.lat, loc.lon]);
                    } else {
                        busMarkers[key] = L.marker([loc.lat, loc.lon], { icon: busIcon })
                            .bindPopup(`<b>${loc.placa}</b><br>Ruta: ${loc.ruta}`)
                            .addTo(map);
                    }
                });
            })
            .catch(err => console.error("❌ Error:", err));
    }

    // Cargar y refrescar
    cargarParaderos();
    setInterval(() => {
        cargarParaderos();        // Refresca paraderos cada 10 segundos
        actualizarUbicacionesReales();
    }, 10000);

    actualizarUbicacionesReales();
});
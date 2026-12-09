// Orion UI // Automated Pothole Mapper Application
const API_URL = (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1")
    ? "http://localhost:8000"
    : "https://automate-pothole-api.onrender.com";

let map;
let markerGroup;
let selectedVideoFile = null;
let selectedGpxFile = null;

// --- Initialize Application ---
document.addEventListener("DOMContentLoaded", () => {
    initMap();
    setupUploadHandlers();
    setupLiveClock();
    loadPotholes();
});

// --- Diagnostic Console Logger ---
function logConsole(message) {
    const consoleLog = document.getElementById("console-log");
    if (!consoleLog) return;
    
    const time = new Date().toISOString().slice(11, 19);
    consoleLog.innerHTML += `<br>[${time}] ${message}`;
    consoleLog.scrollTop = consoleLog.scrollHeight;
}

// --- Live UTC Clock Footer ---
function setupLiveClock() {
    const clockEl = document.getElementById("utc-clock");
    if (!clockEl) return;
    
    const updateTime = () => {
        const now = new Date();
        const utcStr = now.toISOString().replace('T', ' ').slice(0, 19);
        clockEl.textContent = `UTC // ${utcStr}`;
    };
    
    updateTime();
    setInterval(updateTime, 1000);
}

// --- Leaflet Map Viewport Setup ---
function initMap() {
    // Geographic bounds locked to India
    const bounds = L.latLngBounds(
        L.latLng(6.0, 68.0),   // Southwest corner
        L.latLng(37.5, 97.5)   // Northeast corner
    );

    map = L.map('map', {
        center: [22.9734, 78.6569], // Centered on approximate geographic center of India
        zoom: 5,
        minZoom: 5,
        maxBounds: bounds,
        maxBoundsViscosity: 1.0,
        zoomControl: true,
        attributionControl: true
    });

    // 1. Classic Street Tiles (similar to Google Maps default view)
    const streetTiles = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 20
    });

    // 2. Satellite Terrain Tiles (similar to Google Maps satellite view)
    const satelliteTiles = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
        attribution: 'Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community',
        maxZoom: 19
    });

    // 3. Dark-themed tiles to align with Orion UI pure black canvas
    const darkTiles = L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
        subdomains: 'abcd',
        maxZoom: 20
    });

    // Load the classic colored street map by default
    streetTiles.addTo(map);

    // Add a Layer Control widget to toggle map colors in the top-right
    const baseMaps = {
        "Classic Street Map": streetTiles,
        "Satellite Terrain": satelliteTiles,
        "Dark Theme Map": darkTiles
    };
    L.control.layers(baseMaps, null, { position: 'topright' }).addTo(map);

    // Layer group for pothole markers
    markerGroup = L.featureGroup().addTo(map);
}

// --- Fetch & Draw Pothole Markers ---
async function loadPotholes(fitMapBounds = false) {
    try {
        const response = await fetch(`${API_URL}/potholes`);
        if (!response.ok) throw new Error("Could not fetch database records.");
        
        const potholes = await response.json();
        
        // Clear existing markers
        markerGroup.clearLayers();
        
        const markersList = [];
        
        potholes.forEach(p => {
            const dateStr = p.detected_at ? new Date(p.detected_at).toLocaleString() : "Unknown";
            const imageUrl = p.image_path ? `${API_URL}${p.image_path}` : null;
            
            // Premium glowing red circle marker
            const marker = L.circleMarker([p.lat, p.lon], {
                radius: 7,
                color: "#e74c3c",
                fillColor: "#e74c3c",
                fillOpacity: 0.7,
                weight: 1.5
            });

            // Popup layout with detection crop image
            let popupContent = `
                <div class="pothole-popup">
                    <div class="pothole-popup-title">Pothole Detected</div>
                    <div class="pothole-popup-meta">
                        Confidence: <span>${(p.confidence * 100).toFixed(0)}%</span><br>
                        Time: <span>${dateStr}</span>
                    </div>
            `;
            
            if (imageUrl) {
                popupContent += `<img src="${imageUrl}" alt="Pothole Image Crop">`;
            }
            
            popupContent += `
                    <button class="pothole-delete-btn" onclick="deletePothole(${p.id})">Delete Marker</button>
                </div>
            `;

            marker.bindPopup(popupContent);
            markerGroup.addLayer(marker);
            markersList.push(marker);
        });

        // Update diagnostic total counter
        document.getElementById("total-count").textContent = potholes.length;
        
        // Auto-zoom map to fit new route detections if requested
        if (fitMapBounds && markersList.length > 0) {
            const group = L.featureGroup(markersList);
            map.fitBounds(group.getBounds().pad(0.15));
            logConsole("[MAP] Viewport zoomed to fit telemetry run.");
        }
        
    } catch (err) {
        console.error(err);
        logConsole("[DB ERROR] Failed to fetch pothole logs.");
    }
}

// --- Delete Pothole Entry ---
window.deletePothole = async function(potholeId) {
    try {
        const response = await fetch(`${API_URL}/potholes/${potholeId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            logConsole(`[DB DELETE] Removed pothole record ID: ${potholeId}`);
            map.closePopup();
            loadPotholes(false); // Reload markers without resetting zoom
        } else {
            logConsole("[ERROR] Could not delete record from database.");
        }
    } catch (error) {
        console.error(error);
        logConsole("[ERROR] Network failure during delete request.");
    }
};

// --- Setup Drag and Drop File Upload Event Listeners ---
function setupUploadHandlers() {
    const videoDropzone = document.getElementById("video-dropzone");
    const videoInput = document.getElementById("video-input");
    const videoName = document.getElementById("video-name");

    const gpxDropzone = document.getElementById("gpx-dropzone");
    const gpxInput = document.getElementById("gpx-input");
    const gpxName = document.getElementById("gpx-name");

    const processBtn = document.getElementById("process-btn");

    function validateUploadState() {
        processBtn.disabled = !(selectedVideoFile && selectedGpxFile);
    }

    // --- Helper to register events ---
    const registerZoneEvents = (zone, input, nameEl, type) => {
        // Drag events
        ['dragenter', 'dragover'].forEach(eventName => {
            zone.addEventListener(eventName, (e) => {
                e.preventDefault();
                zone.classList.add('dragover');
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            zone.addEventListener(eventName, (e) => {
                e.preventDefault();
                zone.classList.remove('dragover');
            }, false);
        });

        zone.addEventListener('drop', (e) => {
            const files = e.dataTransfer.files;
            if (files.length) {
                input.files = files;
                handleFileSelection(files[0], nameEl, type);
            }
        }, false);

        // Click browse event
        input.addEventListener('change', (e) => {
            const files = e.target.files;
            if (files.length) {
                handleFileSelection(files[0], nameEl, type);
            }
        });
    };

    function handleFileSelection(file, nameEl, type) {
        nameEl.textContent = `${file.name} (${(file.size / (1024 * 1024)).toFixed(1)} MB)`;
        if (type === 'video') {
            selectedVideoFile = file;
            logConsole(`[FILE] Loaded video: ${file.name}`);
        } else if (type === 'gpx') {
            selectedGpxFile = file;
            logConsole(`[FILE] Loaded GPX track: ${file.name}`);
        }
        validateUploadState();
    }

    registerZoneEvents(videoDropzone, videoInput, videoName, 'video');
    registerZoneEvents(gpxDropzone, gpxInput, gpxName, 'gpx');

    // --- Submit form processing request ---
    processBtn.addEventListener("click", async () => {
        if (!selectedVideoFile || !selectedGpxFile) return;

        const formData = new FormData();
        formData.append("video", selectedVideoFile);
        formData.append("gpx", selectedGpxFile);

        // Toggle UI loading states
        const processingView = document.getElementById("processing-view");
        const metricsView = document.getElementById("metrics-view");
        const loaderStatus = document.getElementById("loader-status");

        processingView.style.display = "block";
        metricsView.style.display = "none";
        processBtn.disabled = true;

        logConsole("[PIPELINE] Submitting telemetry to backend...");
        loaderStatus.textContent = "Uploading assets to core server...";
        
        let statusInterval = setInterval(() => {
            const statuses = [
                "Extracting video frames...",
                "Running YOLOv8 neural network...",
                "Matching video timeline with GPX coordinates...",
                "Clustering deduplications (DBSCAN)...",
                "Saving records to SQLite database..."
            ];
            loaderStatus.textContent = statuses[Math.floor(Math.random() * statuses.length)];
        }, 3500);

        try {
            const response = await fetch(`${API_URL}/process-video`, {
                method: "POST",
                body: formData
            });

            clearInterval(statusInterval);

            if (!response.ok) {
                const errDetail = await response.json();
                throw new Error(errDetail.detail || "Server pipeline error.");
            }

            const data = await response.json();
            logConsole(`[PIPELINE SUCCESS] Processed complete. Found ${data.detections_found} unique potholes.`);
            
            // Set run statistics info
            document.getElementById("runs-count").textContent = selectedGpxFile.name.slice(0, 16) + "...";
            
            // Refresh map markers and auto-zoom
            await loadPotholes(true);

        } catch (error) {
            console.error(error);
            logConsole(`[PIPELINE ERROR] ${error.message}`);
            alert(`Pipeline processing failed: ${error.message}`);
        } finally {
            clearInterval(statusInterval);
            processingView.style.display = "none";
            metricsView.style.display = "block";
            
            // Reset files & buttons
            videoInput.value = "";
            gpxInput.value = "";
            videoName.textContent = "No file selected";
            gpxName.textContent = "No file selected";
            selectedVideoFile = null;
            selectedGpxFile = null;
            validateUploadState();
        }
    });
}

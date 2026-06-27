import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

interface Location {
  lat: number;
  lng: number;
}

interface MumbaiHeatmapProps {
  locations: Location[];
}

export default function MumbaiHeatmap({ locations }: MumbaiHeatmapProps) {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const gridLayersRef = useRef<L.LayerGroup | null>(null);
  const markerLayersRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!mapContainerRef.current) return;

    // Create the map centered on Mumbai
    const map = L.map(mapContainerRef.current, {
      center: [19.076, 72.8777],
      zoom: 11,
      minZoom: 9,
      maxZoom: 18,
    });
    mapRef.current = map;

    // Load OpenStreetMap tiles (standard styling)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);

    // Initialize layer groups for density rectangles and individual markers
    gridLayersRef.current = L.layerGroup().addTo(map);
    markerLayersRef.current = L.layerGroup().addTo(map);

    // Clean up on unmount
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const gridLayers = gridLayersRef.current;
    const markerLayers = markerLayersRef.current;

    if (!map || !gridLayers || !markerLayers) return;

    // Clear previous layers
    gridLayers.clearLayers();
    markerLayers.clearLayers();

    if (locations.length === 0) return;

    // Mumbai bounds
    const bounds = {
      north: 19.28,
      south: 18.89,
      east: 72.98,
      west: 72.77,
    };

    // Calculate grid density in coordinates
    const latSteps = 15;
    const lngSteps = 15;
    const latStepSize = (bounds.north - bounds.south) / latSteps;
    const lngStepSize = (bounds.east - bounds.west) / lngSteps;

    const grid: number[][] = Array(latSteps)
      .fill(0)
      .map(() => Array(lngSteps).fill(0));

    locations.forEach(loc => {
      if (
        loc.lat >= bounds.south &&
        loc.lat <= bounds.north &&
        loc.lng >= bounds.west &&
        loc.lng <= bounds.east
      ) {
        const latIdx = Math.min(
          Math.floor((loc.lat - bounds.south) / latStepSize),
          latSteps - 1
        );
        const lngIdx = Math.min(
          Math.floor((loc.lng - bounds.west) / lngStepSize),
          lngSteps - 1
        );
        grid[latIdx][lngIdx]++;
      }
    });

    const maxDensity = Math.max(...grid.flat(), 1);

    // 1. Draw Density Grid
    for (let r = 0; r < latSteps; r++) {
      for (let c = 0; c < lngSteps; c++) {
        const count = grid[r][c];
        if (count > 0) {
          const intensity = count / maxDensity;
          const cellSouth = bounds.south + r * latStepSize;
          const cellNorth = cellSouth + latStepSize;
          const cellWest = bounds.west + c * lngStepSize;
          const cellEast = cellWest + lngStepSize;

          let fillColor = '#FBBF24'; // Yellow
          if (intensity >= 0.6) {
            fillColor = '#EF4444'; // Red
          } else if (intensity >= 0.3) {
            fillColor = '#F97316'; // Orange
          }

          L.rectangle(
            [
              [cellSouth, cellWest],
              [cellNorth, cellEast],
            ],
            {
              color: 'transparent',
              weight: 0,
              fillColor,
              fillOpacity: Math.min(0.2 + intensity * 0.4, 0.6),
            }
          )
            .bindPopup(`Density: ${count} case(s) in this zone`)
            .addTo(gridLayers);
        }
      }
    }

    // 2. Draw Interactive Markers
    locations.forEach((loc, index) => {
      L.circleMarker([loc.lat, loc.lng], {
        radius: 6,
        fillColor: '#3B82F6', // Blue for individual locations
        color: '#FFFFFF',
        weight: 1.5,
        opacity: 1,
        fillOpacity: 0.9,
      })
        .bindPopup(`
          <div style="font-family: sans-serif; font-size: 12px; color: #374151;">
            <strong>Case Location #${index + 1}</strong><br/>
            Latitude: ${loc.lat.toFixed(4)}<br/>
            Longitude: ${loc.lng.toFixed(4)}
          </div>
        `)
    });

    // Automatically adjust the viewport to contain all case locations (e.g. including Pune)
    if (locations.length > 0) {
      const bounds = L.latLngBounds(locations.map(l => [l.lat, l.lng]));
      map.fitBounds(bounds, { padding: [40, 40] });
    }

  }, [locations]);

  return (
    <div className="relative">
      <div
        ref={mapContainerRef}
        style={{ height: '400px' }}
        className="w-full border border-gray-200 rounded-lg shadow-inner z-0"
      />
      <div className="mt-4 flex items-center justify-center gap-6 text-xs">
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-yellow-400 opacity-60 rounded border border-yellow-500" />
          <span className="text-gray-600">Low Density</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-orange-500 opacity-60 rounded border border-orange-600" />
          <span className="text-gray-600">Medium Density</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-4 h-4 bg-red-500 opacity-60 rounded border border-red-600" />
          <span className="text-gray-600">High Density</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 bg-blue-500 rounded-full border border-white" />
          <span className="text-gray-600">Exact Location</span>
        </div>
      </div>
    </div>
  );
}

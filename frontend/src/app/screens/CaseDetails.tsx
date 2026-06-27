import { useParams, Link } from 'react-router-dom';
import AdminSidebar from '../components/AdminSidebar';
import { ArrowLeft, Edit, Check, Archive, Share2, MapPin, Clock } from 'lucide-react';
import { useState, useEffect, useRef } from 'react';
import ScoreBar from '../components/ScoreBar';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

export default function CaseDetails() {
  const { person_id } = useParams();
  const [activeTab, setActiveTab] = useState('timeline');
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);

  useEffect(() => {
    if (!mapContainerRef.current) return;

    // Create Leaflet map centered in San Francisco
    const map = L.map(mapContainerRef.current, {
      center: [37.7749, -122.4194],
      zoom: 13,
      zoomControl: true,
    });
    mapRef.current = map;

    // Load OpenStreetMap tiles
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);

    // Draw last seen marker
    L.circleMarker([37.7749, -122.4194], {
      radius: 8,
      fillColor: '#F59E0B', // Amber for Last Seen
      color: '#FFFFFF',
      weight: 2,
      opacity: 1,
      fillOpacity: 0.9,
    })
      .bindPopup(`<strong>Last Seen Location</strong><br/>San Francisco, CA<br/>Time: 2026-04-15 14:30`)
      .addTo(map);

    // Draw sighting markers
    const sightingCoords = [
      { lat: 37.7850, lng: -122.4050, name: 'Downtown SF', time: '2026-04-16 10:20', score: 0.92 },
      { lat: 37.7785, lng: -122.4115, name: 'Market Street', time: '2026-04-17 09:15', score: 0.87 },
      { lat: 37.7599, lng: -122.4148, name: 'Mission District', time: '2026-04-18 14:30', score: 0.78 },
    ];

    sightingCoords.forEach(sight => {
      L.circleMarker([sight.lat, sight.lng], {
        radius: 6,
        fillColor: '#3B82F6', // Blue for sightings
        color: '#FFFFFF',
        weight: 1.5,
        opacity: 1,
        fillOpacity: 0.8,
      })
        .bindPopup(`<strong>Sighting: ${sight.name}</strong><br/>Confidence: ${Math.round(sight.score * 100)}%<br/>Time: ${sight.time}`)
        .addTo(map);
    });

    // Fit map bounds to show all markers
    const allCoords: [number, number][] = [
      [37.7749, -122.4194],
      ...sightingCoords.map(s => [s.lat, s.lng] as [number, number])
    ];
    map.fitBounds(allCoords, { padding: [30, 30] });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  const caseData = {
    status: 'ACTIVE',
    name: 'John Doe',
    age: 32,
    gender: 'Male',
    location: 'San Francisco, CA',
    lastSeen: '2026-04-15 14:30',
    description: 'Height: 5\'10", brown hair, blue eyes, distinctive scar on left forearm',
  };

  const timeline = [
    { type: 'reported', time: '2026-04-15 18:45', desc: 'Case filed by family member' },
    { type: 'sighting', time: '2026-04-16 10:20', desc: 'Sighting reported in downtown area' },
    { type: 'match', time: '2026-04-16 10:22', desc: 'AI found strong match (92% confidence)' },
    { type: 'sighting', time: '2026-04-17 09:15', desc: 'Another sighting near Market Street' },
  ];

  const sightings = [
    { id: 1, location: 'Downtown SF', score: 0.92, time: '2026-04-16 10:20' },
    { id: 2, location: 'Market Street', score: 0.87, time: '2026-04-17 09:15' },
    { id: 3, location: 'Mission District', score: 0.78, time: '2026-04-18 14:30' },
  ];

  return (
    <div className="min-h-screen bg-[#0A0E1A]">
      <AdminSidebar />

      <div className="ml-64 p-8">
        <Link to="/admin/cases" className="inline-flex items-center gap-2 text-[#3B82F6] hover:text-[#60A5FA] mb-6">
          <ArrowLeft className="w-4 h-4" />
          Back to Cases
        </Link>

        <div className="grid grid-cols-4 gap-6">
          {/* Left Sidebar */}
          <div className="col-span-1">
            <div className="bg-[#111827] rounded-lg p-6 shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C] sticky top-8">
              <div className="mb-4">
                <span className={`px-4 py-2 rounded-full text-sm font-semibold ${
                  caseData.status === 'ACTIVE'
                    ? 'bg-[#F59E0B] text-white animate-pulse'
                    : 'bg-[#6B7280] text-white'
                }`}>
                  {caseData.status}
                </span>
              </div>

              <div className="w-full h-48 bg-[#2A3A5C] rounded-lg mb-4 flex items-center justify-center">
                <div className="text-6xl">👤</div>
              </div>

              <div className="space-y-3 mb-6">
                <div>
                  <div className="text-sm text-[#9CA3AF]">Name</div>
                  <div className="text-white font-semibold">{caseData.name}</div>
                </div>
                <div>
                  <div className="text-sm text-[#9CA3AF]">Age</div>
                  <div className="text-white">{caseData.age} years</div>
                </div>
                <div>
                  <div className="text-sm text-[#9CA3AF]">Gender</div>
                  <div className="text-white">{caseData.gender}</div>
                </div>
                <div>
                  <div className="text-sm text-[#9CA3AF]">Last Seen</div>
                  <div className="text-white">{caseData.location}</div>
                </div>
              </div>

              <div className="space-y-2">
                <button className="w-full px-4 py-2 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg flex items-center justify-center gap-2 transition-all duration-200">
                  <Edit className="w-4 h-4" />
                  Edit Case
                </button>
                <button className="w-full px-4 py-2 bg-[#10B981] hover:bg-[#059669] text-white rounded-lg flex items-center justify-center gap-2 transition-all duration-200">
                  <Check className="w-4 h-4" />
                  Mark Resolved
                </button>
                <button className="w-full px-4 py-2 border border-[#2A3A5C] text-[#9CA3AF] hover:bg-[#1C2539] rounded-lg flex items-center justify-center gap-2 transition-all duration-200">
                  <Archive className="w-4 h-4" />
                  Archive Case
                </button>
                <button className="w-full px-4 py-2 border border-[#2A3A5C] text-[#9CA3AF] hover:bg-[#1C2539] rounded-lg flex items-center justify-center gap-2 transition-all duration-200">
                  <Share2 className="w-4 h-4" />
                  Share Case
                </button>
              </div>
            </div>
          </div>

          {/* Main Content */}
          <div className="col-span-3">
            <div className="bg-[#111827] rounded-lg shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C]">
              {/* Tabs */}
              <div className="border-b border-[#2A3A5C] px-6">
                <div className="flex gap-6">
                  {['timeline', 'sightings', 'matches', 'metadata'].map((tab) => (
                    <button
                      key={tab}
                      onClick={() => setActiveTab(tab)}
                      className={`py-4 px-2 border-b-2 transition-all duration-200 capitalize ${
                        activeTab === tab
                          ? 'border-[#3B82F6] text-white'
                          : 'border-transparent text-[#9CA3AF] hover:text-white'
                      }`}
                    >
                      {tab}
                    </button>
                  ))}
                </div>
              </div>

              <div className="p-6">
                {activeTab === 'timeline' && (
                  <div className="space-y-4">
                    {timeline.map((event, i) => (
                      <div key={i} className="flex gap-4">
                        <div className="flex flex-col items-center">
                          <div className={`w-3 h-3 rounded-full ${
                            event.type === 'match' ? 'bg-[#10B981]' :
                            event.type === 'sighting' ? 'bg-[#3B82F6]' :
                            'bg-[#F59E0B]'
                          }`} />
                          {i < timeline.length - 1 && (
                            <div className="w-0.5 h-16 bg-[#2A3A5C] mt-2" />
                          )}
                        </div>
                        <div className="flex-1 pb-8">
                          <div className="text-white font-medium mb-1">{event.desc}</div>
                          <div className="text-sm text-[#9CA3AF] flex items-center gap-2">
                            <Clock className="w-4 h-4" />
                            {event.time}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {activeTab === 'sightings' && (
                  <div className="grid grid-cols-3 gap-4">
                    {sightings.map((sighting) => (
                      <div key={sighting.id} className="bg-[#1C2539] rounded-lg p-4 border border-[#2A3A5C]">
                        <div className="w-full h-32 bg-[#2A3A5C] rounded mb-3 flex items-center justify-center">
                          <div className="text-3xl">📷</div>
                        </div>
                        <div className="space-y-2">
                          <div className="flex items-center gap-2 text-sm text-[#9CA3AF]">
                            <MapPin className="w-4 h-4" />
                            {sighting.location}
                          </div>
                          <ScoreBar label="Match Score" score={sighting.score} />
                          <div className="text-xs text-[#9CA3AF]">{sighting.time}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {activeTab === 'matches' && (
                  <div className="space-y-4">
                    <div className="text-[#9CA3AF]">All AI match results ranked by composite score</div>
                    {sightings.map((match, i) => (
                      <div key={i} className="bg-[#1C2539] rounded-lg p-4 border border-[#2A3A5C]">
                        <div className="flex justify-between items-center mb-3">
                          <div className="text-white font-medium">Match #{i + 1}</div>
                          <div className="text-2xl font-bold text-white">{Math.round(match.score * 100)}%</div>
                        </div>
                        <div className="grid grid-cols-2 gap-3">
                          <ScoreBar label="Face Similarity" score={match.score} />
                          <ScoreBar label="Proximity" score={0.85} />
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {activeTab === 'metadata' && (
                  <div className="bg-[#1C2539] rounded-lg p-6 border border-[#2A3A5C]">
                    <pre className="text-sm text-[#9CA3AF] font-mono overflow-x-auto">
                      {JSON.stringify({
                        person_id: person_id,
                        ...caseData,
                        embeddings_count: 5,
                        face_vectors: '[512-dimensional array]',
                        last_updated: '2026-04-18 14:30:00',
                      }, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            </div>

            {/* Map Section */}
            <div className="mt-6 bg-[#111827] rounded-lg p-6 shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C]">
              <h3 className="text-xl font-semibold text-white mb-4">Location Map</h3>
              <div
                ref={mapContainerRef}
                style={{ height: '300px' }}
                className="w-full rounded-lg border border-[#2A3A5C] overflow-hidden z-0"
              />
              <div className="mt-4 flex gap-4 text-xs justify-center">
                <div className="flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded-full bg-[#F59E0B] border border-white" />
                  <span className="text-[#9CA3AF]">Last Seen</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded-full bg-[#3B82F6] border border-white" />
                  <span className="text-[#9CA3AF]">Sighting Location</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

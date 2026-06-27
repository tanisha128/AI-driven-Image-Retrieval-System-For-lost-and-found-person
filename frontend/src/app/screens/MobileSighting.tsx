import { useState } from 'react';
import { Camera, Phone } from 'lucide-react';
import MatchBadge from '../components/MatchBadge';

export default function MobileSighting() {
  const [photoTaken, setPhotoTaken] = useState(false);
  const [results, setResults] = useState<any[]>([]);
  const [selectedMatch, setSelectedMatch] = useState<any>(null);

  const handleSearch = () => {
    setResults([
      {
        id: 'c7e4f2a9-1b3d',
        name: 'John Doe',
        composite: 0.92,
        age: 32,
        location: 'San Francisco, CA',
      },
      {
        id: 'f3a2c8d1-9e4b',
        name: 'Jane Smith',
        composite: 0.76,
        age: 28,
        location: 'Los Angeles, CA',
      },
    ]);
  };

  return (
    <div className="min-h-screen bg-[#0A0E1A] relative">
      {/* Emergency Call Button */}
      <button className="fixed bottom-6 right-6 w-16 h-16 bg-[#EF4444] hover:bg-[#DC2626] rounded-full flex items-center justify-center shadow-[0_4px_24px_rgba(239,68,68,0.5)] z-50 animate-pulse">
        <Phone className="w-8 h-8 text-white" />
      </button>

      <div className="container mx-auto px-4 py-6 max-w-md">
        <h1 className="text-2xl font-bold text-white mb-2">Report a Sighting</h1>
        <p className="text-[#9CA3AF] mb-6">Take a photo to search for matches</p>

        {!photoTaken ? (
          <div className="space-y-4">
            {/* Camera Capture */}
            <div className="bg-[#111827] rounded-lg p-8 border border-[#2A3A5C]">
              <div className="aspect-[3/4] bg-[#2A3A5C] rounded-lg mb-4 flex items-center justify-center">
                <Camera className="w-24 h-24 text-[#9CA3AF]" />
              </div>
              <button
                onClick={() => setPhotoTaken(true)}
                className="w-full px-6 py-4 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg transition-all duration-200"
              >
                Take Photo
              </button>
            </div>

            {/* File Upload Fallback */}
            <div className="text-center">
              <label className="text-[#3B82F6] cursor-pointer hover:text-[#60A5FA]">
                Or choose from gallery
                <input type="file" accept="image/*" className="hidden" />
              </label>
            </div>
          </div>
        ) : !results.length ? (
          <div className="space-y-4">
            {/* Preview */}
            <div className="bg-[#111827] rounded-lg p-4 border border-[#2A3A5C]">
              <div className="aspect-[3/4] bg-[#2A3A5C] rounded-lg mb-4 flex items-center justify-center">
                <div className="text-6xl">📷</div>
              </div>
            </div>

            {/* Metadata Form */}
            <div className="bg-[#111827] rounded-lg p-6 border border-[#2A3A5C] space-y-4">
              <div>
                <label className="block text-white mb-2">Apparent Age</label>
                <input
                  type="range"
                  min="0"
                  max="100"
                  defaultValue="30"
                  className="w-full"
                />
              </div>

              <div>
                <label className="block text-white mb-3">Apparent Gender</label>
                <div className="grid grid-cols-2 gap-3">
                  {['Male', 'Female', 'Other', 'Unknown'].map((option) => (
                    <button
                      key={option}
                      className="px-4 py-3 bg-[#1C2539] text-[#9CA3AF] rounded-lg border border-[#2A3A5C] hover:border-[#3B82F6] hover:text-white transition-all duration-200"
                    >
                      {option}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-white mb-2">Where did you see them?</label>
                <input
                  type="text"
                  placeholder="Location"
                  className="w-full px-4 py-3 bg-[#1C2539] border border-[#2A3A5C] rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-[#3B82F6]"
                />
              </div>
            </div>

            <button
              onClick={handleSearch}
              className="w-full px-6 py-4 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg transition-all duration-200"
            >
              Search for Matches
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="text-sm text-[#9CA3AF] mb-4">
              Found {results.length} potential matches
            </div>

            {/* Swipeable Cards */}
            {results.map((match) => (
              <div
                key={match.id}
                className="bg-[#111827] rounded-lg border border-[#2A3A5C] overflow-hidden"
              >
                <div className="p-6">
                  <div className="flex items-center gap-4 mb-4">
                    <div className="w-20 h-20 bg-[#2A3A5C] rounded-full flex items-center justify-center">
                      <div className="text-3xl">👤</div>
                    </div>
                    <div className="flex-1">
                      <h3 className="text-xl font-semibold text-white mb-1">{match.name}</h3>
                      <div className="text-sm text-[#9CA3AF] mb-2">Age {match.age} • {match.location}</div>
                      <MatchBadge score={match.composite} size="sm" />
                    </div>
                  </div>

                  <div className="mb-4">
                    <div className="flex justify-between text-sm mb-2">
                      <span className="text-[#9CA3AF]">Match Confidence</span>
                      <span className="text-white font-semibold">{Math.round(match.composite * 100)}%</span>
                    </div>
                    <div className="w-full bg-[#2A3A5C] h-2 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-[#10B981] rounded-full"
                        style={{ width: `${match.composite * 100}%` }}
                      />
                    </div>
                  </div>

                  <button
                    onClick={() => setSelectedMatch(match)}
                    className="w-full px-4 py-3 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg transition-all duration-200"
                  >
                    View Details
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Bottom Sheet for Match Details */}
        {selectedMatch && (
          <div className="fixed inset-0 bg-black/50 z-40 flex items-end" onClick={() => setSelectedMatch(null)}>
            <div
              className="bg-[#111827] rounded-t-2xl p-6 w-full max-h-[80vh] overflow-y-auto"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="w-12 h-1 bg-[#2A3A5C] rounded-full mx-auto mb-6" />
              <h3 className="text-2xl font-bold text-white mb-4">{selectedMatch.name}</h3>
              <div className="space-y-4 mb-6">
                <div>
                  <div className="text-sm text-[#9CA3AF]">Age</div>
                  <div className="text-white">{selectedMatch.age}</div>
                </div>
                <div>
                  <div className="text-sm text-[#9CA3AF]">Last Seen</div>
                  <div className="text-white">{selectedMatch.location}</div>
                </div>
                <div>
                  <div className="text-sm text-[#9CA3AF]">Match Score</div>
                  <div className="text-2xl font-bold text-[#10B981]">
                    {Math.round(selectedMatch.composite * 100)}%
                  </div>
                </div>
              </div>
              <div className="space-y-3">
                <button className="w-full px-6 py-4 bg-[#F59E0B] hover:bg-[#D97706] text-white rounded-lg transition-all duration-200">
                  Alert Authorities
                </button>
                <button
                  onClick={() => setSelectedMatch(null)}
                  className="w-full px-6 py-4 border border-[#2A3A5C] text-[#9CA3AF] rounded-lg"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

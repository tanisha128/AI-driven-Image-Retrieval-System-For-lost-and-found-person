import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Copy, Eye } from 'lucide-react';
import UploadZone from '../components/UploadZone';
import MatchBadge from '../components/MatchBadge';
import ScoreBar from '../components/ScoreBar';

export default function ReportSighting() {
  const [uploadStatus, setUploadStatus] = useState<'idle' | 'validating' | 'success' | 'error'>('idle');
  const [preview, setPreview] = useState<string>('');
  const [searching, setSearching] = useState(false);
  const [results, setResults] = useState<any[]>([]);
  const [showContext, setShowContext] = useState(false);

  const [metadata, setMetadata] = useState({
    age: 30,
    gender: '',
    location: '',
  });

  const handleFileSelect = (file: File) => {
    setPreview(URL.createObjectURL(file));
    setUploadStatus('validating');
    setTimeout(() => setUploadStatus('success'), 1500);
  };

  const handleSearch = () => {
    setSearching(true);
    setTimeout(() => {
      setResults([
        {
          id: 'c7e4f2a9-1b3d',
          name: 'John Doe',
          composite: 0.92,
          face: 0.88,
          age: 1.0,
          gender: 1.0,
          proximity: 0.7,
        },
        {
          id: 'f3a2c8d1-9e4b',
          name: 'Jane Smith',
          composite: 0.76,
          face: 0.81,
          age: 0.5,
          gender: 1.0,
          proximity: 0.4,
        },
        {
          id: 'a9d3e1f7-2c5b',
          name: 'Mike Johnson',
          composite: 0.58,
          face: 0.62,
          age: 0.0,
          gender: 1.0,
          proximity: 0.9,
        },
      ]);
      setSearching(false);
    }, 2000);
  };

  return (
    <div className="min-h-screen bg-[#0A0E1A]">
      <div className="container mx-auto px-8 py-12 max-w-4xl">
        <Link to="/" className="inline-flex items-center gap-2 text-[#3B82F6] hover:text-[#60A5FA] mb-8">
          <ArrowLeft className="w-4 h-4" />
          Back to Home
        </Link>

        <h1 className="text-4xl font-bold text-white mb-2">I Spotted Someone</h1>
        <p className="text-[#9CA3AF] mb-8">Upload a photo to search for matches in our database</p>

        <div className="bg-[#111827] rounded-lg p-8 shadow-[0_4px_24px_rgba(0,0,0,0.4)] mb-8">
          <UploadZone
            onFileSelect={handleFileSelect}
            status={uploadStatus}
            preview={preview}
            faceDetected={uploadStatus === 'success'}
            confidence={94}
          />

          {uploadStatus === 'success' && (
            <>
              <button
                onClick={() => setShowContext(!showContext)}
                className="mt-6 text-[#3B82F6] hover:text-[#60A5FA] flex items-center gap-2"
              >
                {showContext ? '−' : '+'} Add Context → Improves Accuracy
              </button>

              {showContext && (
                <div className="mt-6 space-y-4 p-6 bg-[#1C2539] rounded-lg">
                  <div>
                    <label className="block text-white mb-2">Apparent Age</label>
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={metadata.age}
                      onChange={(e) => setMetadata({ ...metadata, age: parseInt(e.target.value) })}
                      className="w-full"
                    />
                    <div className="text-center text-[#9CA3AF] mt-2">{metadata.age} years old</div>
                  </div>

                  <div>
                    <label className="block text-white mb-3">Apparent Gender</label>
                    <div className="flex gap-3">
                      {['Male', 'Female', 'Other', 'Unknown'].map((option) => (
                        <button
                          key={option}
                          onClick={() => setMetadata({ ...metadata, gender: option })}
                          className={`px-4 py-2 rounded-full transition-all duration-200 ${
                            metadata.gender === option
                              ? 'bg-[#3B82F6] text-white'
                              : 'bg-[#2A3A5C] text-[#9CA3AF]'
                          }`}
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
                      value={metadata.location}
                      onChange={(e) => setMetadata({ ...metadata, location: e.target.value })}
                      className="w-full px-4 py-3 bg-[#0A0E1A] border border-[#2A3A5C] rounded text-white focus:outline-none focus:ring-2 focus:ring-[#3B82F6]"
                      placeholder="Location or address"
                    />
                  </div>
                </div>
              )}

              <button
                onClick={handleSearch}
                disabled={searching || results.length > 0}
                className="mt-8 w-full px-8 py-4 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg transition-all duration-200 disabled:opacity-50"
              >
                {searching ? 'Searching...' : 'Search for Matches'}
              </button>
            </>
          )}
        </div>

        {searching && (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="bg-[#111827] rounded-lg p-6 animate-pulse">
                <div className="h-24 bg-[#2A3A5C] rounded" />
              </div>
            ))}
          </div>
        )}

        {results.length > 0 && (
          <div className="space-y-6">
            <div className="flex justify-between items-center">
              <h2 className="text-2xl font-semibold text-white">Search Results</h2>
              <div className="text-sm text-[#9CA3AF]">
                Searched 2,847 cases · Top {results.length} results shown
              </div>
            </div>

            {results.map((match) => (
              <div
                key={match.id}
                className="bg-[#111827] rounded-lg p-6 shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C]"
              >
                <div className="flex gap-6">
                  <div className="w-24 h-24 bg-[#2A3A5C] rounded-full flex items-center justify-center">
                    <div className="text-4xl">👤</div>
                  </div>

                  <div className="flex-1">
                    <div className="flex items-start justify-between mb-4">
                      <div>
                        <div className="flex items-center gap-3 mb-2">
                          <h3 className="text-xl font-semibold text-white">{match.name}</h3>
                          <MatchBadge score={match.composite} />
                        </div>
                        <div className="flex items-center gap-2 text-sm text-[#9CA3AF]">
                          <span className="font-mono">{match.id}</span>
                          <button className="hover:text-white">
                            <Copy className="w-4 h-4" />
                          </button>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-3xl font-bold text-white mb-1">
                          {Math.round(match.composite * 100)}%
                        </div>
                        <div className="text-sm text-[#9CA3AF]">Composite Score</div>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-4 mb-4">
                      <ScoreBar label="Face Similarity" score={match.face} />
                      <div className="flex gap-2">
                        <div className={`flex-1 px-3 py-2 rounded text-center ${match.age === 1.0 ? 'bg-[#10B981]/20 text-[#10B981]' : match.age === 0.5 ? 'bg-[#F97316]/20 text-[#F97316]' : 'bg-[#EF4444]/20 text-[#EF4444]'}`}>
                          Age {match.age === 1.0 ? '✓' : match.age === 0.5 ? '~' : '✗'}
                        </div>
                        <div className={`flex-1 px-3 py-2 rounded text-center ${match.gender === 1.0 ? 'bg-[#10B981]/20 text-[#10B981]' : 'bg-[#EF4444]/20 text-[#EF4444]'}`}>
                          Gender {match.gender === 1.0 ? '✓' : '✗'}
                        </div>
                        <div className={`flex-1 px-3 py-2 rounded text-center ${match.proximity >= 0.7 ? 'bg-[#10B981]/20 text-[#10B981]' : match.proximity >= 0.4 ? 'bg-[#F97316]/20 text-[#F97316]' : 'bg-[#EF4444]/20 text-[#EF4444]'}`}>
                          Proximity {match.proximity >= 0.7 ? '✓' : match.proximity >= 0.4 ? '~' : '✗'}
                        </div>
                      </div>
                    </div>

                    <div className="flex gap-3">
                      <Link
                        to={`/cases/${match.id}`}
                        className="px-4 py-2 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg flex items-center gap-2 transition-all duration-200"
                      >
                        <Eye className="w-4 h-4" />
                        View Case Details
                      </Link>
                      <button className="px-4 py-2 bg-[#F59E0B] hover:bg-[#D97706] text-white rounded-lg transition-all duration-200">
                        Alert Authorities
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

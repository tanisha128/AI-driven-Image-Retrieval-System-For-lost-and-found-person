import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Copy, Play } from 'lucide-react';
import UploadZone from '../components/UploadZone';

export default function DevTestPanel() {
  const [responses, setResponses] = useState<Record<string, any>>({});
  const [uploadStatus, setUploadStatus] = useState<'idle' | 'validating' | 'success' | 'error'>('idle');
  const [preview, setPreview] = useState<string>('');

  const endpoints = [
    { method: 'GET', url: '/health', label: 'Health Check' },
    { method: 'GET', url: '/milvus/ping', label: 'ChromaDB Ping' },
    { method: 'GET', url: '/cases/info', label: 'Cases Info' },
  ];

  const handleEndpointTest = (endpoint: string) => {
    setResponses({
      ...responses,
      [endpoint]: {
        status: 200,
        time: '47ms',
        data: { status: 'ok', timestamp: new Date().toISOString() },
      },
    });
  };

  const handleFileSelect = (file: File) => {
    setPreview(URL.createObjectURL(file));
    setUploadStatus('validating');
    setTimeout(() => setUploadStatus('success'), 1000);
  };

  return (
    <div className="min-h-screen bg-[#0A0E1A]">
      <div className="container mx-auto px-8 py-12 max-w-6xl">
        <Link to="/admin" className="inline-flex items-center gap-2 text-[#3B82F6] hover:text-[#60A5FA] mb-8">
          <ArrowLeft className="w-4 h-4" />
          Back to Admin
        </Link>

        <div className="mb-8">
          <h1 className="text-4xl font-bold text-white mb-2">Developer Test Panel</h1>
          <p className="text-[#9CA3AF]">Test API endpoints and pipeline functionality</p>
        </div>

        {/* Pipeline A - Store Case */}
        <div className="bg-[#111827] rounded-lg p-6 shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C] mb-6">
          <h2 className="text-2xl font-semibold text-white mb-4">Pipeline A — Store Case</h2>
          <p className="text-[#9CA3AF] mb-6">POST /cases/store</p>

          <div className="grid grid-cols-2 gap-6">
            <div>
              <UploadZone
                onFileSelect={handleFileSelect}
                status={uploadStatus}
                preview={preview}
                faceDetected={uploadStatus === 'success'}
                confidence={96}
              />

              <div className="mt-4 space-y-3">
                <input
                  type="text"
                  placeholder="First Name"
                  className="w-full px-4 py-2 bg-[#1C2539] border border-[#2A3A5C] rounded text-white focus:outline-none focus:ring-2 focus:ring-[#3B82F6]"
                />
                <input
                  type="text"
                  placeholder="Last Name"
                  className="w-full px-4 py-2 bg-[#1C2539] border border-[#2A3A5C] rounded text-white focus:outline-none focus:ring-2 focus:ring-[#3B82F6]"
                />
                <input
                  type="number"
                  placeholder="Age"
                  className="w-full px-4 py-2 bg-[#1C2539] border border-[#2A3A5C] rounded text-white focus:outline-none focus:ring-2 focus:ring-[#3B82F6]"
                />
              </div>

              <button
                onClick={() => handleEndpointTest('/cases/store')}
                className="mt-4 w-full px-4 py-3 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg flex items-center justify-center gap-2 transition-all duration-200"
              >
                <Play className="w-4 h-4" />
                Test Pipeline A
              </button>
            </div>

            <div>
              <div className="text-sm text-[#9CA3AF] mb-2">Request Payload</div>
              <div className="bg-[#0A0E1A] rounded-lg p-4 mb-4 border border-[#2A3A5C]">
                <pre className="text-xs text-[#10B981] font-mono overflow-x-auto">
{`{
  "first_name": "John",
  "last_name": "Doe",
  "age": 32,
  "photo": "<base64>",
  "location": "SF, CA"
}`}
                </pre>
              </div>

              {responses['/cases/store'] && (
                <>
                  <div className="flex justify-between items-center mb-2">
                    <div className="text-sm text-[#9CA3AF]">Response</div>
                    <div className="flex gap-3 text-xs">
                      <span className="text-[#10B981]">200 OK</span>
                      <span className="text-[#9CA3AF]">{responses['/cases/store'].time}</span>
                    </div>
                  </div>
                  <div className="bg-[#0A0E1A] rounded-lg p-4 border border-[#2A3A5C] relative">
                    <button className="absolute top-2 right-2 p-2 text-[#9CA3AF] hover:text-white">
                      <Copy className="w-4 h-4" />
                    </button>
                    <pre className="text-xs text-[#3B82F6] font-mono overflow-x-auto">
{JSON.stringify(responses['/cases/store'].data, null, 2)}
                    </pre>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Pipeline B - Search Sighting */}
        <div className="bg-[#111827] rounded-lg p-6 shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C] mb-6">
          <h2 className="text-2xl font-semibold text-white mb-4">Pipeline B — Search Sighting</h2>
          <p className="text-[#9CA3AF] mb-6">POST /cases/search</p>

          <div className="grid grid-cols-2 gap-6">
            <div>
              <div className="bg-[#1C2539] rounded-lg p-4 mb-4 border border-[#2A3A5C] h-48 flex items-center justify-center">
                <div className="text-center text-[#9CA3AF]">
                  <div className="text-4xl mb-2">📷</div>
                  <div>Upload sighting photo</div>
                </div>
              </div>

              <button
                onClick={() => handleEndpointTest('/cases/search')}
                className="w-full px-4 py-3 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg flex items-center justify-center gap-2 transition-all duration-200"
              >
                <Play className="w-4 h-4" />
                Test Pipeline B
              </button>
            </div>

            <div>
              {responses['/cases/search'] && (
                <div className="bg-[#0A0E1A] rounded-lg p-4 border border-[#2A3A5C]">
                  <pre className="text-xs text-[#10B981] font-mono overflow-x-auto">
{`{
  "matches": [
    {
      "person_id": "c7e4f2a9",
      "composite_score": 0.92,
      "face_similarity": 0.88,
      "label": "STRONG_MATCH"
    }
  ]
}`}
                  </pre>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* System Endpoints */}
        <div className="bg-[#111827] rounded-lg p-6 shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C]">
          <h2 className="text-2xl font-semibold text-white mb-6">System Endpoints</h2>

          <div className="space-y-4">
            {endpoints.map((endpoint) => (
              <div key={endpoint.url} className="bg-[#1C2539] rounded-lg p-4 border border-[#2A3A5C]">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-4">
                    <span className={`px-3 py-1 rounded text-xs font-semibold ${
                      endpoint.method === 'GET'
                        ? 'bg-[#10B981] text-white'
                        : 'bg-[#3B82F6] text-white'
                    }`}>
                      {endpoint.method}
                    </span>
                    <span className="font-mono text-white">{endpoint.url}</span>
                    <span className="text-[#9CA3AF]">{endpoint.label}</span>
                  </div>
                  <button
                    onClick={() => handleEndpointTest(endpoint.url)}
                    className="px-4 py-2 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded transition-all duration-200"
                  >
                    Test
                  </button>
                </div>

                {responses[endpoint.url] && (
                  <div className="mt-3 pt-3 border-t border-[#2A3A5C]">
                    <div className="flex gap-4 text-xs mb-2">
                      <span className="text-[#10B981]">Status: {responses[endpoint.url].status}</span>
                      <span className="text-[#9CA3AF]">Time: {responses[endpoint.url].time}</span>
                    </div>
                    <div className="bg-[#0A0E1A] rounded p-3">
                      <pre className="text-xs text-[#3B82F6] font-mono">
                        {JSON.stringify(responses[endpoint.url].data, null, 2)}
                      </pre>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

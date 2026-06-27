import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Play, Copy, CheckCircle2, XCircle } from 'lucide-react';
import * as api from '../utils/api';

interface EndpointConfig {
  category: string;
  method: 'GET' | 'POST' | 'PUT' | 'PATCH';
  path: string;
  label: string;
  description: string;
  requiresFile?: boolean;
  requiresBody?: boolean;
  sampleBody?: Record<string, any>;
  testFn?: () => Promise<any>;
}

export default function ApiReference() {
  const [responses, setResponses] = useState<Record<string, any>>({});
  const [loading, setLoading] = useState<Record<string, boolean>>({});
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const endpoints: EndpointConfig[] = [
    // Dashboard & Matches
    {
      category: 'Frontend API',
      method: 'GET',
      path: '/api/dashboard/stats',
      label: 'Dashboard Statistics',
      description: 'Get overview statistics for the dashboard',
      testFn: api.fetchDashboardStats,
    },
    {
      category: 'Frontend API',
      method: 'GET',
      path: '/api/matches',
      label: 'List All Matches',
      description: 'Retrieve all case matches with filtering options',
      testFn: () => api.fetchMatches(),
    },
    {
      category: 'Frontend API',
      method: 'PUT',
      path: '/api/matches/{match_id}/confirm',
      label: 'Confirm Match',
      description: 'Confirm a potential match as accurate',
    },
    {
      category: 'Frontend API',
      method: 'PUT',
      path: '/api/matches/{match_id}/reject',
      label: 'Reject Match',
      description: 'Reject a potential match as inaccurate',
    },
    {
      category: 'Frontend API',
      method: 'POST',
      path: '/api/missing/report',
      label: 'Report Missing Person (Pipeline A)',
      description: 'Store a missing person report with facial embedding',
      requiresFile: true,
    },
    {
      category: 'Frontend API',
      method: 'POST',
      path: '/api/found/report',
      label: 'Report Found Person (Pipeline B)',
      description: 'Report a found person / sighting and search against stored cases',
      requiresFile: true,
    },
    {
      category: 'Frontend API',
      method: 'POST',
      path: '/api/match/run',
      label: 'Run Full Matching Pipeline (B + C)',
      description: 'Execute complete matching with composite scoring',
      requiresFile: true,
    },

    // Postgres - Persons
    {
      category: 'Postgres API',
      method: 'GET',
      path: '/api/postgres/persons',
      label: 'List Persons',
      description: 'List all persons with optional filters',
      testFn: () => api.fetchPersons(),
    },
    {
      category: 'Postgres API',
      method: 'POST',
      path: '/api/postgres/persons',
      label: 'Create Person',
      description: 'Create a new person record',
      requiresBody: true,
      sampleBody: {
        record_type: 'missing',
        full_name: 'John Doe',
        reported_age: 32,
        gender: 'male',
      },
    },
    {
      category: 'Postgres API',
      method: 'GET',
      path: '/api/postgres/persons/{person_id}',
      label: 'Get Person Details',
      description: 'Retrieve detailed information about a specific person',
    },
    {
      category: 'Postgres API',
      method: 'PATCH',
      path: '/api/postgres/persons/{person_id}/status',
      label: 'Update Person Status',
      description: 'Update the status of a person record (open/matched/closed)',
    },
    {
      category: 'Postgres API',
      method: 'POST',
      path: '/api/postgres/locations',
      label: 'Create Location',
      description: 'Add location information to a person record',
      requiresBody: true,
      sampleBody: {
        person_id: 'uuid-here',
        location_type: 'last_seen',
        city: 'San Francisco',
        state: 'CA',
        country: 'USA',
      },
    },
    {
      category: 'Postgres API',
      method: 'POST',
      path: '/api/postgres/scars-marks',
      label: 'Create Scar/Mark',
      description: 'Add identifying marks or scars to a person record',
      requiresBody: true,
      sampleBody: {
        person_id: 'uuid-here',
        description: 'Scar on left cheek',
        body_part: 'face',
      },
    },
    {
      category: 'Postgres API',
      method: 'POST',
      path: '/api/postgres/match-results',
      label: 'Create Match Result',
      description: 'Manually create a match result record',
      requiresBody: true,
      sampleBody: {
        person_id: 'uuid-1',
        sighting_id: 'uuid-2',
        similarity_score: 0.92,
        label: 'STRONG_MATCH',
      },
    },

    // LFW Face Search
    {
      category: 'LFW Face Search',
      method: 'POST',
      path: '/api/lfw/search',
      label: 'Search Similar Faces',
      description: 'Search for similar faces in the LFW dataset',
      requiresFile: true,
    },
    {
      category: 'LFW Face Search',
      method: 'GET',
      path: '/api/lfw/stats',
      label: 'LFW Statistics',
      description: 'Get statistics about the LFW collection',
      testFn: api.fetchLFWStats,
    },
    {
      category: 'LFW Face Search',
      method: 'GET',
      path: '/api/lfw/persons',
      label: 'List LFW Persons',
      description: 'List all persons in the LFW dataset',
      testFn: () => api.fetchLFWPersons(),
    },
    {
      category: 'LFW Face Search',
      method: 'GET',
      path: '/api/lfw/persons/{person_id}',
      label: 'Get LFW Person Details',
      description: 'Get detailed information about a person in LFW dataset',
    },

    // System Endpoints
    {
      category: 'System',
      method: 'GET',
      path: '/health',
      label: 'Health Check',
      description: 'Check API health status',
      testFn: api.checkHealth,
    },
    {
      category: 'System',
      method: 'POST',
      path: '/upload/multipart',
      label: 'Upload Multipart',
      description: 'Upload a file using multipart form data',
      requiresFile: true,
    },
    {
      category: 'System',
      method: 'POST',
      path: '/upload/base64',
      label: 'Upload Base64',
      description: 'Upload a file using base64 encoding',
      requiresBody: true,
    },

    // Face Detection
    {
      category: 'Face Detection',
      method: 'POST',
      path: '/face-detection/yunet',
      label: 'YuNet Face Detection (Multipart)',
      description: 'Detect faces in an image using YuNet model',
      requiresFile: true,
    },
    {
      category: 'Face Detection',
      method: 'POST',
      path: '/face-detection/yunet/base64',
      label: 'YuNet Face Detection (Base64)',
      description: 'Detect faces using base64 encoded image',
      requiresBody: true,
    },

    // Face Recognition
    {
      category: 'Face Recognition',
      method: 'POST',
      path: '/face-recognition/sface',
      label: 'SFace Recognition (Multipart)',
      description: 'Extract face embeddings using SFace model',
      requiresFile: true,
    },
    {
      category: 'Face Recognition',
      method: 'POST',
      path: '/face-recognition/sface/base64',
      label: 'SFace Recognition (Base64)',
      description: 'Extract embeddings from base64 encoded image',
      requiresBody: true,
    },

    // Milvus
    {
      category: 'Milvus',
      method: 'GET',
      path: '/milvus/ping',
      label: 'Milvus Ping',
      description: 'Check Milvus connection status',
      testFn: api.pingMilvus,
    },
    {
      category: 'Milvus',
      method: 'POST',
      path: '/milvus/init',
      label: 'Initialize Milvus',
      description: 'Initialize Milvus collection',
      testFn: api.initMilvus,
    },

    // Cases
    {
      category: 'Cases',
      method: 'POST',
      path: '/cases/store',
      label: 'Store Case',
      description: 'Store a missing person case with embedding',
      requiresFile: true,
    },
    {
      category: 'Cases',
      method: 'POST',
      path: '/cases/search',
      label: 'Search Cases',
      description: 'Search for matching cases using sighting image',
      requiresFile: true,
    },
    {
      category: 'Cases',
      method: 'GET',
      path: '/cases/info',
      label: 'Database Info',
      description: 'Get information about the cases database',
      testFn: api.fetchCasesInfo,
    },
  ];

  const categories = Array.from(new Set(endpoints.map((e) => e.category)));

  const handleTest = async (endpoint: EndpointConfig) => {
    const key = endpoint.path;
    setLoading({ ...loading, [key]: true });

    try {
      let result;
      if (endpoint.testFn) {
        result = await endpoint.testFn();
      } else if (endpoint.requiresFile && selectedFile) {
        const formData = new FormData();
        formData.append('file', selectedFile);
        // Use fetch directly for demo purposes
        const response = await fetch(endpoint.path, {
          method: endpoint.method,
          body: formData,
        });
        result = await response.json();
      } else {
        result = { message: 'Test function not implemented or missing required data' };
      }

      setResponses({
        ...responses,
        [key]: {
          status: 'success',
          data: result,
          timestamp: new Date().toISOString(),
        },
      });
    } catch (error: any) {
      setResponses({
        ...responses,
        [key]: {
          status: 'error',
          data: error.message || 'Request failed',
          timestamp: new Date().toISOString(),
        },
      });
    } finally {
      setLoading({ ...loading, [key]: false });
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
  };

  return (
    <div className="min-h-screen bg-[#0A0E1A]">
      <div className="container mx-auto px-8 py-12 max-w-7xl">
        <Link to="/admin" className="inline-flex items-center gap-2 text-[#3B82F6] hover:text-[#60A5FA] mb-8">
          <ArrowLeft className="w-4 h-4" />
          Back to Admin
        </Link>

        <div className="mb-8">
          <h1 className="text-4xl font-bold text-white mb-2">API Reference</h1>
          <p className="text-[#9CA3AF]">
            Complete API documentation with interactive testing for Hope in Pixels v2.1.0
          </p>
        </div>

        {/* File Upload for Testing */}
        <div className="bg-[#111827] rounded-lg p-6 shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C] mb-8">
          <h3 className="text-xl font-semibold text-white mb-4">Test File Upload</h3>
          <input
            type="file"
            accept="image/*"
            onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
            className="block w-full text-sm text-[#9CA3AF]
              file:mr-4 file:py-2 file:px-4
              file:rounded file:border-0
              file:text-sm file:font-semibold
              file:bg-[#3B82F6] file:text-white
              hover:file:bg-[#2563EB] file:cursor-pointer"
          />
          {selectedFile && (
            <p className="mt-2 text-sm text-[#10B981]">
              Selected: {selectedFile.name}
            </p>
          )}
        </div>

        {/* Endpoints by Category */}
        {categories.map((category) => (
          <div
            key={category}
            className="bg-[#111827] rounded-lg p-6 shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C] mb-8"
          >
            <h2 className="text-2xl font-semibold text-white mb-6">{category}</h2>

            <div className="space-y-4">
              {endpoints
                .filter((e) => e.category === category)
                .map((endpoint) => {
                  const key = endpoint.path;
                  const response = responses[key];
                  const isLoading = loading[key];

                  return (
                    <div
                      key={key}
                      className="bg-[#1C2539] rounded-lg p-4 border border-[#2A3A5C]"
                    >
                      <div className="flex items-start justify-between mb-3">
                        <div className="flex-1">
                          <div className="flex items-center gap-4 mb-2">
                            <span
                              className={`px-3 py-1 rounded text-xs font-semibold ${
                                endpoint.method === 'GET'
                                  ? 'bg-[#10B981] text-white'
                                  : endpoint.method === 'POST'
                                  ? 'bg-[#3B82F6] text-white'
                                  : endpoint.method === 'PUT'
                                  ? 'bg-[#F59E0B] text-white'
                                  : 'bg-[#8B5CF6] text-white'
                              }`}
                            >
                              {endpoint.method}
                            </span>
                            <span className="font-mono text-sm text-white">{endpoint.path}</span>
                          </div>
                          <h3 className="text-white font-semibold mb-1">{endpoint.label}</h3>
                          <p className="text-sm text-[#9CA3AF]">{endpoint.description}</p>

                          {endpoint.requiresFile && (
                            <div className="mt-2 text-xs text-[#F59E0B]">
                              ⚠ Requires file upload
                            </div>
                          )}
                          {endpoint.requiresBody && endpoint.sampleBody && (
                            <div className="mt-3">
                              <div className="text-xs text-[#9CA3AF] mb-1">Sample Body:</div>
                              <div className="bg-[#0A0E1A] rounded p-2">
                                <pre className="text-xs text-[#10B981] font-mono overflow-x-auto">
                                  {JSON.stringify(endpoint.sampleBody, null, 2)}
                                </pre>
                              </div>
                            </div>
                          )}
                        </div>

                        {endpoint.testFn && (
                          <button
                            onClick={() => handleTest(endpoint)}
                            disabled={isLoading}
                            className="px-4 py-2 bg-[#3B82F6] hover:bg-[#2563EB] disabled:bg-[#374151] disabled:cursor-not-allowed text-white rounded transition-all duration-200 flex items-center gap-2"
                          >
                            {isLoading ? (
                              <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                            ) : (
                              <Play className="w-4 h-4" />
                            )}
                            Test
                          </button>
                        )}
                      </div>

                      {response && (
                        <div className="mt-4 pt-4 border-t border-[#2A3A5C]">
                          <div className="flex items-center justify-between mb-2">
                            <div className="flex items-center gap-2">
                              {response.status === 'success' ? (
                                <CheckCircle2 className="w-4 h-4 text-[#10B981]" />
                              ) : (
                                <XCircle className="w-4 h-4 text-[#EF4444]" />
                              )}
                              <span
                                className={`text-sm font-semibold ${
                                  response.status === 'success' ? 'text-[#10B981]' : 'text-[#EF4444]'
                                }`}
                              >
                                {response.status === 'success' ? 'Success' : 'Error'}
                              </span>
                              <span className="text-xs text-[#9CA3AF]">
                                {new Date(response.timestamp).toLocaleTimeString()}
                              </span>
                            </div>
                            <button
                              onClick={() =>
                                copyToClipboard(JSON.stringify(response.data, null, 2))
                              }
                              className="p-2 text-[#9CA3AF] hover:text-white transition-colors"
                            >
                              <Copy className="w-4 h-4" />
                            </button>
                          </div>
                          <div className="bg-[#0A0E1A] rounded p-3">
                            <pre className="text-xs text-[#3B82F6] font-mono overflow-x-auto max-h-64">
                              {JSON.stringify(response.data, null, 2)}
                            </pre>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

import { useState, useEffect, useMemo } from 'react';
import Sidebar from '../components/Sidebar';
import Header from '../components/Header';
import { Users, UserCheck, Target, FolderOpen, RefreshCw, AlertCircle } from 'lucide-react';
import {
  LineChart, Line, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from 'recharts';
import MumbaiHeatmap from '../components/MumbaiHeatmap';
import { fetchDashboardStats, fetchDashboardAnalytics, type DashboardStats, type AnalyticsData } from '../utils/api';
import { toast } from 'sonner';

// Color constants for charts
const GENDER_COLORS = ['#3B82F6', '#EC4899', '#8B5CF6'];

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    
    // Fetch both stats and analytics
    const [statsRes, analyticsRes] = await Promise.all([
      fetchDashboardStats(),
      fetchDashboardAnalytics()
    ]);
    
    if (statsRes.success) {
      setStats(statsRes.data);
    } else {
      setError(statsRes.message);
      toast.error(`Failed to load stats: ${statsRes.message}`);
    }
    
    if (analyticsRes.success) {
      setAnalytics(analyticsRes.data);
    } else {
      console.error('Analytics load failed:', analyticsRes.message);
    }
    
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  // ── KPI cards from real data ──────────────────────────────────────────────
  const kpiData = stats
    ? [
        {
          label: 'Total Missing Persons',
          value: stats.persons.total_missing.toLocaleString(),
          icon: Users,
          color: 'bg-blue-100 text-blue-600',
          sub: `${stats.persons.open_cases} open`,
        },
        {
          label: 'Total Found / Sightings',
          value: stats.persons.total_found.toLocaleString(),
          icon: UserCheck,
          color: 'bg-green-100 text-green-600',
          sub: `${stats.persons.resolved_cases} resolved`,
        },
        {
          label: 'AI Strong Matches',
          value: stats.matches.strong_matches.toLocaleString(),
          icon: Target,
          color: 'bg-yellow-100 text-yellow-600',
          sub: `${stats.matches.pending_review} pending review`,
        },
        {
          label: 'Active Cases',
          value: stats.persons.open_cases.toLocaleString(),
          icon: FolderOpen,
          color: 'bg-red-100 text-red-600',
          sub: `${stats.matches.total} total matches`,
        },
      ]
    : [];

  // ── Match score distribution (derived from real match counts) ────────────
  const matchDistribution = stats
    ? [
        { range: 'Strong (≥0.85)', count: stats.matches.strong_matches, fill: '#22C55E' },
        { range: 'Possible (0.65–0.84)', count: stats.matches.possible_matches ?? 0, fill: '#F59E0B' },
        { range: 'No Match (<0.65)', count: stats.matches.no_match_candidates ?? 0, fill: '#EF4444' },
      ]
    : [];

  // ── Vector DB pill ────────────────────────────────────────────────────────
  const vectorCount = stats?.vector_db.total_vectors ?? 0;

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />

      <div className="flex-1 ml-64">
        <Header title="Dashboard — Live Analytics" />

        <main className="p-8">
          {/* Error banner */}
          {error && (
            <div className="flex items-center gap-3 mb-6 p-4 bg-red-50 border border-red-200 rounded-xl text-red-700">
              <AlertCircle className="w-5 h-5 flex-shrink-0" />
              <span className="flex-1 text-sm">{error}</span>
              <button
                onClick={load}
                className="flex items-center gap-1 px-3 py-1.5 bg-red-100 hover:bg-red-200 rounded-lg text-xs font-medium transition-colors"
              >
                <RefreshCw className="w-3 h-3" /> Retry
              </button>
            </div>
          )}

          {/* KPI Cards */}
          <div className="grid grid-cols-4 gap-6 mb-8">
            {loading
              ? Array.from({ length: 4 }).map((_, i) => (
                  <div key={i} className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm animate-pulse">
                    <div className="h-4 bg-gray-200 rounded mb-4 w-3/4" />
                    <div className="h-8 bg-gray-200 rounded w-1/2" />
                  </div>
                ))
              : kpiData.map((kpi, i) => {
                  const Icon = kpi.icon;
                  return (
                    <div key={i} className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm hover:shadow-md transition-shadow">
                      <div className="flex items-start justify-between mb-4">
                        <div className="text-sm text-gray-600">{kpi.label}</div>
                        <div className={`w-10 h-10 ${kpi.color} rounded-full flex items-center justify-center`}>
                          <Icon className="w-5 h-5" />
                        </div>
                      </div>
                      <div className="text-3xl font-semibold text-gray-900 mb-1">{kpi.value}</div>
                      <div className="text-xs text-gray-500">{kpi.sub}</div>
                    </div>
                  );
                })}
          </div>

          {/* Middle Section */}
          <div className="grid grid-cols-2 gap-6 mb-8">
            {/* Left — Heatmap with real data */}
            <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">Case Location Heatmap — Mumbai</h2>
              <MumbaiHeatmap locations={analytics?.heatmap_locations || []} />
              <p className="text-xs text-gray-400 mt-2 text-center">
                {analytics?.heatmap_locations.length || 0} missing person locations mapped
              </p>
            </div>

            {/* Right — AI Match Score Distribution (real) */}
            <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">AI Match Confidence Distribution</h2>
              {loading ? (
                <div className="h-48 bg-gray-100 animate-pulse rounded-lg" />
              ) : (
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={matchDistribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#F0F0F0" />
                    <XAxis dataKey="range" stroke="#6B7280" fontSize={11} />
                    <YAxis stroke="#6B7280" fontSize={12} />
                    <Tooltip />
                    <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                      {matchDistribution.map((entry, i) => (
                        <Cell key={i} fill={entry.fill} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              )}

              {/* Thresholds Legend */}
              <div className="mt-4 grid grid-cols-3 gap-2 text-xs">
                <div className="flex items-center gap-1.5 p-2 bg-green-50 rounded-lg border border-green-200">
                  <span className="w-2 h-2 rounded-full bg-green-500 flex-shrink-0" />
                  <span className="text-green-700 font-medium">≥ 0.85 Strong</span>
                </div>
                <div className="flex items-center gap-1.5 p-2 bg-yellow-50 rounded-lg border border-yellow-200">
                  <span className="w-2 h-2 rounded-full bg-yellow-500 flex-shrink-0" />
                  <span className="text-yellow-700 font-medium">0.65–0.84 Possible</span>
                </div>
                <div className="flex items-center gap-1.5 p-2 bg-red-50 rounded-lg border border-red-200">
                  <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />
                  <span className="text-red-700 font-medium">&lt; 0.65 No Match</span>
                </div>
              </div>
            </div>
          </div>

          {/* Demographics Section */}
          <div className="grid grid-cols-2 gap-6 mb-8">
            {/* Age Distribution */}
            <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">Age Distribution</h2>
              {loading ? (
                <div className="h-64 bg-gray-100 animate-pulse rounded-lg" />
              ) : (
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={analytics?.age_distribution || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#F0F0F0" />
                    <XAxis dataKey="range" stroke="#6B7280" fontSize={11} />
                    <YAxis stroke="#6B7280" fontSize={12} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#3B82F6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              )}
              <p className="text-xs text-gray-500 mt-2 text-center">
                Age groups of reported cases
              </p>
            </div>

            {/* Gender Distribution */}
            <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">Gender Distribution</h2>
              {loading ? (
                <div className="h-64 bg-gray-100 animate-pulse rounded-lg" />
              ) : (
                <ResponsiveContainer width="100%" height={250}>
                  <PieChart>
                    <Pie
                      data={analytics?.gender_distribution || []}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({ gender, percent }) => `${gender} ${(percent * 100).toFixed(0)}%`}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="count"
                    >
                      {(analytics?.gender_distribution || []).map((entry, i) => (
                        <Cell key={`cell-${i}`} fill={GENDER_COLORS[i % GENDER_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              )}
              <div className="flex justify-center gap-4 mt-2 text-xs">
                <div className="flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: GENDER_COLORS[0] }} />
                  <span className="text-gray-600">Male</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: GENDER_COLORS[1] }} />
                  <span className="text-gray-600">Female</span>
                </div>
              </div>
            </div>
          </div>

          {/* Timeline & Area Analytics */}
          <div className="grid grid-cols-2 gap-6 mb-8">
            {/* Timeline Trends */}
            <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">Timeline Trends (Last 6 Months)</h2>
              {loading ? (
                <div className="h-64 bg-gray-100 animate-pulse rounded-lg" />
              ) : (
                <ResponsiveContainer width="100%" height={250}>
                  <LineChart data={analytics?.timeline_trends || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#F0F0F0" />
                    <XAxis dataKey="month" stroke="#6B7280" fontSize={11} />
                    <YAxis stroke="#6B7280" fontSize={12} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="missing" stroke="#EF4444" strokeWidth={2} dot={{ r: 4 }} name="Missing" />
                    <Line type="monotone" dataKey="found" stroke="#10B981" strokeWidth={2} dot={{ r: 4 }} name="Found" />
                  </LineChart>
                </ResponsiveContainer>
              )}
              <p className="text-xs text-gray-500 mt-2 text-center">
                Cases reported per month
              </p>
            </div>

            {/* Area-wise Statistics */}
            <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">Area-wise Statistics — Mumbai</h2>
              {loading ? (
                <div className="h-64 bg-gray-100 animate-pulse rounded-lg" />
              ) : (
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={analytics?.area_wise || []} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#F0F0F0" />
                    <XAxis type="number" stroke="#6B7280" fontSize={11} />
                    <YAxis dataKey="area" type="category" stroke="#6B7280" fontSize={11} width={80} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="missing" fill="#EF4444" name="Missing" />
                    <Bar dataKey="found" fill="#10B981" name="Found" />
                  </BarChart>
                </ResponsiveContainer>
              )}
              <p className="text-xs text-gray-500 mt-2 text-center">
                Cases by Mumbai area
              </p>
            </div>
          </div>

          {/* Match Similarity Analysis */}
          <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm mb-8">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">AI Match Similarity Distribution</h2>
            {loading ? (
              <div className="h-64 bg-gray-100 animate-pulse rounded-lg" />
            ) : (
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={analytics?.similarity_distribution || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#F0F0F0" />
                  <XAxis dataKey="range" stroke="#6B7280" fontSize={11} />
                  <YAxis stroke="#6B7280" fontSize={12} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#8B5CF6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
            <div className="mt-4 p-3 bg-purple-50 border border-purple-200 rounded-lg">
              <p className="text-sm text-purple-700">
                <strong>Recommended Threshold: ≥ 0.75</strong> — Scores above this indicate reliable matches with lower false-positive risk.
              </p>
            </div>
          </div>

          {/* Vector DB Info */}
          <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold text-gray-900">Vector Database Status</h2>
                <p className="text-sm text-gray-500 mt-1">ChromaDB — face embeddings indexed</p>
              </div>
              <div className="text-right">
                <div className="text-3xl font-bold text-blue-600">
                  {loading ? '—' : vectorCount.toLocaleString()}
                </div>
                <div className="text-xs text-gray-500">total embeddings</div>
              </div>
              <button
                onClick={load}
                className="flex items-center gap-2 px-4 py-2 bg-blue-50 hover:bg-blue-100 text-blue-600 rounded-lg font-medium text-sm transition-colors"
              >
                <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                Refresh
              </button>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}

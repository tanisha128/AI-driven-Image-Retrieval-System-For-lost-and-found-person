import { useState, useEffect, useCallback } from 'react';
import AdminSidebar from '../components/AdminSidebar';
import { Search, Filter, Eye, Grid3x3, List, RefreshCw, AlertCircle, Loader2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { fetchPersons, type PersonSummary } from '../utils/api';

type StatusFilter = 'All' | 'open' | 'matched' | 'closed';

const STATUS_MAP: Record<string, { label: string; color: string }> = {
  open:    { label: 'ACTIVE',   color: 'bg-[#F59E0B] text-white' },
  matched: { label: 'MATCHED',  color: 'bg-[#3B82F6] text-white' },
  closed:  { label: 'RESOLVED', color: 'bg-[#10B981] text-white' },
};

export default function CasesList() {
  const [viewMode, setViewMode]       = useState<'list' | 'grid'>('list');
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('All');
  const [persons, setPersons]         = useState<PersonSummary[]>([]);
  const [total, setTotal]             = useState(0);
  const [loading, setLoading]         = useState(true);
  const [error, setError]             = useState<string | null>(null);
  const [debouncedSearch, setDebouncedSearch] = useState('');

  // Debounce search input (300ms)
  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(searchQuery), 300);
    return () => clearTimeout(t);
  }, [searchQuery]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    const res = await fetchPersons({
      record_type: 'missing',
      status: statusFilter !== 'All' ? statusFilter : undefined,
      search: debouncedSearch || undefined,
      limit: 50,
    });
    if (res.success) {
      setPersons(res.data.persons);
      setTotal(res.data.total);
    } else {
      setError(res.message);
    }
    setLoading(false);
  }, [statusFilter, debouncedSearch]);

  useEffect(() => { load(); }, [load]);

  const statusBadge = (s: string) => {
    const m = STATUS_MAP[s] ?? { label: s.toUpperCase(), color: 'bg-[#6B7280] text-white' };
    return <span className={`px-3 py-1 rounded-full text-xs font-semibold ${m.color}`}>{m.label}</span>;
  };

  return (
    <div className="min-h-screen bg-[#0A0E1A]">
      <AdminSidebar />

      <div className="ml-64 p-8">
        <div className="mb-8 flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold text-white mb-2">Cases</h1>
            <p className="text-[#9CA3AF]">
              {loading ? 'Loading…' : `${total} missing person case${total !== 1 ? 's' : ''}`}
            </p>
          </div>
          <button
            onClick={load}
            className="flex items-center gap-2 px-4 py-2 bg-[#1C2539] border border-[#2A3A5C] text-[#9CA3AF] hover:text-white rounded-lg text-sm transition-colors"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>

        {/* Error banner */}
        {error && (
          <div className="flex items-center gap-3 mb-6 p-4 bg-red-900/30 border border-red-700 rounded-lg text-red-400">
            <AlertCircle className="w-5 h-5 flex-shrink-0" />
            <span className="flex-1 text-sm">{error}</span>
            <button onClick={load} className="px-3 py-1 bg-red-800/50 hover:bg-red-700/50 rounded text-xs">Retry</button>
          </div>
        )}

        {/* Search and Filters */}
        <div className="bg-[#111827] rounded-lg p-6 mb-6 shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C]">
          <div className="flex gap-4 mb-4">
            <div className="flex-1 relative">
              <Search className="w-5 h-5 text-[#9CA3AF] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search by name…"
                className="w-full pl-10 pr-4 py-3 bg-[#1C2539] border border-[#2A3A5C] rounded-lg text-white placeholder-[#4B5563] focus:outline-none focus:ring-2 focus:ring-[#3B82F6]"
              />
            </div>
            <button onClick={() => setViewMode('list')} className={`p-3 rounded-lg transition-all ${viewMode === 'list' ? 'bg-[#3B82F6] text-white' : 'bg-[#1C2539] text-[#9CA3AF] hover:text-white'}`}>
              <List className="w-5 h-5" />
            </button>
            <button onClick={() => setViewMode('grid')} className={`p-3 rounded-lg transition-all ${viewMode === 'grid' ? 'bg-[#3B82F6] text-white' : 'bg-[#1C2539] text-[#9CA3AF] hover:text-white'}`}>
              <Grid3x3 className="w-5 h-5" />
            </button>
          </div>

          <div className="flex gap-3">
            <Filter className="w-5 h-5 text-[#9CA3AF] mt-2" />
            {(['All', 'open', 'matched', 'closed'] as StatusFilter[]).map((s) => (
              <button
                key={s}
                onClick={() => setStatusFilter(s)}
                className={`px-4 py-2 rounded-lg transition-all capitalize ${
                  statusFilter === s ? 'bg-[#3B82F6] text-white' : 'bg-[#1C2539] text-[#9CA3AF] hover:text-white'
                }`}
              >
                {s === 'All' ? 'All' : STATUS_MAP[s]?.label ?? s}
              </button>
            ))}
          </div>
        </div>

        {/* Loading skeletons */}
        {loading && (
          <div className="space-y-2">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="bg-[#111827] rounded-lg h-14 border border-[#2A3A5C] animate-pulse" />
            ))}
          </div>
        )}

        {/* Empty state */}
        {!loading && persons.length === 0 && !error && (
          <div className="text-center py-20 text-[#4B5563]">
            <p className="text-lg">No cases found</p>
            <p className="text-sm mt-1">Try adjusting your search or filters</p>
          </div>
        )}

        {/* List View */}
        {!loading && viewMode === 'list' && persons.length > 0 && (
          <div className="bg-[#111827] rounded-lg shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C] overflow-hidden">
            <table className="w-full">
              <thead className="bg-[#1C2539]">
                <tr>
                  {['Person ID', 'Full Name', 'Age', 'Gender', 'Date Missing', 'Uploaded', 'Status', 'Actions'].map(h => (
                    <th key={h} className="text-left py-4 px-6 text-sm font-semibold text-[#9CA3AF]">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {persons.map((p) => (
                  <tr key={p.person_id} className="border-t border-[#2A3A5C] hover:bg-[#1C2539] transition-colors">
                    <td className="py-4 px-6 font-mono text-sm text-[#9CA3AF]">{p.person_id.slice(0, 12)}…</td>
                    <td className="py-4 px-6 text-white font-medium">{p.full_name}</td>
                    <td className="py-4 px-6 text-white">{p.reported_age ?? '—'}</td>
                    <td className="py-4 px-6 text-white capitalize">{p.gender ?? '—'}</td>
                    <td className="py-4 px-6 text-[#9CA3AF]">{p.date_of_incident ?? '—'}</td>
                    <td className="py-4 px-6 text-[#9CA3AF]">{p.created_at ? new Date(p.created_at).toLocaleDateString() : '—'}</td>
                    <td className="py-4 px-6">{statusBadge(p.status)}</td>
                    <td className="py-4 px-6">
                      <Link
                        to={`/cases/${p.person_id}`}
                        className="px-4 py-2 border border-[#3B82F6] text-[#3B82F6] rounded hover:bg-[#3B82F6] hover:text-white transition-all inline-flex items-center gap-2"
                      >
                        <Eye className="w-4 h-4" /> View
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Grid View */}
        {!loading && viewMode === 'grid' && persons.length > 0 && (
          <div className="grid grid-cols-3 gap-6">
            {persons.map((p) => (
              <div key={p.person_id} className="bg-[#111827] rounded-lg p-6 shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C] hover:border-[#3B82F6] transition-colors">
                <div className="w-full h-48 bg-[#2A3A5C] rounded-lg mb-4 flex items-center justify-center">
                  <div className="text-6xl">👤</div>
                </div>
                <div className="mb-3">{statusBadge(p.status)}</div>
                <h3 className="text-xl font-semibold text-white mb-2">{p.full_name}</h3>
                <div className="space-y-1 mb-4 text-sm text-[#9CA3AF]">
                  <div>Age: {p.reported_age ?? '—'} · {p.gender ?? 'Unknown'}</div>
                  <div>Missing since: {p.date_of_incident ?? '—'}</div>
                </div>
                <Link
                  to={`/cases/${p.person_id}`}
                  className="w-full px-4 py-2 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg transition-all inline-block text-center"
                >
                  View Details
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

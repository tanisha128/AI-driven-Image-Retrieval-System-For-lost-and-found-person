import { useState, useEffect } from 'react';
import Sidebar from '../components/Sidebar';
import Header from '../components/Header';
import { fetchMatches, confirmMatch, rejectMatch, resolveApiAssetUrl, type Match, fetchPersons, type PersonSummary, fetchDashboardStats } from '../utils/api';
import { Filter, ArrowRight, Check, X, Loader2, AlertCircle, RefreshCw } from 'lucide-react';

type FilterStatus = 'all' | 'pending' | 'confirmed' | 'rejected';

export default function Matches() {
  const [activeTab, setActiveTab] = useState<FilterStatus>('all');
  const [matches, setMatches] = useState<Match[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState<string | null>(null); // match_id being actioned
  const [personsMap, setPersonsMap] = useState<Record<string, PersonSummary>>({});
  const [counts, setCounts] = useState({ all: 0, pending: 0, confirmed: 0, rejected: 0 });
  const [searchQuery, setSearchQuery] = useState('');

  const load = async (status: FilterStatus = activeTab) => {
    setLoading(true);
    setError(null);
    const res = await fetchMatches(status === 'all' ? undefined : status, 50, 0);
    const statsRes = await fetchDashboardStats();

    if (res.success) {
      setMatches(res.data.matches);
      setTotal(res.data.total);
      
      if (statsRes.success) {
        setCounts({
          all: statsRes.data.matches.total || 0,
          pending: statsRes.data.matches.pending_review || 0,
          confirmed: statsRes.data.matches.confirmed || 0,
          rejected: statsRes.data.matches.rejected || 0,
        });
      }

      // Fetch persons to resolve image paths and names
      const personsRes = await fetchPersons({ limit: 1000 });
      if (personsRes.success) {
        const map: Record<string, PersonSummary> = {};
        personsRes.data.persons.forEach(p => {
          map[p.person_id] = p;
        });
        setPersonsMap(map);
      }
    } else {
      setError(res.message);
      toast.error(`Failed to load matches: ${res.message}`);
    }
    setLoading(false);
  };

  useEffect(() => { load(activeTab); }, [activeTab]);

  const handleConfirm = async (matchId: string) => {
    setActionLoading(matchId);
    const res = await confirmMatch(matchId);
    setActionLoading(null);
    if (res.success) {
      toast.success('Match confirmed — person status updated to matched');
      setMatches(prev =>
        prev.map(m => m.match_id === matchId ? { ...m, status: 'confirmed' } : m)
      );
    } else {
      toast.error(res.message || 'Failed to confirm match');
    }
  };

  const handleReject = async (matchId: string) => {
    setActionLoading(matchId);
    const res = await rejectMatch(matchId);
    setActionLoading(null);
    if (res.success) {
      toast.error('Match rejected');
      setMatches(prev =>
        prev.map(m => m.match_id === matchId ? { ...m, status: 'rejected' } : m)
      );
    } else {
      toast.error(res.message || 'Failed to reject match');
    }
  };

  const scorePercent = (score: number) => `${Math.round(score * 100)}%`;

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />
      <div className="flex-1 ml-64">
        <Header title="Matches" />
        <main className="p-8">

          {/* Error Banner */}
          {error && (
            <div className="flex items-center gap-3 mb-6 p-4 bg-red-50 border border-red-200 rounded-xl text-red-700">
              <AlertCircle className="w-5 h-5 flex-shrink-0" />
              <span className="flex-1 text-sm">{error}</span>
              <button onClick={() => load()} className="flex items-center gap-1 px-3 py-1.5 bg-red-100 hover:bg-red-200 rounded-lg text-xs font-medium">
                <RefreshCw className="w-3 h-3" /> Retry
              </button>
            </div>
          )}

          {/* Filter Tabs & Search */}
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2 mr-1">
                <Filter className="w-5 h-5 text-gray-500" />
                <span className="text-gray-700 font-medium text-sm">Filter by:</span>
              </div>
              
              <div className="flex gap-2">
                {(['all', 'pending', 'confirmed', 'rejected'] as FilterStatus[]).map(tab => (
                  <button
                    key={tab}
                    onClick={() => setActiveTab(tab)}
                    className={`px-5 py-2 rounded-lg text-sm font-medium capitalize transition-colors border ${
                      activeTab === tab
                        ? 'bg-blue-600 text-white border-blue-600 shadow-sm'
                        : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
                    }`}
                  >
                    {tab === 'all' ? 'All' : tab} ({counts[tab] || 0})
                  </button>
                ))}
              </div>
            </div>

            {/* Search Bar */}
            <div className="flex items-center">
              <input
                type="text"
                placeholder="Search by name..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                className="px-4 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 w-64 shadow-sm"
              />
            </div>
          </div>

          {/* Loading skeletons */}
          {loading && (
            <div className="space-y-4">
              {Array.from({ length: 3 }).map((_, i) => (
                <div key={i} className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm animate-pulse">
                  <div className="grid grid-cols-4 gap-4">
                    <div className="h-16 bg-gray-200 rounded-lg" />
                    <div className="h-16 bg-gray-200 rounded-lg" />
                    <div className="h-16 bg-gray-200 rounded-lg" />
                    <div className="h-8 bg-gray-200 rounded-lg" />
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Empty state */}
          {!loading && matches.length === 0 && !error && (
            <div className="text-center py-20 text-gray-400">
              <p className="text-lg font-medium">No matches found</p>
              <p className="text-sm mt-1">
                {activeTab !== 'all'
                  ? `No ${activeTab} matches yet`
                  : 'Run a sighting search to generate matches'}
              </p>
            </div>
          )}

          {/* Match Cards */}
          {!loading && (
            <div className="space-y-4">
              {matches
                .filter(match => {
                  if (!searchQuery) return true;
                  const missingName = match.missing_full_name || personsMap[match.person_id]?.full_name || 'Unknown Person';
                  const foundName = match.found_full_name || personsMap[match.sighting_id]?.full_name || 'Unknown Person';
                  const q = searchQuery.toLowerCase();
                  return (
                    missingName.toLowerCase().includes(q) ||
                    foundName.toLowerCase().includes(q)
                  );
                })
                .map(match => {
                const isActioning = actionLoading === match.match_id;
                const missingPerson = personsMap[match.person_id];
                const foundPerson = personsMap[match.sighting_id];
                const missingImage = resolveApiAssetUrl(match.missing_image_path || missingPerson?.image_path);
                const foundImage = resolveApiAssetUrl(match.found_image_path || foundPerson?.image_path);
                const missingName = match.missing_full_name || missingPerson?.full_name || 'Unknown Person';
                const foundName = match.found_full_name || foundPerson?.full_name || 'Unknown Person';
                
                const missingDate = missingPerson?.date_of_incident ? new Date(missingPerson.date_of_incident).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }) : 'Unknown';
                const foundDate = foundPerson?.date_of_incident 
                  ? new Date(foundPerson.date_of_incident).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }) 
                  : (match.created_at ? new Date(match.created_at).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }) : 'Unknown');

                return (
                  <div
                    key={match.match_id}
                    className="relative bg-white rounded-2xl p-6 border border-gray-200 shadow-sm hover:shadow-md transition-all flex items-center justify-between"
                  >
                    <div className="flex items-center flex-1 justify-between pr-20">
                      
                      {/* Missing Person (Left) */}
                      <div className="flex flex-col w-48">
                        {missingImage ? (
                          <img
                            src={missingImage}
                            alt="Missing person"
                            className="w-28 h-28 rounded-xl object-cover mb-3"
                          />
                        ) : (
                          <div className="w-28 h-28 rounded-xl border border-dashed border-gray-300 flex items-center justify-center text-gray-400 text-xs mb-3 bg-gray-50">
                            No photo
                          </div>
                        )}
                        <div className="font-semibold text-gray-900 truncate">{missingName}</div>
                        <div className="text-xs text-gray-500 mt-1">
                          Last seen: {missingDate}
                        </div>
                      </div>

                      {/* Match Score & Arrow (Center) */}
                      <div className="flex flex-col items-center justify-center px-8">
                        <div className="w-10 h-10 rounded-full bg-blue-50 flex items-center justify-center mb-3 text-blue-600">
                          <ArrowRight className="w-5 h-5" />
                        </div>
                        <div className="px-3 py-1 bg-yellow-100/60 text-yellow-700 text-xs font-semibold rounded-full border border-yellow-200/50">
                          {scorePercent(match.score)} Match
                        </div>
                      </div>

                      {/* Found Person (Right) */}
                      <div className="flex flex-col w-48">
                        {foundImage ? (
                          <img
                            src={foundImage}
                            alt="Found person"
                            className="w-28 h-28 rounded-xl object-cover mb-3"
                          />
                        ) : (
                          <div className="w-28 h-28 rounded-xl border border-dashed border-gray-300 flex items-center justify-center text-gray-400 text-xs mb-3 bg-gray-50">
                            No photo
                          </div>
                        )}
                        <div className="font-semibold text-gray-900 truncate">{foundName}</div>
                        <div className="text-xs text-gray-500 mt-1">
                          Found: {foundDate}
                        </div>
                      </div>
                    </div>

                    {/* Actions & Status (Far Right) */}
                    <div className="flex flex-col items-end justify-between self-stretch pl-6 h-[112px]">
                      <div className={`px-4 py-1 rounded-full text-xs font-medium capitalize ${
                        match.status === 'confirmed' ? 'bg-green-100 text-green-700' :
                        match.status === 'rejected' ? 'bg-red-100 text-red-700' :
                        'bg-blue-50 text-blue-600'
                      }`}>
                        {match.status}
                      </div>

                      {match.status === 'pending' && (
                        <div className="flex items-center gap-2 mt-auto">
                          <button
                            onClick={() => handleReject(match.match_id)}
                            disabled={isActioning}
                            className="p-2 bg-gray-100 hover:bg-gray-200 text-gray-600 rounded-lg transition-colors disabled:opacity-50"
                            title="Reject"
                          >
                            {isActioning ? <Loader2 className="w-4 h-4 animate-spin" /> : <X className="w-4 h-4" />}
                          </button>
                          <button
                            onClick={() => handleConfirm(match.match_id)}
                            disabled={isActioning}
                            className="flex items-center gap-1.5 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium transition-colors disabled:opacity-50"
                          >
                            {isActioning ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
                            Confirm
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

import { useParams, Link } from 'react-router-dom';
import AdminSidebar from '../components/AdminSidebar';
import { ArrowLeft, CheckCircle, XCircle, Phone, RefreshCw, MapPin, Loader2, AlertCircle } from 'lucide-react';
import ScoreBar from '../components/ScoreBar';
import { useState, useEffect } from 'react';
import { fetchMatches, confirmMatch, rejectMatch, type Match } from '../utils/api';
import { toast } from 'sonner';

export default function MatchReview() {
  const { match_id } = useParams<{ match_id: string }>();
  const [match, setMatch]       = useState<Match | null>(null);
  const [loading, setLoading]   = useState(true);
  const [error, setError]       = useState<string | null>(null);
  const [actioning, setActioning] = useState(false);

  useEffect(() => {
    // If no match_id in URL, load most-recent pending match instead
    fetchMatches('pending', 1, 0).then((res) => {
      if (res.success && res.data.matches.length > 0) {
        const m = match_id
          ? res.data.matches.find(x => x.match_id === match_id) ?? res.data.matches[0]
          : res.data.matches[0];
        setMatch(m ?? null);
      }
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [match_id]);

  const handleConfirm = async () => {
    if (!match) return;
    setActioning(true);
    const res = await confirmMatch(match.match_id);
    setActioning(false);
    if (res.success) {
      toast.success('Match confirmed — case status updated');
      setMatch({ ...match, status: 'confirmed' });
    } else {
      toast.error(res.message || 'Failed to confirm');
    }
  };

  const handleReject = async () => {
    if (!match) return;
    setActioning(true);
    const res = await rejectMatch(match.match_id);
    setActioning(false);
    if (res.success) {
      toast.error('Match rejected');
      setMatch({ ...match, status: 'rejected' });
    } else {
      toast.error(res.message || 'Failed to reject');
    }
  };

  const scorePct = match ? Math.round(match.score * 100) : 0;
  const isStrong = match && match.score >= 0.85;
  const isPossible = match && match.score >= 0.65 && match.score < 0.85;
  const gaugeColor = isStrong ? '#10B981' : isPossible ? '#F59E0B' : '#EF4444';
  const labelText  = isStrong ? 'STRONG MATCH' : isPossible ? 'POSSIBLE MATCH' : 'NO MATCH';

  return (
    <div className="min-h-screen bg-[#0A0E1A]">
      <AdminSidebar />
      <div className="ml-64 p-8">
        <Link to="/admin" className="inline-flex items-center gap-2 text-[#3B82F6] hover:text-[#60A5FA] mb-8">
          <ArrowLeft className="w-4 h-4" /> Back to Dashboard
        </Link>

        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white mb-2">Match Review</h1>
          <p className="text-[#9CA3AF]">Review AI-detected match and take action</p>
        </div>

        {/* Loading */}
        {loading && (
          <div className="flex justify-center py-20">
            <Loader2 className="w-10 h-10 text-[#3B82F6] animate-spin" />
          </div>
        )}

        {/* No match */}
        {!loading && !match && (
          <div className="text-center py-20 text-[#4B5563]">
            <p className="text-lg">No pending matches to review</p>
            <Link to="/admin/matches" className="text-[#3B82F6] text-sm mt-2 inline-block">
              View all matches →
            </Link>
          </div>
        )}

        {/* Match content */}
        {!loading && match && (
          <>
            {/* Side-by-side */}
            <div className="grid grid-cols-3 gap-6 mb-6">
              {/* Person ID panel */}
              <div className="bg-[#111827] rounded-lg p-6 border border-[#2A3A5C]">
                <div className="text-sm text-[#F59E0B] font-semibold mb-4">MISSING PERSON (Case)</div>
                <div className="w-full h-48 bg-[#2A3A5C] rounded-lg mb-4 flex items-center justify-center">
                  <div className="text-6xl">👤</div>
                </div>
                <div className="space-y-2">
                  <div className="text-sm text-[#9CA3AF]">Person ID</div>
                  <div className="font-mono text-sm text-white break-all">{match.person_id}</div>
                </div>
              </div>

              {/* Score gauge */}
              <div className="bg-[#111827] rounded-lg p-6 border border-[#2A3A5C] flex flex-col items-center justify-center">
                <div className="text-sm text-[#9CA3AF] mb-4">COMPOSITE MATCH SCORE</div>
                <div className="relative w-48 h-48 mb-6">
                  <svg className="w-full h-full transform -rotate-90">
                    <circle cx="96" cy="96" r="80" stroke="#2A3A5C" strokeWidth="16" fill="none" />
                    <circle
                      cx="96" cy="96" r="80"
                      stroke={gaugeColor}
                      strokeWidth="16" fill="none"
                      strokeDasharray={`${match.score * 502.4} 502.4`}
                      className="transition-all duration-1000"
                    />
                  </svg>
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-5xl font-bold text-white">{scorePct}%</div>
                  </div>
                </div>
                <div className="px-8 py-3 rounded-full font-semibold text-lg text-white" style={{ backgroundColor: gaugeColor }}>
                  {labelText}
                </div>
              </div>

              {/* Sighting details */}
              <div className="bg-[#111827] rounded-lg p-6 border border-[#2A3A5C]">
                <div className="text-sm text-[#3B82F6] font-semibold mb-4">SIGHTING DETAILS</div>
                <div className="w-full h-48 bg-[#2A3A5C] rounded-lg mb-4 flex items-center justify-center">
                  <div className="text-6xl">📷</div>
                </div>
                <div className="space-y-2">
                  <div>
                    <div className="text-sm text-[#9CA3AF]">Sighting ID</div>
                    <div className="font-mono text-sm text-white break-all">{match.sighting_id}</div>
                  </div>
                  <div>
                    <div className="text-sm text-[#9CA3AF]">Date</div>
                    <div className="text-white text-sm">
                      {match.created_at ? new Date(match.created_at).toLocaleString() : '—'}
                    </div>
                  </div>
                  <div>
                    <div className="text-sm text-[#9CA3AF]">Status</div>
                    <div className="text-white capitalize">{match.status}</div>
                  </div>
                </div>
              </div>
            </div>

            {/* Score breakdown */}
            <div className="bg-[#111827] rounded-lg p-6 border border-[#2A3A5C] mb-6">
              <h2 className="text-xl font-semibold text-white mb-4">Score Breakdown</h2>
              <ScoreBar label="Composite Score (face + age + gender + proximity)" score={match.score} />
              <div className="mt-4 bg-[#1C2539] rounded-lg p-4 border border-[#2A3A5C]">
                <div className="text-sm text-[#9CA3AF] mb-1">Label</div>
                <div className="font-mono text-sm text-white">{match.label}</div>
              </div>
            </div>

            {/* Actions — only show if still pending */}
            <div className="grid grid-cols-4 gap-4">
              <button
                onClick={handleConfirm}
                disabled={actioning || match.status !== 'pending'}
                className="px-6 py-4 bg-[#10B981] hover:bg-[#059669] disabled:opacity-40 text-white rounded-lg flex items-center justify-center gap-2 transition-all"
              >
                {actioning ? <Loader2 className="w-5 h-5 animate-spin" /> : <CheckCircle className="w-5 h-5" />}
                Confirm Match
              </button>
              <button
                onClick={handleReject}
                disabled={actioning || match.status !== 'pending'}
                className="px-6 py-4 border-2 border-[#EF4444] text-[#EF4444] hover:bg-[#EF4444] hover:text-white disabled:opacity-40 rounded-lg flex items-center justify-center gap-2 transition-all"
              >
                {actioning ? <Loader2 className="w-5 h-5 animate-spin" /> : <XCircle className="w-5 h-5" />}
                Dismiss False Positive
              </button>
              <button className="px-6 py-4 bg-[#F59E0B] hover:bg-[#D97706] text-white rounded-lg flex items-center justify-center gap-2 transition-all">
                <Phone className="w-5 h-5" /> Notify Authorities
              </button>
              <Link
                to="/admin/matches"
                className="px-6 py-4 border border-[#2A3A5C] text-[#9CA3AF] hover:bg-[#1C2539] hover:text-white rounded-lg flex items-center justify-center gap-2 transition-all"
              >
                <RefreshCw className="w-5 h-5" /> All Matches
              </Link>
            </div>

            {/* Status message if already actioned */}
            {match.status !== 'pending' && (
              <div className={`mt-4 p-4 rounded-lg border text-sm ${
                match.status === 'confirmed'
                  ? 'bg-green-900/20 border-green-700 text-green-400'
                  : 'bg-red-900/20 border-red-700 text-red-400'
              }`}>
                This match has already been <strong>{match.status}</strong>. No further action needed.
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

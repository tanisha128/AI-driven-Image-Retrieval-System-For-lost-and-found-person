import { useState, useEffect } from 'react';
import Sidebar from '../components/Sidebar';
import Header from '../components/Header';
import { Target, CheckCircle, UserPlus, Clock, RefreshCw, AlertCircle } from 'lucide-react';
import { fetchMatches, type Match } from '../utils/api';
import { toast } from 'sonner';

// Synthesise notifications from real match records + pending reports
interface Notification {
  id: string;
  type: 'match_found' | 'match_confirmed' | 'new_report';
  title: string;
  message: string;
  timestamp: string;
  read: boolean;
  match_id?: string;
}

function matchToNotification(m: Match): Notification {
  const ago = m.created_at
    ? timeAgo(new Date(m.created_at))
    : 'recently';

  if (m.status === 'confirmed') {
    return {
      id: `confirmed-${m.match_id}`,
      type: 'match_confirmed',
      title: 'Match Confirmed',
      message: `A match for person ${m.person_id.slice(0, 8)}… was confirmed (score: ${(m.score * 100).toFixed(0)}%)`,
      timestamp: ago,
      read: true,
      match_id: m.match_id,
    };
  }
  return {
    id: `found-${m.match_id}`,
    type: 'match_found',
    title: `New ${m.score >= 0.85 ? 'Strong' : 'Possible'} Match Found`,
    message: `A potential match for person ${m.person_id.slice(0, 8)}… with ${(m.score * 100).toFixed(0)}% confidence`,
    timestamp: ago,
    read: m.status !== 'pending',
    match_id: m.match_id,
  };
}

function timeAgo(date: Date): string {
  const diff = Math.floor((Date.now() - date.getTime()) / 1000);
  if (diff < 60) return `${diff}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

export default function Notifications() {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading]             = useState(true);
  const [error, setError]                 = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    // Fetch all matches (confirmed + pending) to derive notifications
    const [pendingRes, confirmedRes] = await Promise.all([
      fetchMatches('pending',   50, 0),
      fetchMatches('confirmed', 50, 0),
    ]);

    const all: Notification[] = [];
    if (pendingRes.success)   all.push(...pendingRes.data.matches.map(matchToNotification));
    if (confirmedRes.success) all.push(...confirmedRes.data.matches.map(matchToNotification));

    if (!pendingRes.success && !confirmedRes.success) {
      setError(pendingRes.message);
    }

    // Sort most-recent first
    all.sort((a, b) => (a.read === b.read ? 0 : a.read ? 1 : -1));
    setNotifications(all);
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const unreadCount = notifications.filter(n => !n.read).length;

  const markAsRead = (id: string) =>
    setNotifications(prev => prev.map(n => n.id === id ? { ...n, read: true } : n));

  const markAllAsRead = () =>
    setNotifications(prev => prev.map(n => ({ ...n, read: true })));

  const getIcon = (type: string) => {
    if (type === 'match_found')    return <Target className="w-5 h-5 text-blue-600" />;
    if (type === 'match_confirmed') return <CheckCircle className="w-5 h-5 text-green-600" />;
    return <UserPlus className="w-5 h-5 text-yellow-600" />;
  };

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />
      <div className="flex-1 ml-64">
        <Header title="Notifications" />
        <main className="p-8">
          <div className="max-w-4xl mx-auto">

            {/* Header */}
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-xl font-semibold text-gray-900">
                All Notifications
                {unreadCount > 0 && (
                  <span className="ml-2 px-2 py-0.5 bg-blue-600 text-white text-xs rounded-full">{unreadCount}</span>
                )}
              </h2>
              <div className="flex gap-3">
                <button
                  onClick={load}
                  className="flex items-center gap-2 px-3 py-1.5 bg-white border border-gray-200 hover:bg-gray-50 text-gray-600 rounded-lg text-sm"
                >
                  <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} /> Refresh
                </button>
                <button onClick={markAllAsRead} className="px-4 py-2 text-sm text-blue-600 hover:text-blue-700 font-medium">
                  Mark all as read
                </button>
              </div>
            </div>

            {/* Error */}
            {error && (
              <div className="flex items-center gap-3 mb-4 p-4 bg-red-50 border border-red-200 rounded-xl text-red-700">
                <AlertCircle className="w-5 h-5 flex-shrink-0" />
                <span className="text-sm">{error}</span>
                <button onClick={load} className="ml-auto text-xs px-3 py-1 bg-red-100 rounded-lg">Retry</button>
              </div>
            )}

            {/* Loading */}
            {loading && (
              <div className="space-y-3">
                {Array.from({ length: 4 }).map((_, i) => (
                  <div key={i} className="h-20 bg-white border border-gray-200 rounded-lg animate-pulse" />
                ))}
              </div>
            )}

            {/* Empty */}
            {!loading && notifications.length === 0 && !error && (
              <div className="text-center py-20 text-gray-400">
                <p className="text-lg">No notifications yet</p>
                <p className="text-sm mt-1">Match events will appear here when found</p>
              </div>
            )}

            {/* List */}
            {!loading && (
              <div className="space-y-3">
                {notifications.map((n) => (
                  <div
                    key={n.id}
                    className={`p-4 rounded-lg border transition-all ${
                      !n.read ? 'bg-blue-50 border-blue-200' : 'bg-white border-gray-200'
                    }`}
                  >
                    <div className="flex gap-4">
                      <div className="flex-shrink-0 mt-1">{getIcon(n.type)}</div>
                      <div className="flex-1">
                        <div className="flex items-start justify-between mb-1">
                          <h3 className="font-semibold text-gray-900">{n.title}</h3>
                          {!n.read && <span className="w-2 h-2 bg-blue-600 rounded-full flex-shrink-0 mt-1.5" />}
                        </div>
                        <p className="text-sm text-gray-600 mb-2">{n.message}</p>
                        <div className="flex items-center justify-between">
                          <span className="text-xs text-gray-500 flex items-center gap-1">
                            <Clock className="w-3 h-3" /> {n.timestamp}
                          </span>
                          {!n.read && (
                            <button
                              onClick={() => markAsRead(n.id)}
                              className="text-xs text-blue-600 hover:text-blue-700 font-medium"
                            >
                              Mark as read
                            </button>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}

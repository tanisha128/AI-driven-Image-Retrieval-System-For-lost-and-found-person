import AdminSidebar from '../components/AdminSidebar';
import { FileText, Eye, Target, CheckCircle, TrendingUp } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

export default function AdminDashboard() {
  const kpiData = [
    { label: 'Active Cases', value: '2,847', icon: FileText, color: 'bg-[#F59E0B]', change: '+12%' },
    { label: 'Sightings This Week', value: '1,234', icon: Eye, color: 'bg-[#3B82F6]', change: '+8%' },
    { label: 'Strong Matches Today', value: '47', icon: Target, color: 'bg-[#10B981]', change: '+23%' },
    { label: 'Resolved This Month', value: '89', icon: CheckCircle, color: 'bg-[#06B6D4]', change: '+15%' },
  ];

  const chartData = [
    { name: 'Strong', count: 847, fill: '#10B981' },
    { name: 'Possible', count: 1342, fill: '#F97316' },
    { name: 'No Match', count: 3241, fill: '#EF4444' },
  ];

  const recentMatches = [
    { id: 'c7e4f2a9', name: 'John Doe', score: 0.92, label: 'STRONG', time: '5 min ago' },
    { id: 'f3a2c8d1', name: 'Jane Smith', score: 0.78, label: 'POSSIBLE', time: '12 min ago' },
    { id: 'a9d3e1f7', name: 'Mike Johnson', score: 0.89, label: 'STRONG', time: '23 min ago' },
    { id: 'b2f1c9e4', name: 'Sarah Williams', score: 0.71, label: 'POSSIBLE', time: '45 min ago' },
    { id: 'd8a3f2c1', name: 'David Brown', score: 0.94, label: 'STRONG', time: '1 hour ago' },
  ];

  const systemHealth = [
    { service: 'ChromaDB', status: 'connected', color: 'bg-[#10B981]' },
    { service: 'PostgreSQL', status: 'connected', color: 'bg-[#10B981]' },
    { service: 'Face Detection Model', status: 'loaded', color: 'bg-[#10B981]' },
    { service: 'API Status', status: 'running', color: 'bg-[#10B981]' },
  ];

  return (
    <div className="min-h-screen bg-[#0A0E1A]">
      <AdminSidebar />

      <div className="ml-64 p-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white mb-2">Overview Dashboard</h1>
          <p className="text-[#9CA3AF]">Real-time system monitoring and case analytics</p>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-4 gap-6 mb-8">
          {kpiData.map((kpi, i) => {
            const Icon = kpi.icon;
            return (
              <div key={i} className="bg-[#111827] p-6 rounded-lg shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C]">
                <div className="flex items-center justify-between mb-4">
                  <div className={`w-12 h-12 ${kpi.color} rounded-lg flex items-center justify-center`}>
                    <Icon className="w-6 h-6 text-white" />
                  </div>
                  <div className="flex items-center gap-1 text-[#10B981] text-sm">
                    <TrendingUp className="w-4 h-4" />
                    {kpi.change}
                  </div>
                </div>
                <div className="text-3xl font-bold text-white mb-1">{kpi.value}</div>
                <div className="text-sm text-[#9CA3AF]">{kpi.label}</div>
              </div>
            );
          })}
        </div>

        <div className="grid grid-cols-3 gap-6 mb-8">
          {/* Match Distribution Chart */}
          <div className="col-span-2 bg-[#111827] p-6 rounded-lg shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C]">
            <h2 className="text-xl font-semibold text-white mb-6">Match Confidence Distribution</h2>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2A3A5C" />
                <XAxis dataKey="name" stroke="#9CA3AF" />
                <YAxis stroke="#9CA3AF" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1C2539',
                    border: '1px solid #2A3A5C',
                    borderRadius: '8px',
                    color: '#F9FAFB',
                  }}
                />
                <Bar dataKey="count" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* System Health */}
          <div className="bg-[#111827] p-6 rounded-lg shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C]">
            <h2 className="text-xl font-semibold text-white mb-6">System Health</h2>
            <div className="space-y-4">
              {systemHealth.map((item, i) => (
                <div key={i} className="flex items-center justify-between">
                  <div>
                    <div className="text-white font-medium">{item.service}</div>
                    <div className="text-sm text-[#9CA3AF] capitalize">{item.status}</div>
                  </div>
                  <div className={`w-3 h-3 ${item.color} rounded-full animate-pulse`} />
                </div>
              ))}
              <div className="pt-4 border-t border-[#2A3A5C]">
                <div className="text-sm text-[#9CA3AF]">Total Vectors Indexed</div>
                <div className="text-2xl font-bold text-white">12,847</div>
              </div>
            </div>
          </div>
        </div>

        {/* Recent Matches Table */}
        <div className="bg-[#111827] p-6 rounded-lg shadow-[0_4px_24px_rgba(0,0,0,0.4)] border border-[#2A3A5C]">
          <h2 className="text-xl font-semibold text-white mb-6">Recent Matches</h2>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-[#2A3A5C]">
                  <th className="text-left py-3 px-4 text-sm font-semibold text-[#9CA3AF]">Case ID</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-[#9CA3AF]">Person Name</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-[#9CA3AF]">Match Score</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-[#9CA3AF]">Label</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-[#9CA3AF]">Sighting Time</th>
                  <th className="text-left py-3 px-4 text-sm font-semibold text-[#9CA3AF]">Action</th>
                </tr>
              </thead>
              <tbody>
                {recentMatches.map((match) => (
                  <tr key={match.id} className="border-b border-[#2A3A5C] hover:bg-[#1C2539]">
                    <td className="py-4 px-4 font-mono text-sm text-[#9CA3AF]">{match.id}</td>
                    <td className="py-4 px-4 text-white">{match.name}</td>
                    <td className="py-4 px-4">
                      <div className="text-white font-semibold">{Math.round(match.score * 100)}%</div>
                    </td>
                    <td className="py-4 px-4">
                      <span className={`px-3 py-1 rounded-full text-xs font-semibold ${
                        match.label === 'STRONG'
                          ? 'bg-[#10B981] text-white'
                          : 'bg-[#F97316] text-white'
                      }`}>
                        {match.label}
                      </span>
                    </td>
                    <td className="py-4 px-4 text-[#9CA3AF]">{match.time}</td>
                    <td className="py-4 px-4">
                      <button className="px-4 py-2 border border-[#3B82F6] text-[#3B82F6] rounded hover:bg-[#3B82F6] hover:text-white transition-all duration-200">
                        Review
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

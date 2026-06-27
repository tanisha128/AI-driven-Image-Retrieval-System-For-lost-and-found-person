import { Link } from 'react-router-dom';
import { ArrowRight, Search, Scan, Bell } from 'lucide-react';
import { useState, useEffect } from 'react';

export default function LandingPage() {
  const [stats, setStats] = useState({ cases: 0, matches: 0, resolved: 0 });

  useEffect(() => {
    // Animated count-up effect
    const targets = { cases: 12847, matches: 3241, resolved: 847 };
    const duration = 2000;
    const steps = 60;
    const increment = duration / steps;

    let current = { cases: 0, matches: 0, resolved: 0 };
    const timer = setInterval(() => {
      current = {
        cases: Math.min(current.cases + Math.ceil(targets.cases / steps), targets.cases),
        matches: Math.min(current.matches + Math.ceil(targets.matches / steps), targets.matches),
        resolved: Math.min(current.resolved + Math.ceil(targets.resolved / steps), targets.resolved),
      };
      setStats(current);
      if (current.cases === targets.cases) clearInterval(timer);
    }, increment);

    return () => clearInterval(timer);
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-b from-[#0A0E1A] via-[#0F1420] to-[#1A1B3D]">
      {/* Hero Section */}
      <div className="container mx-auto px-8 py-24">
        <div className="text-center max-w-5xl mx-auto">
          <h1 className="text-6xl font-bold text-white mb-6">
            Bring Them Home
          </h1>
          <p className="text-xl text-[#9CA3AF] mb-12 max-w-2xl mx-auto">
            AI-powered face recognition to identify missing persons from sighting photos
          </p>

          <div className="flex gap-6 justify-center mb-16">
            <Link
              to="/report"
              className="px-8 py-4 bg-[#F59E0B] hover:bg-[#D97706] text-[#0A0E1A] rounded-lg transition-all duration-200 flex items-center gap-2"
            >
              <span>Report a Missing Person</span>
              <ArrowRight className="w-5 h-5" />
            </Link>
            <Link
              to="/sighting"
              className="px-8 py-4 border-2 border-[#3B82F6] text-[#3B82F6] hover:bg-[#3B82F6] hover:text-white rounded-lg transition-all duration-200 flex items-center gap-2"
            >
              <span>I Saw Someone</span>
              <Search className="w-5 h-5" />
            </Link>
          </div>

          {/* Stats Bar */}
          <div className="flex justify-center gap-12 py-8 border-t border-b border-[#2A3A5C]">
            <div className="text-center">
              <div className="text-4xl font-bold text-white mb-2">{stats.cases.toLocaleString()}</div>
              <div className="text-sm text-[#9CA3AF]">Cases Filed</div>
            </div>
            <div className="text-center">
              <div className="text-4xl font-bold text-[#10B981] mb-2">{stats.matches.toLocaleString()}</div>
              <div className="text-sm text-[#9CA3AF]">Matches Found</div>
            </div>
            <div className="text-center">
              <div className="text-4xl font-bold text-[#3B82F6] mb-2">{stats.resolved.toLocaleString()}</div>
              <div className="text-sm text-[#9CA3AF]">Resolved</div>
            </div>
          </div>
        </div>
      </div>

      {/* How It Works */}
      <div className="container mx-auto px-8 py-16">
        <h2 className="text-3xl font-bold text-white text-center mb-12">How It Works</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-5xl mx-auto">
          <div className="bg-[#111827] p-8 rounded-lg shadow-[0_4px_24px_rgba(0,0,0,0.4)]">
            <div className="w-16 h-16 bg-[#3B82F6] rounded-full flex items-center justify-center mb-6">
              <Scan className="w-8 h-8 text-white" />
            </div>
            <h3 className="text-xl font-semibold text-white mb-3">Upload Photo</h3>
            <p className="text-[#9CA3AF]">
              Upload a photo of a missing person or someone you've spotted. Our AI detects faces automatically.
            </p>
          </div>
          <div className="bg-[#111827] p-8 rounded-lg shadow-[0_4px_24px_rgba(0,0,0,0.4)]">
            <div className="w-16 h-16 bg-[#F59E0B] rounded-full flex items-center justify-center mb-6">
              <Search className="w-8 h-8 text-white" />
            </div>
            <h3 className="text-xl font-semibold text-white mb-3">AI Searches Database</h3>
            <p className="text-[#9CA3AF]">
              Advanced face recognition compares against thousands of cases using composite scoring.
            </p>
          </div>
          <div className="bg-[#111827] p-8 rounded-lg shadow-[0_4px_24px_rgba(0,0,0,0.4)]">
            <div className="w-16 h-16 bg-[#10B981] rounded-full flex items-center justify-center mb-6">
              <Bell className="w-8 h-8 text-white" />
            </div>
            <h3 className="text-xl font-semibold text-white mb-3">Alert & Notify</h3>
            <p className="text-[#9CA3AF]">
              Authorities are notified of strong matches instantly, bringing families one step closer to reunion.
            </p>
          </div>
        </div>
      </div>

      {/* Recent Activity */}
      <div className="container mx-auto px-8 py-16">
        <h2 className="text-3xl font-bold text-white text-center mb-8">Recent Activity</h2>
        <div className="max-w-3xl mx-auto space-y-4">
          {[
            { time: '2 min ago', action: 'Strong match found', confidence: 92, type: 'success' },
            { time: '15 min ago', action: 'New sighting reported', confidence: 78, type: 'possible' },
            { time: '1 hour ago', action: 'Case resolved', confidence: 95, type: 'success' },
            { time: '3 hours ago', action: 'Possible match found', confidence: 71, type: 'possible' },
          ].map((item, i) => (
            <div key={i} className="bg-[#111827] p-6 rounded-lg flex items-center justify-between border border-[#2A3A5C]">
              <div className="flex items-center gap-4">
                <div className={`w-3 h-3 rounded-full ${item.type === 'success' ? 'bg-[#10B981] animate-pulse' : 'bg-[#F97316]'}`} />
                <div>
                  <div className="text-white font-medium">{item.action}</div>
                  <div className="text-sm text-[#9CA3AF]">{item.time}</div>
                </div>
              </div>
              <div className={`px-4 py-2 rounded-full ${item.type === 'success' ? 'bg-[#10B981]/20 text-[#10B981]' : 'bg-[#F97316]/20 text-[#F97316]'}`}>
                {item.confidence}% confidence
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Footer */}
      <footer className="border-t border-[#2A3A5C] py-12 mt-16">
        <div className="container mx-auto px-8 text-center">
          <div className="text-2xl font-bold text-white mb-4">Hope in Pixels</div>
          <div className="text-[#9CA3AF] mb-4">
            Crisis Hotline: <span className="text-[#F59E0B] font-semibold">1-800-MISSING</span>
          </div>
          <div className="text-sm text-[#4B5563]">
            © 2026 Hope in Pixels. Powered by AI for a safer tomorrow.
          </div>
        </div>
      </footer>
    </div>
  );
}

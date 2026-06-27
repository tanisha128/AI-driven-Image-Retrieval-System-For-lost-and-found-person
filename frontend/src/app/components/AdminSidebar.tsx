import { Link, useLocation } from 'react-router-dom';
import { LayoutDashboard, FileText, Eye, Target, Activity, Settings, LogOut, User, BookOpen } from 'lucide-react';

export default function AdminSidebar() {
  const location = useLocation();

  const navItems = [
    { path: '/admin', icon: LayoutDashboard, label: 'Overview' },
    { path: '/admin/cases', icon: FileText, label: 'Cases' },
    { path: '/sighting', icon: Eye, label: 'Sightings' },
    { path: '/admin/matches/:id', icon: Target, label: 'Matches' },
    { path: '/dev-test', icon: Activity, label: 'Dev Test Panel' },
    { path: '/api-reference', icon: BookOpen, label: 'API Reference' },
    { path: '/settings', icon: Settings, label: 'Settings' },
  ];

  return (
    <div className="w-64 bg-[#111827] h-screen fixed left-0 top-0 border-r border-[#2A3A5C] flex flex-col">
      <div className="p-6 border-b border-[#2A3A5C]">
        <h1 className="text-2xl font-bold text-white">Hope in Pixels</h1>
        <div className="w-12 h-1 bg-[#F59E0B] mt-2 rounded-full" />
      </div>

      <nav className="flex-1 p-4">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = location.pathname === item.path;

          return (
            <Link
              key={item.path}
              to={item.path}
              className={`flex items-center gap-3 px-4 py-3 rounded-lg mb-2 transition-all duration-200 ${
                isActive
                  ? 'bg-[#3B82F6] text-white'
                  : 'text-[#9CA3AF] hover:bg-[#1C2539] hover:text-white'
              }`}
            >
              <Icon className="w-5 h-5" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="p-4 border-t border-[#2A3A5C]">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 bg-[#3B82F6] rounded-full flex items-center justify-center">
            <User className="w-5 h-5 text-white" />
          </div>
          <div className="flex-1">
            <div className="text-white font-medium">Admin User</div>
            <div className="text-xs text-[#9CA3AF]">Law Enforcement</div>
          </div>
        </div>
        <button className="w-full flex items-center gap-2 px-4 py-2 text-[#9CA3AF] hover:text-white hover:bg-[#1C2539] rounded-lg transition-all duration-200">
          <LogOut className="w-4 h-4" />
          <span>Logout</span>
        </button>
      </div>
    </div>
  );
}

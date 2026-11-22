import React from 'react';
import { Role } from '../types';
import { Shield, Radio, Truck, Building2, HeartHandshake, LineChart, Wifi, WifiOff } from 'lucide-react';

interface NavbarProps {
  currentRole: Role;
  onSelectRole: (role: Role) => void;
  isOffline: boolean;
  onToggleOffline: () => void;
  cachedCount: number;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentRole,
  onSelectRole,
  isOffline,
  onToggleOffline,
  cachedCount,
}) => {
  const navItems: { role: Role; label: string; icon: React.ReactNode }[] = [
    { role: 'commander', label: 'Commander', icon: <Shield className="w-4 h-4" /> },
    { role: 'citizen', label: 'Citizen', icon: <Radio className="w-4 h-4" /> },
    { role: 'rescuer', label: 'Rescuer', icon: <Truck className="w-4 h-4" /> },
    { role: 'hospital', label: 'Hospitals', icon: <Building2 className="w-4 h-4" /> },
    { role: 'volunteer', label: 'Volunteers', icon: <HeartHandshake className="w-4 h-4" /> },
    { role: 'evaluation', label: 'Evaluation', icon: <LineChart className="w-4 h-4" /> },
  ];

  return (
    <header className="bg-slate-950/90 border-b border-slate-800 sticky top-0 z-50 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3 flex flex-wrap items-center justify-between gap-4">
        
        {/* Brand */}
        <div className="flex items-center space-x-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-red-600 via-orange-500 to-amber-400 flex items-center justify-center shadow-lg shadow-red-500/20 text-white font-bold">
            LL
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="font-bold tracking-tight text-white text-base">Life Line 2.0</span>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-red-950 text-red-400 border border-red-800 font-semibold uppercase">
                Emergency AI
              </span>
            </div>
            <p className="text-[11px] text-slate-400 hidden sm:block">Smart Disaster Response & Resource Allocation</p>
          </div>
        </div>

        {/* Stakeholder Switcher */}
        <nav className="flex items-center bg-slate-900 border border-slate-800 rounded-xl p-1 gap-1 text-xs">
          {navItems.map((item) => {
            const isActive = currentRole === item.role;
            return (
              <button
                key={item.role}
                onClick={() => onSelectRole(item.role)}
                className={`px-3 py-1.5 rounded-lg flex items-center space-x-1.5 font-medium transition ${
                  isActive
                    ? 'bg-red-600 text-white shadow-md'
                    : 'text-slate-400 hover:text-white hover:bg-slate-800'
                }`}
              >
                {item.icon}
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Offline Status & Simulator */}
        <div className="flex items-center space-x-3 text-xs">
          <div
            className={`flex items-center space-x-1.5 px-2.5 py-1 rounded-full border ${
              isOffline
                ? 'bg-amber-950/80 text-amber-400 border-amber-800'
                : 'bg-emerald-950/80 text-emerald-400 border-emerald-800'
            }`}
          >
            <span className={`w-2 h-2 rounded-full ${isOffline ? 'bg-amber-400' : 'bg-emerald-400 animate-pulse'}`} />
            <span className="font-semibold">{isOffline ? 'Offline' : 'Online'}</span>
            {cachedCount > 0 && (
              <span className="ml-1 text-[10px] bg-amber-900 text-amber-200 px-1.5 rounded font-mono">
                {cachedCount} saved
              </span>
            )}
          </div>

          <button
            onClick={onToggleOffline}
            className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition flex items-center space-x-1"
          >
            {isOffline ? <Wifi className="w-3.5 h-3.5 text-emerald-400" /> : <WifiOff className="w-3.5 h-3.5 text-amber-400" />}
            <span>{isOffline ? 'Go Online' : 'Sim Offline'}</span>
          </button>
        </div>

      </div>
    </header>
  );
};

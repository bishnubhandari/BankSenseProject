'use client';

import { useAuth } from '@/contexts/AuthContext';
import { LogOut, User, Shield } from 'lucide-react';

export default function AdminHeader() {
    const { user, logout } = useAuth();

    return (
        <div className="bg-slate-900/50 border-b border-white/10 backdrop-blur-sm sticky top-0 z-50">
            <div className="max-w-7xl mx-auto px-6 py-4">
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <h1 className="text-2xl font-bold text-gradient">BankSense</h1>
                        {user?.role === 'admin' && (
                            <span className="px-3 py-1 bg-blue-500/20 text-blue-300 text-xs font-medium rounded-full flex items-center gap-1">
                                <Shield className="w-3 h-3" />
                                Admin
                            </span>
                        )}
                    </div>

                    <div className="flex items-center gap-4">
                        <div className="flex items-center gap-3 px-4 py-2 bg-white/5 rounded-lg border border-white/10">
                            <User className="w-4 h-4 text-slate-400" />
                            <div className="text-sm">
                                <p className="text-white font-medium">{user?.email}</p>
                                <p className="text-slate-400 text-xs capitalize">{user?.role}</p>
                            </div>
                        </div>

                        <button
                            onClick={logout}
                            className="flex items-center gap-2 px-4 py-2 bg-red-500/10 hover:bg-red-500/20 text-red-300 rounded-lg border border-red-500/20 hover:border-red-500/30 transition-all"
                        >
                            <LogOut className="w-4 h-4" />
                            <span className="text-sm font-medium">Logout</span>
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}

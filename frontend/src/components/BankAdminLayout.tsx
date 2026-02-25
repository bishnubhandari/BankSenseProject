'use client';

import { useAuth } from '@/contexts/AuthContext';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import ProtectedRoute from '@/components/ProtectedRoute';
import {
    LayoutDashboard,
    Settings,
    MessageSquare,
    BarChart3,
    FileText,
    LogOut,
    User,
    Building2,
    Menu,
    Zap,
    Code,
    Globe,
    Headphones
} from 'lucide-react';

interface Bank {
    id: number;
    name: string;
    slug: string;
    logo_url?: string;
}

export default function BankAdminLayout({ children }: { children: React.ReactNode }) {
    const { user, logout } = useAuth();
    const router = useRouter();
    const [banks, setBanks] = useState<Bank[]>([]);
    const [selectedBank, setSelectedBank] = useState<Bank | null>(null);

    useEffect(() => {
        if (user) {
            fetchMyBanks();
        }
    }, [user]);

    const fetchMyBanks = async () => {
        try {
            const token = localStorage.getItem('token');
            const response = await fetch('http://127.0.0.1:8000/api/auth/my-banks', {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });
            const data = await response.json();
            setBanks(data);
            if (data.length > 0) {
                setSelectedBank(data[0]);
            }
        } catch (error) {
            console.error('Error fetching banks:', error);
        }
    };

    // Helper to check permissions
    const hasPermission = (requiredPerm: string) => {
        if (!user || !user.role_model) return false;
        // Super Admin fallback (optional, but good for safety)
        if (user.role === 'admin') return true;

        const userPerms = user.role_model.permissions.map(p => p.codename);
        return userPerms.includes(requiredPerm);
    };

    const allNavItems = [
        {
            icon: LayoutDashboard,
            label: 'Dashboard',
            href: '/bank-admin/dashboard',
            permission: null // Public to all staff
        },
        {
            icon: Globe,
            label: 'Scraping Status',
            href: '/bank-admin/scraping',
            permission: 'kb.scrape'
        },
        {
            icon: Headphones,
            label: 'Live Support',
            href: '/bank-admin/support',
            permission: null
        },
        {
            icon: MessageSquare,
            label: 'Canned Responses',
            href: '/bank-admin/canned-responses',
            permission: null
        },
        {
            icon: Settings,
            label: 'LLM Configuration',
            href: '/bank-admin/llm-config',
            permission: 'bot.config'
        },
        {
            icon: MessageSquare,
            label: 'Chat Configuration',
            href: '/bank-admin/chat-config',
            permission: 'bot.config'
        },
        {
            icon: Code,
            label: 'API Services',
            href: '/bank-admin/endpoints',
            permission: 'tools.manage'
        },
        {
            icon: Menu,
            label: 'Menu Configuration',
            href: '/bank-admin/menu-config',
            permission: 'bot.config'
        },
        {
            icon: Zap,
            label: 'Tools Configuration',
            href: '/bank-admin/tools-config',
            permission: 'tools.manage'
        },
        {
            icon: FileText,
            label: 'Content Upload',
            href: '/bank-admin/content-upload',
            permission: 'kb.upload'
        },
        {
            icon: Code,
            label: 'Embed Code',
            href: '/bank-admin/embed',
            permission: 'bot.config'
        },
        {
            icon: MessageSquare,
            label: 'Chat Logs',
            href: '/bank-admin/chat-logs',
            permission: 'chat_logs.view'
        },
        {
            icon: BarChart3,
            label: 'Analytics',
            href: '/bank-admin/analytics',
            permission: 'analytics.view'
        },
        // Admin Sections
        {
            icon: Building2,
            label: 'Manage Banks',
            href: '/bank-admin/banks',
            permission: 'system.banks.manage'
        },
        {
            icon: User,
            label: 'Manage Users',
            href: '/bank-admin/users',
            permission: 'users.view'
        },
        {
            icon: Zap,
            label: 'Manage Roles',
            href: '/bank-admin/roles',
            permission: 'roles.view'
        },
    ];

    const navItems = allNavItems.filter(item => {
        if (!item.permission) return true; // Always show if no permission required
        return hasPermission(item.permission);
    });

    return (
        <ProtectedRoute>
            <div className="min-h-screen bg-slate-950 flex">
                {/* Sidebar */}
                <div className="w-64 bg-slate-900/50 border-r border-white/10 flex flex-col">
                    {/* Logo */}
                    <div className="p-6 border-b border-white/10">
                        <h1 className="text-xl font-bold text-gradient">BankSense</h1>
                        <p className="text-xs text-slate-400 mt-1">Bank Admin Portal</p>
                    </div>

                    {/* Bank Selector */}
                    {banks.length > 0 && (
                        <div className="p-4 border-b border-white/10">
                            <label className="text-xs text-slate-400 mb-2 block">Selected Bank</label>
                            <select
                                value={selectedBank?.id || ''}
                                onChange={(e) => {
                                    const bank = banks.find(b => b.id === parseInt(e.target.value));
                                    setSelectedBank(bank || null);
                                }}
                                className="w-full px-3 py-2 bg-slate-800 border border-white/10 rounded-lg text-white text-sm"
                            >
                                {banks.map(bank => (
                                    <option key={bank.id} value={bank.id}>{bank.name}</option>
                                ))}
                            </select>
                        </div>
                    )}

                    {/* Navigation */}
                    <nav className="flex-1 p-4 space-y-1">
                        {navItems.map((item) => (
                            <Link
                                key={item.href}
                                href={item.href}
                                className="flex items-center gap-3 px-4 py-3 text-slate-300 hover:bg-white/5 rounded-lg transition-colors"
                            >
                                <item.icon className="w-5 h-5" />
                                <span className="text-sm font-medium">{item.label}</span>
                            </Link>
                        ))}
                    </nav>

                    {/* User Info */}
                    <div className="p-4 border-t border-white/10">
                        <div className="flex items-center gap-3 mb-3">
                            <div className="w-10 h-10 bg-blue-500/20 rounded-full flex items-center justify-center">
                                <User className="w-5 h-5 text-blue-400" />
                            </div>
                            <div className="flex-1 min-w-0">
                                <p className="text-sm font-medium text-white truncate">{user?.email}</p>
                                <p className="text-xs text-slate-400 capitalize">{user?.role}</p>
                            </div>
                        </div>
                        <button
                            onClick={logout}
                            className="w-full flex items-center justify-center gap-2 px-4 py-2 bg-red-500/10 hover:bg-red-500/20 text-red-300 rounded-lg transition-colors text-sm"
                        >
                            <LogOut className="w-4 h-4" />
                            Logout
                        </button>
                    </div>
                </div>

                {/* Main Content */}
                <div className="flex-1 overflow-auto">
                    {children}
                </div>
            </div>
        </ProtectedRoute>
    );
}

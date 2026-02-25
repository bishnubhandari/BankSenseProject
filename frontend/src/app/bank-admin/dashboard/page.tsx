'use client';

import { useEffect, useState } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import { useAuth } from '@/contexts/AuthContext';
import {
    MessageSquare,
    Zap,
    DollarSign,
    Clock,
    TrendingUp,
    Database,
    RefreshCw
} from 'lucide-react';

export default function BankAdminDashboard() {
    const { user } = useAuth();
    const [stats, setStats] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [bankId, setBankId] = useState<number | null>(null);

    useEffect(() => {
        fetchBankId();
    }, [user]);

    useEffect(() => {
        if (bankId) {
            fetchStats();
        }
    }, [bankId]);

    const fetchBankId = async () => {
        try {
            const token = localStorage.getItem('token');
            const response = await fetch('http://127.0.0.1:8000/api/auth/my-banks', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const banks = await response.json();
            if (banks.length > 0) {
                setBankId(banks[0].id);
            }
        } catch (error) {
            console.error('Error fetching bank:', error);
        }
    };

    const fetchStats = async () => {
        try {
            const token = localStorage.getItem('token');
            const response = await fetch(`http://127.0.0.1:8000/api/analytics/bank/${bankId}/stats`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const data = await response.json();
            setStats(data);
        } catch (error) {
            console.error('Error fetching stats:', error);
        } finally {
            setLoading(false);
        }
    };

    const statCards = [
        {
            title: 'Total Chats',
            value: stats?.total_chats || 0,
            icon: MessageSquare,
            color: 'blue',
            subtitle: `${stats?.chats_today || 0} today`
        },
        {
            title: 'Total Tokens',
            value: (stats?.total_tokens || 0).toLocaleString(),
            icon: Zap,
            color: 'purple',
            subtitle: `${(stats?.tokens_today || 0).toLocaleString()} today`
        },
        {
            title: 'Estimated Cost',
            value: `$${stats?.estimated_cost_usd || 0}`,
            icon: DollarSign,
            color: 'green',
            subtitle: 'Total spend'
        },
        {
            title: 'Avg Response Time',
            value: `${stats?.avg_response_time_ms || 0}ms`,
            icon: Clock,
            color: 'orange',
            subtitle: 'Average'
        },
        {
            title: 'Documents Indexed',
            value: stats?.total_documents || 0,
            icon: Database,
            color: 'cyan',
            subtitle: `${stats?.completed_scraping_jobs || 0} jobs completed`
        },
        {
            title: 'Primary LLM Usage',
            value: stats?.primary_llm_usage || 0,
            icon: TrendingUp,
            color: 'pink',
            subtitle: `${stats?.fallback_llm_usage || 0} fallback`
        },
    ];

    return (
        <BankAdminLayout>
            <div className="p-8">
                {/* Header */}
                <div className="mb-8">
                    <h1 className="text-3xl font-bold text-white mb-2">Dashboard</h1>
                    <p className="text-slate-400">Overview of your bank's AI assistant performance</p>
                </div>

                {loading ? (
                    <div className="flex items-center justify-center h-64">
                        <div className="w-12 h-12 border-4 border-blue-500/30 border-t-blue-500 rounded-full animate-spin" />
                    </div>
                ) : (
                    <>
                        {/* Stats Grid */}
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
                            {statCards.map((card, index) => (
                                <div
                                    key={index}
                                    className="bg-slate-900/50 border border-white/10 rounded-xl p-6 hover:border-white/20 transition-colors"
                                >
                                    <div className="flex items-start justify-between mb-4">
                                        <div className={`p-3 bg-${card.color}-500/20 rounded-lg`}>
                                            <card.icon className={`w-6 h-6 text-${card.color}-400`} />
                                        </div>
                                    </div>
                                    <h3 className="text-2xl font-bold text-white mb-1">{card.value}</h3>
                                    <p className="text-sm text-slate-400 mb-1">{card.title}</p>
                                    <p className="text-xs text-slate-500">{card.subtitle}</p>
                                </div>
                            ))}
                        </div>

                        {/* Quick Actions */}
                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6">
                            <h2 className="text-xl font-bold text-white mb-4">Quick Actions</h2>
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                <button
                                    onClick={() => window.location.href = '/bank-admin/llm-config'}
                                    className="flex items-center gap-3 p-4 bg-blue-500/10 hover:bg-blue-500/20 border border-blue-500/20 rounded-lg transition-colors text-left"
                                >
                                    <RefreshCw className="w-5 h-5 text-blue-400" />
                                    <div>
                                        <p className="text-sm font-medium text-white">Configure LLM</p>
                                        <p className="text-xs text-slate-400">Update AI settings</p>
                                    </div>
                                </button>
                                <button
                                    onClick={() => window.location.href = '/bank-admin/chat-logs'}
                                    className="flex items-center gap-3 p-4 bg-purple-500/10 hover:bg-purple-500/20 border border-purple-500/20 rounded-lg transition-colors text-left"
                                >
                                    <MessageSquare className="w-5 h-5 text-purple-400" />
                                    <div>
                                        <p className="text-sm font-medium text-white">View Chat Logs</p>
                                        <p className="text-xs text-slate-400">See conversations</p>
                                    </div>
                                </button>
                                <button
                                    onClick={() => window.location.href = '/bank-admin/analytics'}
                                    className="flex items-center gap-3 p-4 bg-green-500/10 hover:bg-green-500/20 border border-green-500/20 rounded-lg transition-colors text-left"
                                >
                                    <TrendingUp className="w-5 h-5 text-green-400" />
                                    <div>
                                        <p className="text-sm font-medium text-white">View Analytics</p>
                                        <p className="text-xs text-slate-400">Detailed insights</p>
                                    </div>
                                </button>
                            </div>
                        </div>
                    </>
                )}
            </div>
        </BankAdminLayout>
    );
}

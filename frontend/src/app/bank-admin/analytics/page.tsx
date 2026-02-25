'use client';

import { useEffect, useState } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import { TrendingUp, Zap, DollarSign, Activity } from 'lucide-react';

export default function AnalyticsPage() {
    const [tokenUsage, setTokenUsage] = useState<any[]>([]);
    const [billing, setBilling] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [bankId, setBankId] = useState<number | null>(null);

    useEffect(() => {
        fetchBankId();
    }, []);

    useEffect(() => {
        if (bankId) {
            fetchAnalytics();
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
            console.error('Error:', error);
        }
    };

    const fetchAnalytics = async () => {
        try {
            const token = localStorage.getItem('token');

            // Fetch token usage
            const usageResponse = await fetch(`http://127.0.0.1:8000/api/analytics/bank/${bankId}/token-usage?days=30`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const usageData = await usageResponse.json();
            setTokenUsage(usageData);

            // Fetch billing
            const billingResponse = await fetch(`http://127.0.0.1:8000/api/analytics/bank/${bankId}/billing`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const billingData = await billingResponse.json();
            setBilling(billingData);
        } catch (error) {
            console.error('Error:', error);
        } finally {
            setLoading(false);
        }
    };

    return (
        <BankAdminLayout>
            <div className="p-8">
                <div className="mb-8">
                    <h1 className="text-3xl font-bold text-white mb-2">Analytics</h1>
                    <p className="text-slate-400">Detailed insights and usage metrics</p>
                </div>

                {loading ? (
                    <div className="flex items-center justify-center h-64">
                        <div className="w-12 h-12 border-4 border-blue-500/30 border-t-blue-500 rounded-full animate-spin" />
                    </div>
                ) : (
                    <>
                        {/* Billing Summary */}
                        {billing && (
                            <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-6">
                                <h2 className="text-xl font-bold text-white mb-4">Current Month - {billing.current_month.month}</h2>
                                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                                    <div>
                                        <p className="text-sm text-slate-400 mb-1">Total Chats</p>
                                        <p className="text-2xl font-bold text-white">{billing.current_month.total_chats}</p>
                                    </div>
                                    <div>
                                        <p className="text-sm text-slate-400 mb-1">Total Tokens</p>
                                        <p className="text-2xl font-bold text-white">{billing.current_month.total_tokens.toLocaleString()}</p>
                                    </div>
                                    <div>
                                        <p className="text-sm text-slate-400 mb-1">Estimated Cost</p>
                                        <p className="text-2xl font-bold text-green-400">${billing.current_month.estimated_cost_usd}</p>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Provider Breakdown */}
                        {billing?.provider_breakdown && billing.provider_breakdown.length > 0 && (
                            <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-6">
                                <h2 className="text-xl font-bold text-white mb-4">Provider Breakdown</h2>
                                <div className="space-y-3">
                                    {billing.provider_breakdown.map((provider: any, index: number) => (
                                        <div key={index} className="flex items-center justify-between p-4 bg-slate-800/50 rounded-lg">
                                            <div>
                                                <p className="font-medium text-white">{provider.provider} - {provider.model}</p>
                                                <p className="text-sm text-slate-400">{provider.requests} requests</p>
                                            </div>
                                            <div className="text-right">
                                                <p className="font-medium text-white">{provider.tokens.toLocaleString()} tokens</p>
                                                <p className="text-sm text-green-400">${provider.estimated_cost_usd}</p>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Token Usage Over Time */}
                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6">
                            <h2 className="text-xl font-bold text-white mb-4">Token Usage (Last 30 Days)</h2>
                            {tokenUsage.length === 0 ? (
                                <p className="text-slate-400 text-center py-8">No usage data available</p>
                            ) : (
                                <div className="overflow-x-auto">
                                    <table className="w-full">
                                        <thead className="border-b border-white/10">
                                            <tr>
                                                <th className="px-4 py-2 text-left text-sm text-slate-300">Date</th>
                                                <th className="px-4 py-2 text-right text-sm text-slate-300">Chats</th>
                                                <th className="px-4 py-2 text-right text-sm text-slate-300">Input Tokens</th>
                                                <th className="px-4 py-2 text-right text-sm text-slate-300">Output Tokens</th>
                                                <th className="px-4 py-2 text-right text-sm text-slate-300">Total Tokens</th>
                                            </tr>
                                        </thead>
                                        <tbody className="divide-y divide-white/5">
                                            {tokenUsage.map((day: any, index: number) => (
                                                <tr key={index} className="hover:bg-white/5">
                                                    <td className="px-4 py-3 text-sm text-white">{day.date}</td>
                                                    <td className="px-4 py-3 text-sm text-slate-300 text-right">{day.chat_count}</td>
                                                    <td className="px-4 py-3 text-sm text-slate-300 text-right">{day.input_tokens.toLocaleString()}</td>
                                                    <td className="px-4 py-3 text-sm text-slate-300 text-right">{day.output_tokens.toLocaleString()}</td>
                                                    <td className="px-4 py-3 text-sm text-white text-right font-medium">{day.total_tokens.toLocaleString()}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}
                        </div>
                    </>
                )}
            </div>
        </BankAdminLayout>
    );
}

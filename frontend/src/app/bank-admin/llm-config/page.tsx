'use client';

import { useEffect, useState } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import { useAuth } from '@/contexts/AuthContext';
import { Save, TestTube, AlertCircle, CheckCircle } from 'lucide-react';

const LLM_PROVIDERS = {
    gemini: {
        name: 'Google Gemini',
        models: ['gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-2.0-flash', 'gemini-pro-latest']
    },
    openai: {
        name: 'OpenAI',
        models: ['gpt-4o', 'gpt-4-turbo', 'gpt-3.5-turbo']
    },
    anthropic: {
        name: 'Anthropic Claude',
        models: ['claude-3-5-sonnet-20241022', 'claude-3-opus-20240229', 'claude-3-haiku-20240307']
    },
    ollama: {
        name: 'Ollama (Local)',
        models: ['llama3', 'mistral', 'codellama']
    }
};

export default function LLMConfigPage() {
    const { user } = useAuth();
    const [bank, setBank] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [message, setMessage] = useState<{ type: 'success' | 'error', text: string } | null>(null);

    const [config, setConfig] = useState({
        llm_mode: 'central',
        primary_llm_provider: 'gemini',
        primary_llm_model: 'gemini-2.5-flash',
        primary_llm_api_key: '',
        fallback_llm_provider: '',
        fallback_llm_model: '',
        fallback_llm_api_key: ''
    });

    useEffect(() => {
        fetchBankConfig();
    }, []);

    const fetchBankConfig = async () => {
        try {
            const token = localStorage.getItem('token');

            // Get user's banks
            const banksResponse = await fetch('http://127.0.0.1:8000/api/auth/my-banks', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const banks = await banksResponse.json();

            if (banks.length > 0) {
                const bankData = banks[0];
                setBank(bankData);

                // Set config from bank data
                setConfig({
                    llm_mode: bankData.llm_mode || 'central',
                    primary_llm_provider: bankData.primary_llm_provider || 'gemini',
                    primary_llm_model: bankData.primary_llm_model || 'gemini-2.5-flash',
                    primary_llm_api_key: bankData.primary_llm_api_key || '',
                    fallback_llm_provider: bankData.fallback_llm_provider || '',
                    fallback_llm_model: bankData.fallback_llm_model || '',
                    fallback_llm_api_key: bankData.fallback_llm_api_key || ''
                });
            }
        } catch (error) {
            console.error('Error fetching config:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleSave = async () => {
        setSaving(true);
        setMessage(null);

        try {
            const token = localStorage.getItem('token');
            const response = await fetch(`http://127.0.0.1:8000/api/admin/banks/${bank.id}`, {
                method: 'PUT',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(config)
            });

            if (response.ok) {
                setMessage({ type: 'success', text: 'LLM configuration saved successfully!' });
                fetchBankConfig(); // Refresh
            } else {
                throw new Error('Failed to save configuration');
            }
        } catch (error) {
            setMessage({ type: 'error', text: 'Failed to save configuration. Please try again.' });
        } finally {
            setSaving(false);
        }
    };

    if (loading) {
        return (
            <BankAdminLayout>
                <div className="flex items-center justify-center h-screen">
                    <div className="w-12 h-12 border-4 border-blue-500/30 border-t-blue-500 rounded-full animate-spin" />
                </div>
            </BankAdminLayout>
        );
    }

    return (
        <BankAdminLayout>
            <div className="p-8 max-w-4xl">
                {/* Header */}
                <div className="mb-8">
                    <h1 className="text-3xl font-bold text-white mb-2">LLM Configuration</h1>
                    <p className="text-slate-400">Configure AI models for {bank?.name}</p>
                </div>

                {/* Message */}
                {message && (
                    <div className={`mb-6 p-4 rounded-lg border flex items-start gap-3 ${message.type === 'success'
                            ? 'bg-green-500/10 border-green-500/20 text-green-300'
                            : 'bg-red-500/10 border-red-500/20 text-red-300'
                        }`}>
                        {message.type === 'success' ? (
                            <CheckCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
                        ) : (
                            <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
                        )}
                        <p className="text-sm">{message.text}</p>
                    </div>
                )}

                {/* LLM Mode Selection */}
                <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-6">
                    <h2 className="text-xl font-bold text-white mb-4">LLM Mode</h2>
                    <div className="space-y-3">
                        <label className="flex items-start gap-3 p-4 bg-slate-800/50 border border-white/10 rounded-lg cursor-pointer hover:border-blue-500/50 transition-colors">
                            <input
                                type="radio"
                                name="llm_mode"
                                value="central"
                                checked={config.llm_mode === 'central'}
                                onChange={(e) => setConfig({ ...config, llm_mode: e.target.value })}
                                className="mt-1"
                            />
                            <div>
                                <p className="font-medium text-white">Use BankSense Central LLM</p>
                                <p className="text-sm text-slate-400 mt-1">
                                    Use the centrally managed LLM provided by BankSense. No API key required.
                                </p>
                            </div>
                        </label>

                        <label className="flex items-start gap-3 p-4 bg-slate-800/50 border border-white/10 rounded-lg cursor-pointer hover:border-blue-500/50 transition-colors">
                            <input
                                type="radio"
                                name="llm_mode"
                                value="bank_level"
                                checked={config.llm_mode === 'bank_level'}
                                onChange={(e) => setConfig({ ...config, llm_mode: e.target.value })}
                                className="mt-1"
                            />
                            <div>
                                <p className="font-medium text-white">Use Bank-Level LLM</p>
                                <p className="text-sm text-slate-400 mt-1">
                                    Configure your own LLM with custom API keys. Full control over provider and model.
                                </p>
                            </div>
                        </label>
                    </div>
                </div>

                {/* Bank-Level Configuration (only shown when bank_level is selected) */}
                {config.llm_mode === 'bank_level' && (
                    <>
                        {/* Primary LLM */}
                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-6">
                            <h2 className="text-xl font-bold text-white mb-4">Primary LLM</h2>

                            <div className="space-y-4">
                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-2">
                                        Provider
                                    </label>
                                    <select
                                        value={config.primary_llm_provider}
                                        onChange={(e) => setConfig({
                                            ...config,
                                            primary_llm_provider: e.target.value,
                                            primary_llm_model: LLM_PROVIDERS[e.target.value as keyof typeof LLM_PROVIDERS].models[0]
                                        })}
                                        className="w-full px-4 py-3 bg-slate-800 border border-white/10 rounded-lg text-white"
                                    >
                                        {Object.entries(LLM_PROVIDERS).map(([key, value]) => (
                                            <option key={key} value={key}>{value.name}</option>
                                        ))}
                                    </select>
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-2">
                                        Model
                                    </label>
                                    <select
                                        value={config.primary_llm_model}
                                        onChange={(e) => setConfig({ ...config, primary_llm_model: e.target.value })}
                                        className="w-full px-4 py-3 bg-slate-800 border border-white/10 rounded-lg text-white"
                                    >
                                        {LLM_PROVIDERS[config.primary_llm_provider as keyof typeof LLM_PROVIDERS].models.map(model => (
                                            <option key={model} value={model}>{model}</option>
                                        ))}
                                    </select>
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-2">
                                        API Key
                                    </label>
                                    <input
                                        type="password"
                                        value={config.primary_llm_api_key}
                                        onChange={(e) => setConfig({ ...config, primary_llm_api_key: e.target.value })}
                                        placeholder="Enter your API key"
                                        className="w-full px-4 py-3 bg-slate-800 border border-white/10 rounded-lg text-white"
                                    />
                                </div>
                            </div>
                        </div>

                        {/* Fallback LLM */}
                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-6">
                            <h2 className="text-xl font-bold text-white mb-4">Fallback LLM (Optional)</h2>
                            <p className="text-sm text-slate-400 mb-4">
                                Configure a backup LLM that will be used if the primary fails.
                            </p>

                            <div className="space-y-4">
                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-2">
                                        Provider
                                    </label>
                                    <select
                                        value={config.fallback_llm_provider}
                                        onChange={(e) => setConfig({
                                            ...config,
                                            fallback_llm_provider: e.target.value,
                                            fallback_llm_model: e.target.value ? LLM_PROVIDERS[e.target.value as keyof typeof LLM_PROVIDERS].models[0] : ''
                                        })}
                                        className="w-full px-4 py-3 bg-slate-800 border border-white/10 rounded-lg text-white"
                                    >
                                        <option value="">None</option>
                                        {Object.entries(LLM_PROVIDERS).map(([key, value]) => (
                                            <option key={key} value={key}>{value.name}</option>
                                        ))}
                                    </select>
                                </div>

                                {config.fallback_llm_provider && (
                                    <>
                                        <div>
                                            <label className="block text-sm font-medium text-slate-300 mb-2">
                                                Model
                                            </label>
                                            <select
                                                value={config.fallback_llm_model}
                                                onChange={(e) => setConfig({ ...config, fallback_llm_model: e.target.value })}
                                                className="w-full px-4 py-3 bg-slate-800 border border-white/10 rounded-lg text-white"
                                            >
                                                {LLM_PROVIDERS[config.fallback_llm_provider as keyof typeof LLM_PROVIDERS].models.map(model => (
                                                    <option key={model} value={model}>{model}</option>
                                                ))}
                                            </select>
                                        </div>

                                        <div>
                                            <label className="block text-sm font-medium text-slate-300 mb-2">
                                                API Key
                                            </label>
                                            <input
                                                type="password"
                                                value={config.fallback_llm_api_key}
                                                onChange={(e) => setConfig({ ...config, fallback_llm_api_key: e.target.value })}
                                                placeholder="Enter your API key"
                                                className="w-full px-4 py-3 bg-slate-800 border border-white/10 rounded-lg text-white"
                                            />
                                        </div>
                                    </>
                                )}
                            </div>
                        </div>
                    </>
                )}

                {/* Save Button */}
                <div className="flex gap-4">
                    <button
                        onClick={handleSave}
                        disabled={saving}
                        className="flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        <Save className="w-5 h-5" />
                        {saving ? 'Saving...' : 'Save Configuration'}
                    </button>
                </div>
            </div>
        </BankAdminLayout>
    );
}

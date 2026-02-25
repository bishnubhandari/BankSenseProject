'use client';

import { useEffect, useState } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import { Save, MessageSquare, Upload } from 'lucide-react';
import AgenticChat from '@/components/AgenticChat';

export default function ChatConfigPage() {
    const [bankId, setBankId] = useState<number | null>(null);
    const [bankSlug, setBankSlug] = useState('');
    const [bankName, setBankName] = useState('');
    const [config, setConfig] = useState<{
        welcome_message: string;
        disclaimer_message: string;
        bot_avatar_url?: string;
    }>({
        welcome_message: '',
        disclaimer_message: '',
        bot_avatar_url: ''
    });
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [message, setMessage] = useState<{ type: 'success' | 'error', text: string } | null>(null);

    useEffect(() => {
        fetchBankAndConfig();
    }, []);

    const fetchBankAndConfig = async () => {
        try {
            const token = localStorage.getItem('token');

            // Get bank
            const banksResponse = await fetch('http://127.0.0.1:8000/api/auth/my-banks', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const banks = await banksResponse.json();

            if (banks.length > 0) {
                const bank = banks[0];
                setBankId(bank.id);
                setBankSlug(bank.slug);
                setBankName(bank.name);

                // Get config
                const configResponse = await fetch(`http://127.0.0.1:8000/api/agentic/banks/${bank.id}/config`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                const configData = await configResponse.json();
                setConfig(configData);
            }
        } catch (error) {
            console.error('Error:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleSave = async () => {
        setSaving(true);
        setMessage(null);

        try {
            const token = localStorage.getItem('token');
            const response = await fetch(`http://127.0.0.1:8000/api/agentic/banks/${bankId}/config`, {
                method: 'PUT',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(config)
            });

            if (response.ok) {
                setMessage({ type: 'success', text: 'Configuration saved successfully!' });
            } else {
                throw new Error('Failed to save');
            }
        } catch (error) {
            setMessage({ type: 'error', text: 'Failed to save configuration.' });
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
            <div className="p-8">
                <div className="mb-8">
                    <h1 className="text-3xl font-bold text-white mb-2">Chat Configuration</h1>
                    <p className="text-slate-400">Customize your chatbot's welcome message and disclaimer</p>
                </div>

                {message && (
                    <div className={`mb-6 p-4 rounded-lg border ${message.type === 'success'
                        ? 'bg-green-500/10 border-green-500/20 text-green-300'
                        : 'bg-red-500/10 border-red-500/20 text-red-300'
                        }`}>
                        {message.text}
                    </div>
                )}

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    {/* Configuration Form */}
                    <div className="space-y-6">
                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6">
                            <h2 className="text-xl font-bold text-white mb-4">Bot Persona</h2>
                            <div className="mb-4">
                                <label className="block text-sm font-medium text-slate-400 mb-2">Avatar</label>
                                <div className="flex gap-2">
                                    <input
                                        type="text"
                                        value={config.bot_avatar_url || ''}
                                        onChange={(e) => setConfig({ ...config, bot_avatar_url: e.target.value })}
                                        className="flex-1 px-4 py-3 bg-slate-800 border border-white/10 rounded-lg text-white focus:outline-none focus:border-blue-500"
                                        placeholder="https://example.com/avatar.png"
                                    />
                                    <label className="flex items-center justify-center px-4 py-2 bg-slate-800 hover:bg-slate-700 border border-white/10 rounded-lg cursor-pointer transition-colors group">
                                        <input
                                            type="file"
                                            className="hidden"
                                            accept="image/png, image/jpeg, image/jpg, image/svg+xml, image/webp"
                                            onChange={async (e) => {
                                                const file = e.target.files?.[0];
                                                if (!file || !bankId) return;

                                                const formData = new FormData();
                                                formData.append('file', file);

                                                try {
                                                    const token = localStorage.getItem('token');
                                                    // Upload logic
                                                    const response = await fetch(`http://127.0.0.1:8000/api/agentic/banks/${bankId}/upload-avatar`, {
                                                        method: 'POST',
                                                        headers: {
                                                            'Authorization': `Bearer ${token}`
                                                        },
                                                        body: formData
                                                    });

                                                    if (response.ok) {
                                                        const data = await response.json();
                                                        setConfig(prev => ({ ...prev, bot_avatar_url: data.avatar_url }));
                                                        setMessage({ type: 'success', text: 'Avatar uploaded successfully!' });
                                                    } else {
                                                        throw new Error('Upload failed');
                                                    }
                                                } catch (error) {
                                                    console.error(error);
                                                    setMessage({ type: 'error', text: 'Failed to upload avatar' });
                                                }
                                            }}
                                        />
                                        <Upload className="w-5 h-5 text-slate-400 group-hover:text-white" />
                                    </label>
                                </div>
                            </div>
                        </div>

                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6">
                            <h2 className="text-xl font-bold text-white mb-4">Welcome Message</h2>
                            <textarea
                                value={config.welcome_message}
                                onChange={(e) => setConfig({ ...config, welcome_message: e.target.value })}
                                rows={4}
                                className="w-full px-4 py-3 bg-slate-800 border border-white/10 rounded-lg text-white resize-none focus:outline-none focus:border-blue-500"
                                placeholder="Enter welcome message..."
                            />
                        </div>

                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6">
                            <h2 className="text-xl font-bold text-white mb-4">Disclaimer Message</h2>
                            <textarea
                                value={config.disclaimer_message}
                                onChange={(e) => setConfig({ ...config, disclaimer_message: e.target.value })}
                                rows={2}
                                className="w-full px-4 py-3 bg-slate-800 border border-white/10 rounded-lg text-white resize-none focus:outline-none focus:border-blue-500"
                                placeholder="Enter disclaimer message..."
                            />
                        </div>

                        <button
                            onClick={handleSave}
                            disabled={saving}
                            className="w-full flex items-center justify-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors disabled:opacity-50"
                        >
                            <Save className="w-5 h-5" />
                            {saving ? 'Saving...' : 'Save Configuration'}
                        </button>
                    </div>

                    {/* Live Preview */}
                    <div>
                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-4">
                            <h2 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                                <MessageSquare className="w-6 h-6" />
                                Live Preview
                            </h2>
                            <p className="text-sm text-slate-400 mb-4">
                                See how your chatbot will look with the current configuration
                            </p>
                        </div>

                        {bankSlug && (
                            <AgenticChat bankSlug={bankSlug} bankName={bankName} />
                        )}
                    </div>
                </div>
            </div>
        </BankAdminLayout>
    );
}

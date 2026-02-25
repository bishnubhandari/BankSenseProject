'use client';

import { useEffect, useState } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import { Save, Zap, CheckCircle, XCircle, Settings, ChevronDown, ChevronUp, Lock, ShieldCheck, KeyRound } from 'lucide-react';

interface Tool {
    id: number;
    name: string;
    display_name: string;
    description: string;
    requires_account_number: boolean;

    // Core Config
    is_enabled: boolean;
    api_endpoint: string | null;
    api_method: string;
    api_headers: string | null;

    // Mapping
    parameter_mapping: string | null;
    response_mapping: string | null;

    // Security Config
    requires_verification: boolean;
    verification_api: string | null;
    requires_otp: boolean;
    otp_channel: string; // mobile, email
    otp_gen_api: string | null;
    otp_verify_api: string | null;
}

export default function ToolsConfigPage() {
    const [bankId, setBankId] = useState<number | null>(null);
    const [tools, setTools] = useState<Tool[]>([]);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState<number | null>(null);
    const [expandedTool, setExpandedTool] = useState<number | null>(null);

    useEffect(() => {
        fetchBankAndTools();
    }, []);

    const fetchBankAndTools = async () => {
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

                // Get tools
                const toolsResponse = await fetch(`http://127.0.0.1:8000/api/agentic/banks/${bank.id}/tools`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                const toolsData = await toolsResponse.json();
                setTools(toolsData);
            }
        } catch (error) {
            console.error('Error:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleToggleTool = async (toolId: number, currentState: boolean) => {
        setSaving(toolId);
        try {
            const token = localStorage.getItem('token');
            const tool = tools.find(t => t.id === toolId);

            // We just update the is_enabled flag for this quick toggle
            const response = await fetch(`http://127.0.0.1:8000/api/agentic/banks/${bankId}/tools/${toolId}`, {
                method: 'PUT',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    is_enabled: !currentState,
                    api_endpoint: tool?.api_endpoint
                })
            });

            if (response.ok) {
                setTools(tools.map(t =>
                    t.id === toolId ? { ...t, is_enabled: !currentState } : t
                ));
            }
        } catch (error) {
            console.error('Error:', error);
        } finally {
            setSaving(null);
        }
    };

    const handleUpdateConfig = (toolId: number, field: keyof Tool, value: any) => {
        const tool = tools.find(t => t.id === toolId);
        if (!tool) return;

        // Optimistic update
        setTools(tools.map(t =>
            t.id === toolId ? { ...t, [field]: value } : t
        ));
    };

    const saveToolConfig = async (toolId: number) => {
        const tool = tools.find(t => t.id === toolId);
        if (!tool) return;
        setSaving(toolId);

        try {
            const token = localStorage.getItem('token');
            // Send full payload
            await fetch(`http://127.0.0.1:8000/api/agentic/banks/${bankId}/tools/${toolId}`, {
                method: 'PUT',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    is_enabled: tool.is_enabled,
                    api_endpoint: tool.api_endpoint,
                    api_method: tool.api_method,
                    api_headers: tool.api_headers,
                    parameter_mapping: tool.parameter_mapping,
                    response_mapping: tool.response_mapping,
                    // Security
                    requires_verification: tool.requires_verification,
                    verification_api: tool.verification_api,
                    requires_otp: tool.requires_otp,
                    otp_channel: tool.otp_channel,
                    otp_gen_api: tool.otp_gen_api,
                    otp_verify_api: tool.otp_verify_api
                })
            });
        } catch (error) {
            console.error('Error saving config:', error);
        } finally {
            setSaving(null);
        }
    }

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
            <div className="p-8 pb-20 max-w-7xl mx-auto">
                <div className="mb-8">
                    <h1 className="text-3xl font-bold text-white mb-2">Tools Configuration</h1>
                    <p className="text-slate-400">Manage tool-driven security policies, API endpoints, and data mapping.</p>
                </div>

                <div className="space-y-4">
                    {tools.map((tool) => (
                        <div key={tool.id} className="bg-slate-900/50 border border-white/10 rounded-xl overflow-hidden transition-all hover:border-white/20">
                            {/* Header / Summary */}
                            <div className="p-6 flex items-start justify-between">
                                <div className="flex-1">
                                    <div className="flex items-center gap-3 mb-2">
                                        <div className={`p-2 rounded-lg ${tool.is_enabled ? 'bg-blue-500/20 text-blue-400' : 'bg-slate-800 text-slate-500'}`}>
                                            <Zap className="w-5 h-5" />
                                        </div>
                                        <div>
                                            <h3 className="text-lg font-bold text-white leading-none mb-1">{tool.display_name}</h3>
                                            <div className="flex items-center gap-2">
                                                {tool.is_enabled ? (
                                                    <span className="text-xs text-green-400 font-medium flex items-center gap-1">
                                                        <CheckCircle className="w-3 h-3" /> Active
                                                    </span>
                                                ) : (
                                                    <span className="text-xs text-slate-500 font-medium">Disabled</span>
                                                )}
                                                {tool.requires_otp && (
                                                    <span className="text-xs px-1.5 py-0.5 rounded bg-yellow-500/10 text-yellow-500 border border-yellow-500/20 flex items-center gap-1">
                                                        <Lock className="w-3 h-3" /> Secure
                                                    </span>
                                                )}
                                            </div>
                                        </div>
                                    </div>
                                    <p className="text-sm text-slate-400 ml-11">{tool.description}</p>
                                </div>

                                <div className="flex gap-2 items-center">
                                    <button
                                        onClick={() => handleToggleTool(tool.id, tool.is_enabled)}
                                        disabled={saving === tool.id}
                                        className={`px-4 py-2 rounded-lg font-medium transition-colors text-sm ${tool.is_enabled
                                            ? 'bg-white/5 hover:bg-red-500/10 hover:text-red-400 text-slate-300'
                                            : 'bg-green-500 text-black hover:bg-green-400'
                                            }`}
                                    >
                                        {saving === tool.id ? 'Saving...' : tool.is_enabled ? 'Deactivate' : 'Activate'}
                                    </button>
                                    <button
                                        onClick={() => setExpandedTool(expandedTool === tool.id ? null : tool.id)}
                                        className={`p-2 rounded-lg transition-colors border ${expandedTool === tool.id
                                            ? 'bg-blue-500/10 border-blue-500/50 text-blue-400'
                                            : 'bg-white/5 border-transparent hover:bg-white/10 text-slate-400'}`}
                                    >
                                        <Settings className="w-5 h-5" />
                                    </button>
                                </div>
                            </div>

                            {/* Detail Configuration View */}
                            {expandedTool === tool.id && (
                                <div className="border-t border-white/10 bg-black/20 p-6 animate-in fade-in slide-in-from-top-2">

                                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">

                                        {/* Left Column: API & Security */}
                                        <div className="space-y-8">

                                            {/* 1. Core API Config */}
                                            <div className="space-y-4">
                                                <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                                                    <div className="w-1 h-4 bg-blue-500 rounded-full" /> API Configuration
                                                </h4>

                                                <div>
                                                    <label className="block text-xs font-medium text-slate-400 mb-1.5 uppercase tracking-wider">
                                                        Endpoint URL
                                                    </label>
                                                    <div className="flex gap-2">
                                                        <select
                                                            className="bg-slate-800 border border-white/10 rounded-lg text-white text-sm px-3 focus:outline-none focus:border-blue-500"
                                                            value={tool.api_method || 'POST'}
                                                            onChange={(e) => {
                                                                handleUpdateConfig(tool.id, 'api_method', e.target.value);
                                                                saveToolConfig(tool.id);
                                                            }}
                                                        >
                                                            <option value="GET">GET</option>
                                                            <option value="POST">POST</option>
                                                        </select>
                                                        <input
                                                            type="url"
                                                            value={tool.api_endpoint || ''}
                                                            onChange={(e) => handleUpdateConfig(tool.id, 'api_endpoint', e.target.value)}
                                                            onBlur={() => saveToolConfig(tool.id)}
                                                            placeholder="https://api.bank.com/v1/resource"
                                                            className="flex-1 px-4 py-2 bg-slate-800 border border-white/10 rounded-lg text-white text-sm focus:outline-none focus:border-blue-500 placeholder:text-slate-600"
                                                        />
                                                    </div>
                                                </div>

                                                <div>
                                                    <label className="block text-xs font-medium text-slate-400 mb-1.5">
                                                        Custom Headers (JSON)
                                                    </label>
                                                    <textarea
                                                        value={tool.api_headers || ''}
                                                        onChange={(e) => handleUpdateConfig(tool.id, 'api_headers', e.target.value)}
                                                        onBlur={() => saveToolConfig(tool.id)}
                                                        placeholder='{"X-API-Key": "secret"}'
                                                        className="w-full h-20 px-3 py-2 bg-slate-800 border border-white/10 rounded-lg text-white text-xs font-mono focus:outline-none focus:border-blue-500"
                                                    />
                                                </div>
                                            </div>

                                            {/* 2. Security Configuration */}
                                            <div className="space-y-4">
                                                <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                                                    <div className="w-1 h-4 bg-yellow-500 rounded-full" /> Security Policy
                                                </h4>

                                                <div className="bg-yellow-500/5 border border-yellow-500/10 rounded-lg p-4 space-y-4">
                                                    {/* Verification Switch */}
                                                    <div className="flex items-center justify-between">
                                                        <div>
                                                            <label className="text-sm font-medium text-white flex items-center gap-2">
                                                                <ShieldCheck className="w-4 h-4 text-yellow-500" />
                                                                Require Customer Verification
                                                            </label>
                                                            <p className="text-xs text-slate-400 mt-1">Validate Account/Mobile/Name before proceeding.</p>
                                                        </div>
                                                        <label className="relative inline-flex items-center cursor-pointer">
                                                            <input
                                                                type="checkbox"
                                                                checked={tool.requires_verification}
                                                                onChange={(e) => {
                                                                    handleUpdateConfig(tool.id, 'requires_verification', e.target.checked);
                                                                    saveToolConfig(tool.id);
                                                                }}
                                                                className="sr-only peer"
                                                            />
                                                            <div className="w-11 h-6 bg-slate-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-yellow-500"></div>
                                                        </label>
                                                    </div>

                                                    {tool.requires_verification && (
                                                        <div className="pl-4 border-l-2 border-yellow-500/20">
                                                            <label className="block text-xs text-yellow-500/80 mb-1">Verification API Endpoint</label>
                                                            <input
                                                                type="text"
                                                                value={tool.verification_api || ''}
                                                                onChange={(e) => handleUpdateConfig(tool.id, 'verification_api', e.target.value)}
                                                                onBlur={() => saveToolConfig(tool.id)}
                                                                className="w-full px-3 py-1.5 bg-slate-900 border border-white/10 rounded text-sm text-white focus:border-yellow-500/50 outline-none"
                                                                placeholder="https://api.bank.com/verify-customer"
                                                            />
                                                        </div>
                                                    )}

                                                    <div className="h-px bg-white/5 w-full" />

                                                    {/* OTP Switch */}
                                                    <div className="flex items-center justify-between">
                                                        <div>
                                                            <label className="text-sm font-medium text-white flex items-center gap-2">
                                                                <KeyRound className="w-4 h-4 text-yellow-500" />
                                                                Require OTP Validation
                                                            </label>
                                                            <p className="text-xs text-slate-400 mt-1">Send and verify 2FA code.</p>
                                                        </div>
                                                        <label className="relative inline-flex items-center cursor-pointer">
                                                            <input
                                                                type="checkbox"
                                                                checked={tool.requires_otp}
                                                                onChange={(e) => {
                                                                    handleUpdateConfig(tool.id, 'requires_otp', e.target.checked);
                                                                    saveToolConfig(tool.id);
                                                                }}
                                                                className="sr-only peer"
                                                            />
                                                            <div className="w-11 h-6 bg-slate-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-yellow-500"></div>
                                                        </label>
                                                    </div>

                                                    {tool.requires_otp && (
                                                        <div className="space-y-3 pl-4 border-l-2 border-yellow-500/20">
                                                            <div>
                                                                <label className="block text-xs text-yellow-500/80 mb-1">OTP Channel</label>
                                                                <select
                                                                    value={tool.otp_channel || 'mobile'}
                                                                    onChange={(e) => {
                                                                        handleUpdateConfig(tool.id, 'otp_channel', e.target.value);
                                                                        saveToolConfig(tool.id);
                                                                    }}
                                                                    className="w-full px-3 py-1.5 bg-slate-900 border border-white/10 rounded text-sm text-white focus:border-yellow-500/50 outline-none"
                                                                >
                                                                    <option value="mobile">Mobile (SMS)</option>
                                                                    <option value="email">Email</option>
                                                                    <option value="both">Both</option>
                                                                </select>
                                                            </div>
                                                            <div>
                                                                <label className="block text-xs text-yellow-500/80 mb-1">Generate OTP API</label>
                                                                <input
                                                                    type="text"
                                                                    value={tool.otp_gen_api || ''}
                                                                    onChange={(e) => handleUpdateConfig(tool.id, 'otp_gen_api', e.target.value)}
                                                                    onBlur={() => saveToolConfig(tool.id)}
                                                                    className="w-full px-3 py-1.5 bg-slate-900 border border-white/10 rounded text-sm text-white focus:border-yellow-500/50 outline-none"
                                                                    placeholder=".../generate-otp"
                                                                />
                                                            </div>
                                                            <div>
                                                                <label className="block text-xs text-yellow-500/80 mb-1">Verify OTP API</label>
                                                                <input
                                                                    type="text"
                                                                    value={tool.otp_verify_api || ''}
                                                                    onChange={(e) => handleUpdateConfig(tool.id, 'otp_verify_api', e.target.value)}
                                                                    onBlur={() => saveToolConfig(tool.id)}
                                                                    className="w-full px-3 py-1.5 bg-slate-900 border border-white/10 rounded text-sm text-white focus:border-yellow-500/50 outline-none"
                                                                    placeholder=".../verify-otp"
                                                                />
                                                            </div>
                                                        </div>
                                                    )}
                                                </div>
                                            </div>
                                        </div>

                                        {/* Right Column: Mapping */}
                                        <div className="space-y-4">
                                            <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                                                <div className="w-1 h-4 bg-purple-500 rounded-full" /> Data Mapping
                                            </h4>

                                            <div className="bg-slate-800/50 rounded-lg p-4 border border-white/5 space-y-4">
                                                <div>
                                                    <label className="block text-xs font-medium text-slate-400 mb-1.5 flex justify-between">
                                                        <span>Parameter Map (JSON)</span>
                                                        <span className="text-[10px] text-slate-500">{"{'api_param': 'workflow_var'}"}</span>
                                                    </label>
                                                    <textarea
                                                        value={tool.parameter_mapping || ''}
                                                        onChange={(e) => handleUpdateConfig(tool.id, 'parameter_mapping', e.target.value)}
                                                        onBlur={() => saveToolConfig(tool.id)}
                                                        placeholder='{"account": "accNo", "mobile": "mobNo"}'
                                                        className="w-full h-32 px-3 py-2 bg-slate-900 border border-white/10 rounded-lg text-white text-xs font-mono focus:outline-none focus:border-purple-500/50"
                                                    />
                                                </div>
                                                <div>
                                                    <label className="block text-xs font-medium text-slate-400 mb-1.5 flex justify-between">
                                                        <span>Response Template</span>
                                                        <span className="text-[10px] text-slate-500">Use {'{key}'} for fields</span>
                                                    </label>
                                                    <textarea
                                                        value={tool.response_mapping || ''}
                                                        onChange={(e) => handleUpdateConfig(tool.id, 'response_mapping', e.target.value)}
                                                        onBlur={() => saveToolConfig(tool.id)}
                                                        placeholder='Success! Your Ref ID is {ref_id}'
                                                        className="w-full h-32 px-3 py-2 bg-slate-900 border border-white/10 rounded-lg text-white text-xs font-mono focus:outline-none focus:border-purple-500/50"
                                                    />
                                                </div>
                                            </div>

                                            <div className="bg-blue-500/5 rounded-lg p-4 border border-blue-500/10">
                                                <h5 className="text-xs font-bold text-blue-400 mb-2">Available Inputs</h5>
                                                <p className="text-xs text-slate-400 mb-2">Use these variable names in your Parameter Map:</p>
                                                <div className="flex flex-wrap gap-2">
                                                    {['account_number', 'mobile_number', 'customer_name', 'dob', 'citizenship_no'].map(k => (
                                                        <span key={k} className="px-2 py-1 bg-slate-800 text-slate-300 text-[10px] font-mono rounded border border-white/5">
                                                            {k}
                                                        </span>
                                                    ))}
                                                    <span className="text-[10px] text-slate-500 italic">+ Workflow defined IDs</span>
                                                </div>
                                            </div>
                                        </div>

                                    </div>

                                </div>
                            )}
                        </div>
                    ))}
                </div>
            </div>
        </BankAdminLayout>
    );
}

'use client';

import { useState, useEffect } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import { useAuth } from '@/contexts/AuthContext';
import {
    Plus,
    Trash2,
    Save,
    Play,
    Loader2,
    Code,
    Key,
    Globe,
    CheckCircle,
    XCircle,
    ChevronRight,
    Lock,
    FileJson,
    List
} from 'lucide-react';

export default function EndpointsPage() {
    const { user } = useAuth();
    const [bankId, setBankId] = useState<number | null>(null);

    // Data Lists
    const [authConfigs, setAuthConfigs] = useState<any[]>([]);
    const [endpoints, setEndpoints] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);

    // Selection
    const [selectedType, setSelectedType] = useState<'auth' | 'endpoint' | null>(null);
    const [selectedId, setSelectedId] = useState<number | null>(null); // null means 'new'

    // Form State (Shared for both)
    const [formData, setFormData] = useState<any>({});
    const [isSaving, setIsSaving] = useState(false);

    // Test Runner State
    const [testResponse, setTestResponse] = useState<any>(null);
    const [isRunningTest, setIsRunningTest] = useState(false);
    const [activeTab, setActiveTab] = useState<'design' | 'test'>('design');

    useEffect(() => {
        fetchBankId();
    }, [user]);

    useEffect(() => {
        if (bankId) {
            fetchData();
        }
    }, [bankId]);

    const fetchBankId = async () => {
        try {
            const token = localStorage.getItem('token');
            const response = await fetch('http://127.0.0.1:8000/api/auth/my-banks', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const banks = await response.json();
            if (banks.length > 0) setBankId(banks[0].id);
        } catch (error) { console.error(error); }
    };

    const fetchData = async () => {
        setLoading(true);
        try {
            const [authRes, endRes] = await Promise.all([
                fetch(`http://127.0.0.1:8000/api/external/auth-configs/${bankId}`),
                fetch(`http://127.0.0.1:8000/api/external/endpoints/${bankId}`)
            ]);
            setAuthConfigs(await authRes.json());
            setEndpoints(await endRes.json());
        } catch (e) { console.error(e); }
        finally { setLoading(false); }
    };

    const handleSelectOption = (type: 'auth' | 'endpoint', id: number | null) => {
        setSelectedType(type);
        setSelectedId(id);
        setTestResponse(null);
        setActiveTab('design');

        if (id === null) {
            // New Item defaults
            if (type === 'auth') {
                setFormData({ name: 'New Auth Profile', type: 'basic', credentials: {} });
            } else {
                setFormData({
                    name: 'New Endpoint',
                    method: 'GET',
                    url: 'https://',
                    headers: {},
                    params: [],
                    auth_config_id: null
                });
            }
        } else {
            // Find existing
            const list = type === 'auth' ? authConfigs : endpoints;
            const item = list.find(x => x.id === id);
            setFormData(JSON.parse(JSON.stringify(item))); // Deep copy
        }
    };

    const handleSave = async () => {
        if (!bankId) return;
        setIsSaving(true);
        try {
            const endpoint = selectedType === 'auth' ? 'auth-configs' : 'endpoints';
            const method = selectedId ? 'PUT' : 'POST';
            const url = selectedId
                ? `http://127.0.0.1:8000/api/external/${endpoint}/${selectedId}`
                : `http://127.0.0.1:8000/api/external/${endpoint}`;

            // Prepare payload
            let payload = { ...formData, bankId: bankId, bank_id: bankId };

            // Parse JSON fields if they are currently strings (from text area editing)
            try {
                if (typeof payload.params === 'string') {
                    payload.params = JSON.parse(payload.params);
                }
                if (typeof payload.body_template === 'string') {
                    payload.body_template = JSON.parse(payload.body_template);
                }
            } catch (e) {
                alert('Invalid JSON in Parameters or Body Template');
                setIsSaving(false);
                return;
            }

            const res = await fetch(url, {
                method: method === 'PUT' && selectedType === 'auth' ? 'POST' : method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (res.ok) {
                fetchData();
                if (!selectedId) {
                    const newItem = await res.json();
                    setSelectedId(newItem.id);
                }
            } else {
                const err = await res.text();
                alert('Failed to save: ' + err);
            }
        } catch (e) {
            console.error(e);
            alert('Error saving');
        } finally {
            setIsSaving(false);
        }
    };

    const handleDelete = async () => {
        if (!selectedId || !confirm('Are you sure?')) return;
        const endpoint = selectedType === 'auth' ? 'auth-configs' : 'endpoints';
        await fetch(`http://127.0.0.1:8000/api/external/${endpoint}/${selectedId}`, { method: 'DELETE' });
        fetchData();
        setSelectedId(null);
        setSelectedType(null);
    };

    const runTest = async () => {
        setIsRunningTest(true);
        try {
            // Parse body_template if string
            let bodyTemplate = formData.body_template;
            if (typeof bodyTemplate === 'string') {
                try {
                    bodyTemplate = JSON.parse(bodyTemplate);
                } catch (e) {
                    alert('Invalid JSON in Body Template');
                    setIsRunningTest(false);
                    return;
                }
            }

            const payload: any = {
                method: formData.method,
                url: formData.url,
                headers: formData.headers || {},
                params: {},
                body: bodyTemplate,
                auth_config_id: formData.auth_config_id
            };

            // Handle Params
            let paramsData = formData.params;
            if (typeof paramsData === 'string') {
                try {
                    paramsData = JSON.parse(paramsData);
                } catch (e) {
                    alert('Invalid JSON in Parameters');
                    setIsRunningTest(false);
                    return;
                }
            }

            if (Array.isArray(paramsData)) {
                const pObj: any = {};
                paramsData.forEach((p: any) => pObj[p.name] = p.value || '');
                payload.params = pObj;
            } else if (typeof paramsData === 'object' && paramsData !== null) {
                payload.params = paramsData;
            }

            const res = await fetch('http://127.0.0.1:8000/api/external/test-execution', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            setTestResponse(data);
        } catch (e) {
            setTestResponse({ error: 'Failed to execute request' });
        } finally {
            setIsRunningTest(false);
        }
    }

    // --- Render Helpers ---

    const renderAuthEditor = () => (
        <div className="space-y-6">
            <div>
                <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Profile Name</label>
                <input
                    className="w-full bg-slate-900 border border-white/10 rounded p-2 text-white"
                    value={formData.name || ''}
                    onChange={e => setFormData({ ...formData, name: e.target.value })}
                />
            </div>
            <div>
                <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Auth Type</label>
                <select
                    className="w-full bg-slate-900 border border-white/10 rounded p-2 text-white"
                    value={formData.type || 'basic'}
                    onChange={e => setFormData({ ...formData, type: e.target.value, credentials: {} })}
                >
                    <option value="basic">Basic Auth (User/Pass)</option>
                    <option value="bearer">Bearer Token</option>
                    <option value="api_key">API Key</option>
                    <option value="none">No Auth</option>
                </select>
            </div>

            <div className="p-4 bg-slate-900/50 border border-white/5 rounded-lg">
                <h3 className="text-sm font-bold text-slate-300 mb-4 border-b border-white/5 pb-2">Credentials</h3>
                {formData.type === 'basic' && (
                    <div className="grid grid-cols-2 gap-4">
                        <input placeholder="Username" className="bg-slate-950 border border-white/10 rounded p-2 text-white"
                            value={formData.credentials?.username || ''}
                            onChange={e => setFormData({ ...formData, credentials: { ...formData.credentials, username: e.target.value } })}
                        />
                        <input placeholder="Password" type="password" className="bg-slate-950 border border-white/10 rounded p-2 text-white"
                            value={formData.credentials?.password || ''}
                            onChange={e => setFormData({ ...formData, credentials: { ...formData.credentials, password: e.target.value } })}
                        />
                    </div>
                )}
                {formData.type === 'bearer' && (
                    <input placeholder="Token" className="w-full bg-slate-950 border border-white/10 rounded p-2 text-white"
                        value={formData.credentials?.token || ''}
                        onChange={e => setFormData({ ...formData, credentials: { ...formData.credentials, token: e.target.value } })}
                    />
                )}
                {formData.type === 'api_key' && (
                    <div className="grid grid-cols-3 gap-4">
                        <input placeholder="Key Name (e.g. X-API-KEY)" className="bg-slate-950 border border-white/10 rounded p-2 text-white"
                            value={formData.credentials?.key || ''}
                            onChange={e => setFormData({ ...formData, credentials: { ...formData.credentials, key: e.target.value } })}
                        />
                        <input placeholder="Value" className="bg-slate-950 border border-white/10 rounded p-2 text-white"
                            value={formData.credentials?.value || ''}
                            onChange={e => setFormData({ ...formData, credentials: { ...formData.credentials, value: e.target.value } })}
                        />
                        <select className="bg-slate-950 border border-white/10 rounded p-2 text-white"
                            value={formData.credentials?.in || 'header'}
                            onChange={e => setFormData({ ...formData, credentials: { ...formData.credentials, in: e.target.value } })}
                        >
                            <option value="header">Header</option>
                            <option value="query">Query Param</option>
                        </select>
                    </div>
                )}
            </div>
        </div>
    );

    const renderEndpointEditor = () => (
        <div className="h-full flex flex-col">
            {/* Top Bar */}
            <div className="flex gap-2 mb-6">
                <select
                    className="bg-slate-900 border border-white/10 rounded-l p-3 text-white font-mono font-bold w-24"
                    value={formData.method || 'GET'}
                    onChange={e => setFormData({ ...formData, method: e.target.value })}
                >
                    <option>GET</option><option>POST</option><option>PUT</option><option>DELETE</option>
                </select>
                <input
                    className="flex-1 bg-slate-900 border-y border-r border-white/10 rounded-r p-3 text-white font-mono"
                    placeholder="https://api.example.com/v1/resource"
                    value={formData.url || ''}
                    onChange={e => setFormData({ ...formData, url: e.target.value })}
                />
            </div>

            {/* Tabs */}
            <div className="flex border-b border-white/10 mb-6">
                <button onClick={() => setActiveTab('design')} className={`px-4 py-2 text-sm font-bold border-b-2 transition-colors ${activeTab === 'design' ? 'border-blue-500 text-white' : 'border-transparent text-slate-400 hover:text-white'}`}>Configuration</button>
                <button onClick={() => setActiveTab('test')} className={`px-4 py-2 text-sm font-bold border-b-2 transition-colors ${activeTab === 'test' ? 'border-green-500 text-white' : 'border-transparent text-slate-400 hover:text-white'}`}>Test & Run</button>
            </div>

            <div className="flex-1 overflow-auto">
                {activeTab === 'design' ? (
                    <div className="space-y-6 max-w-3xl">
                        <div>
                            <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Name</label>
                            <input className="w-full bg-slate-900 border border-white/10 rounded p-2 text-white" value={formData.name || ''} onChange={e => setFormData({ ...formData, name: e.target.value })} />
                        </div>
                        <div>
                            <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Auth Profile</label>
                            <div className="flex gap-2">
                                <select className="flex-1 bg-slate-900 border border-white/10 rounded p-2 text-white" value={formData.auth_config_id || ''} onChange={e => setFormData({ ...formData, auth_config_id: e.target.value ? parseInt(e.target.value) : null })}>
                                    <option value="">None / Inherit / No Auth</option>
                                    {authConfigs.map(a => <option key={a.id} value={a.id}>{a.name} ({a.type})</option>)}
                                </select>
                                <button className="p-2 bg-slate-800 rounded hover:bg-slate-700"><CheckCircle className="w-4 h-4 text-green-400" /></button>
                            </div>
                        </div>

                        {/* Params Editor - Simplified as JSON for now */}
                        <div>
                            <label className="block text-xs uppercase text-slate-500 font-bold mb-1 flex items-center gap-2"><List className="w-3 h-3" /> Parameters (JSON List) - e.g. {'[{"name":"q", "required":true}]'}</label>
                            <textarea
                                className="w-full h-32 bg-slate-900 border border-white/10 rounded p-3 text-slate-300 font-mono text-xs"
                                value={typeof formData.params === 'string' ? formData.params : JSON.stringify(formData.params, null, 2)}
                                onChange={e => setFormData({ ...formData, params: e.target.value })}
                                placeholder={`[\n  { "name": "q", "value": "test" }\n]`}
                            />
                        </div>
                        {/* Body Template */}
                        <div>
                            <label className="block text-xs uppercase text-slate-500 font-bold mb-1 flex items-center gap-2"><FileJson className="w-3 h-3" /> Body Template (JSON)</label>
                            <textarea
                                className="w-full h-40 bg-slate-900 border border-white/10 rounded p-3 text-slate-300 font-mono text-xs"
                                value={typeof formData.body_template === 'string' ? formData.body_template : JSON.stringify(formData.body_template, null, 2)}
                                onChange={e => setFormData({ ...formData, body_template: e.target.value })}
                            />
                        </div>
                    </div>
                ) : (
                    <div className="h-full flex flex-col">
                        <div className="bg-slate-900 rounded-lg p-4 border border-white/10 mb-4">
                            <h3 className="text-sm font-bold text-white mb-2">Request Variables</h3>
                            <div className="grid grid-cols-2 gap-4">
                                {/* Simplified: Just allow editing the Body/Params used in Design */}
                                <div>
                                    <label className="text-xs text-slate-500 mb-1 block">Body Override</label>
                                    <textarea
                                        className="w-full h-32 bg-slate-950 border border-white/10 rounded p-2 text-slate-300 font-mono text-xs"
                                        defaultValue={JSON.stringify(formData.body_template, null, 2)}
                                        onChange={e => setFormData({ ...formData, body_template: e.target.value })}
                                    />
                                </div>
                                <div className="flex items-end">
                                    <button
                                        onClick={runTest}
                                        disabled={isRunningTest}
                                        className="w-full py-4 bg-green-600 hover:bg-green-500 text-white font-bold rounded-lg flex items-center justify-center gap-2 transition-all shadow-lg shadow-green-900/20"
                                    >
                                        {isRunningTest ? <Loader2 className="w-5 h-5 animate-spin" /> : <Play className="w-5 h-5" />}
                                        Send Request
                                    </button>
                                </div>
                            </div>
                        </div>

                        <div className="flex-1 bg-slate-950 rounded-lg border border-white/10 flex flex-col overflow-hidden">
                            <div className="p-3 bg-slate-900 border-b border-white/10 flex justify-between items-center">
                                <span className="text-xs font-bold text-slate-400">RESPONSE</span>
                                {testResponse && (
                                    <div className="flex gap-4">
                                        <span className={`text-xs font-mono font-bold ${testResponse.status >= 200 && testResponse.status < 300 ? 'text-green-400' : 'text-red-400'}`}>
                                            STATUS: {testResponse.status || 'ERR'}
                                        </span>
                                        <span className="text-xs font-mono text-blue-400">TIME: {testResponse.time_ms ? Math.round(testResponse.time_ms) : 0}ms</span>
                                    </div>
                                )}
                            </div>
                            <div className="flex-1 overflow-auto p-4">
                                {testResponse ? (
                                    <pre className="text-xs font-mono text-slate-300 whitespace-pre-wrap">
                                        {typeof testResponse.body === 'object' ? JSON.stringify(testResponse.body, null, 2) : testResponse.body || JSON.stringify(testResponse, null, 2)}
                                    </pre>
                                ) : (
                                    <div className="h-full flex flex-col items-center justify-center text-slate-600">
                                        <Globe className="w-8 h-8 mb-2 opacity-50" />
                                        <p className="text-sm">Ready to send request</p>
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* Code Snippet */}
                        <div className="mt-4 p-4 bg-slate-900/50 rounded-lg border border-white/5">
                            <h4 className="text-xs font-bold text-slate-500 mb-2 flex items-center gap-1"><Code className="w-3 h-3" /> cURL Snippet</h4>
                            <pre className="text-xs font-mono text-green-300/70 overflow-x-auto p-2 bg-slate-950 rounded">
                                {`curl -X ${formData.method} "${formData.url}" \\
  -H "Content-Type: application/json" \\
  ${formData.auth_config_id ? '# Includes Auth Header set by Backend' : ''}
  -d '${JSON.stringify(formData.body_template || {})}'`}
                            </pre>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );

    return (
        <BankAdminLayout>
            <div className="flex h-[calc(100vh-64px)]">
                {/* Sidebar */}
                <div className="w-72 bg-slate-900/50 border-r border-white/10 flex flex-col overflow-hidden">
                    <div className="p-4 border-b border-white/10 flex justify-between items-center bg-slate-900">
                        <h2 className="text-sm font-bold text-slate-400 uppercase tracking-wider">Configuration</h2>
                    </div>

                    <div className="flex-1 overflow-y-auto p-3 space-y-6">
                        {/* Auth Configs */}
                        <div>
                            <div className="flex justify-between items-center mb-2 px-2">
                                <span className="text-xs font-bold text-slate-500 flex items-center gap-1"><Lock className="w-3 h-3" /> Auth Profiles</span>
                                <button onClick={() => handleSelectOption('auth', null)} className="text-blue-400 hover:text-white"><Plus className="w-4 h-4" /></button>
                            </div>
                            <div className="space-y-1">
                                {authConfigs.map(ac => (
                                    <button
                                        key={ac.id}
                                        onClick={() => handleSelectOption('auth', ac.id)}
                                        className={`w-full text-left px-3 py-2 rounded-lg text-sm flex items-center gap-2 ${selectedType === 'auth' && selectedId === ac.id ? 'bg-blue-600 text-white' : 'text-slate-400 hover:bg-white/5'}`}
                                    >
                                        <Key className="w-3 h-3" /> {ac.name}
                                    </button>
                                ))}
                            </div>
                        </div>

                        {/* Endpoints */}
                        <div>
                            <div className="flex justify-between items-center mb-2 px-2">
                                <span className="text-xs font-bold text-slate-500 flex items-center gap-1"><Globe className="w-3 h-3" /> Endpoints</span>
                                <button onClick={() => handleSelectOption('endpoint', null)} className="text-green-400 hover:text-white"><Plus className="w-4 h-4" /></button>
                            </div>
                            <div className="space-y-1">
                                {endpoints.map(ep => (
                                    <button
                                        key={ep.id}
                                        onClick={() => handleSelectOption('endpoint', ep.id)}
                                        className={`w-full text-left px-3 py-2 rounded-lg text-sm flex items-center gap-2 group ${selectedType === 'endpoint' && selectedId === ep.id ? 'bg-green-600 text-white' : 'text-slate-400 hover:bg-white/5'}`}
                                    >
                                        <span className={`px-1 rounded text-[10px] font-bold ${ep.method === 'GET' ? 'bg-blue-500/20 text-blue-400' : 'bg-orange-500/20 text-orange-400'}`}>{ep.method}</span>
                                        <span className="truncate">{ep.name}</span>
                                    </button>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>

                {/* Main Content */}
                <div className="flex-1 flex flex-col bg-slate-950 overflow-hidden">
                    {selectedType ? (
                        <div className="h-full flex flex-col p-6 overflow-hidden">
                            <div className="flex justify-between items-center mb-4 border-b border-white/10 pb-4">
                                <h1 className="text-xl font-bold text-white flex items-center gap-2">
                                    {selectedType === 'auth' ? <Lock className="w-6 h-6 text-blue-400" /> : <Globe className="w-6 h-6 text-green-400" />}
                                    {selectedId ? 'Edit Configuration' : 'Create New'}
                                </h1>
                                <div className="flex gap-2">
                                    {selectedId && (
                                        <button onClick={handleDelete} className="px-4 py-2 text-red-400 hover:bg-red-500/10 rounded-lg text-sm font-bold flex items-center gap-2">
                                            <Trash2 className="w-4 h-4" /> Delete
                                        </button>
                                    )}
                                    <button
                                        onClick={handleSave}
                                        disabled={isSaving}
                                        className="px-6 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm font-bold flex items-center gap-2 shadow-lg shadow-blue-900/20"
                                    >
                                        {isSaving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                                        Save Changes
                                    </button>
                                </div>
                            </div>

                            <div className="flex-1 overflow-hidden">
                                {selectedType === 'auth' ? renderAuthEditor() : renderEndpointEditor()}
                            </div>
                        </div>
                    ) : (
                        <div className="h-full flex flex-col items-center justify-center text-slate-500">
                            <Code className="w-16 h-16 mb-4 opacity-20" />
                            <p className="text-lg font-medium">Select an item to configure</p>
                            <p className="text-sm">Manage API Authentication Profiles and Endpoints</p>
                        </div>
                    )}
                </div>
            </div>
        </BankAdminLayout>
    );
}

// Helper icon component for empty state


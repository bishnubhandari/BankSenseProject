'use client';

import { useState, useEffect } from 'react';
import { Clock, MessageSquare, Terminal, Search, Loader2 } from 'lucide-react';
import BankAdminLayout from '@/components/BankAdminLayout';

interface ChatSession {
    id: string;
    conversation_id: string;
    updated_at: string;
}

interface ChatLog {
    id: number;
    user_message: string;
    assistant_response: string;
    created_at: string;
    decision_metadata?: {
        decision_type: string;
        audit_reason: string;
        tool_call?: any;
    };
    response_time_ms?: number;
}

function ChatLogsContent() {
    const [sessions, setSessions] = useState<ChatSession[]>([]);
    const [selectedSession, setSelectedSession] = useState<string | null>(null);
    const [logs, setLogs] = useState<ChatLog[]>([]);

    // Filters
    const [search, setSearch] = useState('');
    const [timeFilter, setTimeFilter] = useState('all');
    const [page, setPage] = useState(0);
    const [hasMore, setHasMore] = useState(true);
    const [isSessionsLoading, setIsSessionsLoading] = useState(false);
    const [isLogsLoading, setIsLogsLoading] = useState(false);

    const LIMIT = 20;

    // Debounce search and filter updates
    useEffect(() => {
        const timer = setTimeout(() => {
            setPage(0); // Reset page on search change
            fetchSessions(true); // Reset list
        }, 500);
        return () => clearTimeout(timer);
    }, [search, timeFilter]);

    // Fetch Sessions
    const fetchSessions = async (reset = false) => {
        setIsSessionsLoading(true);
        try {
            const token = localStorage.getItem('token');
            const offset = reset ? 0 : page * LIMIT;

            const params = new URLSearchParams({
                limit: LIMIT.toString(),
                offset: offset.toString()
            });
            if (search) params.append('search', search);
            if (timeFilter && timeFilter !== 'all') params.append('time_filter', timeFilter);

            const res = await fetch(`http://127.0.0.1:8000/api/admin/chat/sessions?${params.toString()}`, {
                headers: { Authorization: `Bearer ${token}` }
            });

            if (res.ok) {
                const newSessions = await res.json();
                if (newSessions.length < LIMIT) setHasMore(false);
                else setHasMore(true);

                if (reset) {
                    setSessions(newSessions);
                    setPage(1); // Next page index becomes 1
                } else {
                    setSessions(prev => [...prev, ...newSessions]);
                    setPage(prev => prev + 1);
                }
            }
        } finally {
            setIsSessionsLoading(false);
        }
    };

    // Load More Handler
    const handleLoadMore = () => {
        if (!isSessionsLoading && hasMore) {
            fetchSessions(false);
        }
    };

    // Fetch Logs
    useEffect(() => {
        if (selectedSession) {
            fetchLogs(selectedSession);
        } else {
            setLogs([]);
        }
    }, [selectedSession]);

    const fetchLogs = async (sessionId: string) => {
        setIsLogsLoading(true);
        const token = localStorage.getItem('token');
        const res = await fetch(`http://127.0.0.1:8000/api/admin/chat/sessions/${sessionId}/logs`, {
            headers: { Authorization: `Bearer ${token}` }
        });
        if (res.ok) {
            setLogs(await res.json());
        }
        setIsLogsLoading(false);
    };

    return (
        <div className="p-6 h-screen flex flex-col gap-6">
            <div className="flex justify-between items-center">
                <h1 className="text-2xl font-bold text-white">Chat Session Audit</h1>
            </div>

            <div className="grid grid-cols-12 gap-6 flex-1 min-h-0">
                {/* Left Panel: Filters & Session List */}
                <div className="col-span-4 bg-slate-900 border border-white/10 rounded-xl flex flex-col overflow-hidden">
                    {/* Filters Header */}
                    <div className="p-4 border-b border-white/10 space-y-3 bg-slate-800/30">
                        {/* Search */}
                        <div className="relative">
                            <Search className="absolute left-3 top-2.5 w-4 h-4 text-slate-400" />
                            <input
                                type="text"
                                placeholder="Search keyword or ID..."
                                value={search}
                                onChange={(e) => setSearch(e.target.value)}
                                className="w-full pl-9 pr-4 py-2 bg-slate-950 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-blue-500"
                            />
                        </div>
                        {/* Time Filter */}
                        <div className="flex gap-2">
                            {['all', 'today', 'week', 'month'].map((f) => (
                                <button
                                    key={f}
                                    onClick={() => setTimeFilter(f)}
                                    className={`px-3 py-1.5 text-xs rounded-md capitalize transition-colors ${timeFilter === f
                                            ? 'bg-blue-600 text-white'
                                            : 'bg-slate-800 text-slate-400 hover:bg-slate-700'
                                        }`}
                                >
                                    {f}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Session List */}
                    <div className="flex-1 overflow-y-auto custom-scrollbar">
                        {sessions.map(s => (
                            <div
                                key={s.id}
                                onClick={() => setSelectedSession(s.id)}
                                className={`p-4 border-b border-white/5 cursor-pointer hover:bg-white/5 transition-all ${selectedSession === s.id ? 'bg-blue-600/10 border-l-4 border-l-blue-500 pl-3' : 'pl-4'
                                    }`}
                            >
                                <div className="flex justify-between items-start mb-1">
                                    <span className="font-mono text-xs font-medium text-blue-400 truncate w-32" title={s.conversation_id}>
                                        {s.conversation_id || 'Session'}
                                    </span>
                                    <span className="text-[10px] text-slate-500 bg-black/20 px-1.5 py-0.5 rounded">
                                        {s.id.slice(0, 6)}
                                    </span>
                                </div>
                                <div className="flex items-center gap-2 text-xs text-slate-400">
                                    <Clock className="w-3 h-3" />
                                    {new Date(s.updated_at).toLocaleString(undefined, {
                                        month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
                                    })}
                                </div>
                            </div>
                        ))}

                        {/* Loading / Empty States */}
                        {isSessionsLoading && (
                            <div className="p-4 flex justify-center">
                                <Loader2 className="w-5 h-5 text-blue-400 animate-spin" />
                            </div>
                        )}
                        {!isSessionsLoading && sessions.length === 0 && (
                            <div className="p-8 text-center text-slate-500 text-sm">
                                <MessageSquare className="w-8 h-8 mx-auto mb-2 opacity-20" />
                                No sessions found matching filters.
                            </div>
                        )}
                        {!isSessionsLoading && hasMore && sessions.length > 0 && (
                            <button
                                onClick={handleLoadMore}
                                className="w-full py-3 text-xs text-blue-400 hover:bg-white/5 border-t border-white/5 transition-colors"
                            >
                                Load More
                            </button>
                        )}
                    </div>
                </div>

                {/* Right Panel: Chat Details */}
                <div className="col-span-8 bg-slate-900 border border-white/10 rounded-xl flex flex-col overflow-hidden">
                    {!selectedSession ? (
                        <div className="h-full flex flex-col items-center justify-center text-slate-500 gap-3 bg-slate-900/50">
                            <div className="w-16 h-16 bg-slate-800 rounded-full flex items-center justify-center">
                                <Terminal className="w-8 h-8 opacity-50" />
                            </div>
                            <p className="text-sm font-medium">Select a session to audit logs</p>
                        </div>
                    ) : (
                        <>
                            {/* Header */}
                            <div className="h-16 px-6 border-b border-white/10 bg-slate-800/30 flex justify-between items-center backdrop-blur-sm">
                                <div>
                                    <h2 className="font-semibold text-white">Audit Trail</h2>
                                    <p className="text-xs font-mono text-slate-400">{selectedSession}</p>
                                </div>
                                <div className="text-xs text-slate-500 bg-white/5 px-3 py-1.5 rounded-full border border-white/5">
                                    {logs.length} Messages
                                </div>
                            </div>

                            {/* Logs Container */}
                            <div className="flex-1 overflow-y-auto p-6 space-y-8 bg-slate-950/30">
                                {isLogsLoading ? (
                                    <div className="h-full flex items-center justify-center">
                                        <Loader2 className="w-8 h-8 text-blue-500 animate-spin" />
                                    </div>
                                ) : (
                                    <>
                                        {logs.map((log) => (
                                            <div key={log.id} className="space-y-4 group relative">
                                                {/* Timeline Line (Visual) */}
                                                <div className="absolute left-[-10px] top-0 bottom-[-32px] w-px bg-white/5 -z-10 group-last:hidden"></div>

                                                {/* User Request */}
                                                <div className="flex justify-end pl-12">
                                                    <div className="relative max-w-[85%]">
                                                        <div className="bg-blue-600 text-white rounded-2xl rounded-tr-sm px-5 py-3 shadow-lg transform transition-transform hover:scale-[1.01]">
                                                            <p className="text-sm leading-relaxed">{log.user_message}</p>
                                                        </div>
                                                        <span className="text-[10px] text-slate-500 mt-1 block text-right pr-1">
                                                            {new Date(log.created_at).toLocaleTimeString()} · User
                                                        </span>
                                                    </div>
                                                </div>

                                                {/* Assistant Response */}
                                                <div className="flex justify-start pr-12">
                                                    <div className="relative max-w-[85%] w-full">
                                                        <div className="bg-slate-800 border border-white/10 text-slate-200 rounded-2xl rounded-tl-sm px-5 py-4 shadow-lg">
                                                            <div className="prose prose-invert prose-sm max-w-none text-sm leading-relaxed whitespace-pre-wrap">
                                                                {log.assistant_response}
                                                            </div>
                                                        </div>

                                                        {/* Decision Metadata Card */}
                                                        {log.decision_metadata && (
                                                            <div className="mt-3 ml-1 bg-slate-950 border border-yellow-500/20 rounded-lg p-3 text-xs shadow-inner max-w-md animate-in fade-in slide-in-from-top-2 duration-300">
                                                                <div className="flex items-center gap-2 mb-2 text-yellow-500/90 font-mono font-bold uppercase tracking-wider text-[10px]">
                                                                    <Terminal className="w-3 h-3" />
                                                                    {log.decision_metadata.decision_type || 'DECISION'}
                                                                </div>

                                                                {log.decision_metadata.audit_reason && (
                                                                    <div className="pl-5 border-l-2 border-slate-800 mb-2">
                                                                        <span className="text-slate-500 block mb-0.5 text-[10px] uppercase font-bold">Audit Reasoning</span>
                                                                        <p className="text-slate-300 italic">{log.decision_metadata.audit_reason}</p>
                                                                    </div>
                                                                )}

                                                                {log.decision_metadata.tool_call && (
                                                                    <div className="mt-2 bg-black/40 rounded border border-white/5 overflow-hidden">
                                                                        <div className="px-3 py-1.5 bg-white/5 border-b border-white/5 flex justify-between items-center">
                                                                            <span className="text-green-400 font-mono font-bold">TOOL: {log.decision_metadata.tool_call.name}</span>
                                                                        </div>
                                                                        <div className="p-3 overflow-x-auto">
                                                                            <pre className="text-[10px] text-slate-400 font-mono">
                                                                                {JSON.stringify(log.decision_metadata.tool_call.parameters, null, 2)}
                                                                            </pre>
                                                                        </div>
                                                                    </div>
                                                                )}
                                                            </div>
                                                        )}

                                                        <span className="text-[10px] text-slate-500 mt-1 block pl-1">
                                                            {log.response_time_ms ? `${log.response_time_ms}ms · ` : ''} Assistant
                                                        </span>
                                                    </div>
                                                </div>
                                            </div>
                                        ))}

                                        {logs.length === 0 && (
                                            <div className="flex flex-col items-center justify-center h-48 text-slate-500">
                                                <p>No audit logs recording for this session.</p>
                                            </div>
                                        )}
                                    </>
                                )}
                            </div>
                        </>
                    )}
                </div>
            </div>
        </div>
    );
}

export default function ChatLogsPage() {
    return (
        <BankAdminLayout>
            <ChatLogsContent />
        </BankAdminLayout>
    );
}

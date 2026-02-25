'use client';

import { useState, useEffect } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import { useAuth } from '@/contexts/AuthContext';
import {
    AppWindow,
    RefreshCw,
    Play,
    CheckCircle,
    XCircle,
    Loader2,
    Clock,
    Link as LinkIcon,
    Search,
    AlertCircle,
    FileText,
    Database,
    Sparkles
} from 'lucide-react';

export default function ScrapingStatusPage() {
    const { user } = useAuth();
    const [logs, setLogs] = useState<any[]>([]);
    const [bankId, setBankId] = useState<number | null>(null);
    const [loading, setLoading] = useState(true);
    const [scrappingUrl, setScrapingUrl] = useState('');
    const [isScraping, setIsScraping] = useState(false);

    // Scrape Settings
    const [scrapeMode, setScrapeMode] = useState<'full' | 'single'>('full');
    const [autoClear, setAutoClear] = useState(true);
    const [maxDepth, setMaxDepth] = useState(10);
    const [maxPages, setMaxPages] = useState<number | null>(null);

    // Detail View State
    const [selectedLogId, setSelectedLogId] = useState<number | null>(null);
    const [logDetails, setLogDetails] = useState<any[]>([]);
    const [loadingDetails, setLoadingDetails] = useState(false);

    // Vector Search State
    const [searchQuery, setSearchQuery] = useState('');
    const [searchResults, setSearchResults] = useState<any[]>([]);
    const [isSearching, setIsSearching] = useState(false);

    useEffect(() => {
        fetchBankId();
    }, [user]);

    // ... (rest) ...

    const handleVectorSearch = async () => {
        if (!searchQuery.trim() || !bankId) return;
        setIsSearching(true);
        try {
            const res = await fetch('http://127.0.0.1:8000/api/scraping/v2/vector-search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    bank_id: bankId,
                    query: searchQuery,
                    limit: 5
                })
            });
            if (res.ok) {
                const data = await res.json();
                setSearchResults(data);
            }
        } catch (e) {
            console.error(e);
        } finally {
            setIsSearching(false);
        }
    };

    useEffect(() => {
        if (bankId) {
            fetchLogs();
            const interval = setInterval(fetchLogs, 5000); // Poll every 5s
            return () => clearInterval(interval);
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
                setScrapingUrl(banks[0].website_url);
            }
        } catch (error) {
            console.error('Error fetching bank:', error);
        }
    };

    const fetchLogs = async () => {
        try {
            const response = await fetch(`http://127.0.0.1:8000/api/scraping/v2/logs/${bankId}?limit=20`);
            const data = await response.json();
            setLogs(data);

            // Check if any active job
            const active = data.find((l: any) => l.status === 'in_progress' || l.status === 'started');
            if (active) setIsScraping(true);
            else setIsScraping(false);
        } catch (error) {
            console.error('Error fetching logs:', error);
        } finally {
            setLoading(false);
        }
    };

    const fetchLogDetails = async (id: number) => {
        setSelectedLogId(id);
        setLoadingDetails(true);
        try {
            const res = await fetch(`http://127.0.0.1:8000/api/scraping/v2/logs/${id}/pages`);
            if (res.ok) {
                const data = await res.json();
                setLogDetails(data);
            }
        } catch (e) {
            console.error(e);
        } finally {
            setLoadingDetails(false);
        }
    };

    const startScraping = async () => {
        if (!scrappingUrl) return;
        setIsScraping(true);

        try {
            const payload = {
                url: scrappingUrl,
                bank_id: bankId,
                max_pages: maxPages,
                max_depth: scrapeMode === 'single' ? 0 : maxDepth,
                deep_crawl: scrapeMode === 'full',
                clear_old_data: scrapeMode === 'full' ? autoClear : false
            };

            const response = await fetch('http://127.0.0.1:8000/api/scraping/v2/scrape', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (response.ok) {
                fetchLogs();
            } else {
                console.error('Failed to start scraping');
                setIsScraping(false);
            }
        } catch (error) {
            console.error('Error starting scrape:', error);
            setIsScraping(false);
        }
    };

    const formatDuration = (min: number) => {
        if (!min) return '-';
        if (min < 1) return `${Math.round(min * 60)} sec`;
        return `${min.toFixed(1)} min`;
    };

    const activeJob = logs.find(l => l.status === 'in_progress' || l.status === 'started');

    return (
        <BankAdminLayout>
            <div className="p-8 max-w-7xl mx-auto">
                {/* Header */}
                <div className="flex justify-between items-end mb-8">
                    <div>
                        <h1 className="text-3xl font-bold text-white mb-2">Scraping Status</h1>
                        <p className="text-slate-400">Monitor and manage website knowledge ingestion</p>
                    </div>
                    {activeJob && (
                        <div className="flex items-center gap-2 px-4 py-2 bg-blue-500/20 border border-blue-500/30 rounded-full animate-pulse">
                            <RefreshCw className="w-4 h-4 text-blue-400 animate-spin" />
                            <span className="text-sm font-medium text-blue-300">Scraping in progress...</span>
                        </div>
                    )}
                </div>

                {/* Status Cards */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                    <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6">
                        <h3 className="text-sm text-slate-400 mb-2">Total Pages Scraped</h3>
                        <p className="text-3xl font-bold text-white">
                            {logs.reduce((acc, log) => acc + (log.pages_scraped || 0), 0)}
                        </p>
                    </div>
                    <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6">
                        <h3 className="text-sm text-slate-400 mb-2">Last Scrape Status</h3>
                        <div className="flex items-center gap-2">
                            {logs[0]?.status === 'completed' ? (
                                <span className="text-green-400 flex items-center gap-2 font-bold"><CheckCircle className="w-5 h-5" /> Success</span>
                            ) : logs[0]?.status === 'failed' ? (
                                <span className="text-red-400 flex items-center gap-2 font-bold"><XCircle className="w-5 h-5" /> Failed</span>
                            ) : (
                                <span className="text-blue-400 flex items-center gap-2 font-bold"><Loader2 className="w-5 h-5 animate-spin" /> Running</span>
                            )}
                        </div>
                    </div>
                    <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6">
                        <h3 className="text-sm text-slate-400 mb-2">Knowledge Base Health</h3>
                        <p className="text-3xl font-bold text-emerald-400">Healthy</p>
                    </div>
                </div>

                {/* Control Panel */}
                <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-8">
                    <h2 className="text-lg font-bold text-white mb-6 flex items-center gap-2">
                        <Play className="w-5 h-5 text-blue-400" /> Start New Scrape
                    </h2>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                        <div className="space-y-4">
                            <div>
                                <label className="block text-sm text-slate-400 mb-1">Target URL</label>
                                <input
                                    type="text"
                                    value={scrappingUrl}
                                    onChange={e => setScrapingUrl(e.target.value)}
                                    className="w-full bg-slate-950 border border-white/10 rounded-lg px-4 py-2 text-white focus:border-blue-500 outline-none"
                                />
                            </div>

                            <div className="flex gap-4">
                                <label className="flex items-center gap-2 cursor-pointer">
                                    <input
                                        type="radio"
                                        name="mode"
                                        checked={scrapeMode === 'full'}
                                        onChange={() => setScrapeMode('full')}
                                    />
                                    <span className="text-sm text-slate-300">Full Website</span>
                                </label>
                                <label className="flex items-center gap-2 cursor-pointer">
                                    <input
                                        type="radio"
                                        name="mode"
                                        checked={scrapeMode === 'single'}
                                        onChange={() => setScrapeMode('single')}
                                    />
                                    <span className="text-sm text-slate-300">Single Page</span>
                                </label>
                            </div>

                            {scrapeMode === 'full' && (
                                <div className="flex gap-4 p-4 bg-yellow-500/10 border border-yellow-500/20 rounded-lg">
                                    <AlertCircle className="w-5 h-5 text-yellow-500 shrink-0" />
                                    <div className="text-sm text-yellow-200">
                                        <p className="font-bold mb-1">Warning</p>
                                        <p>Full scrape will crawl up to {maxDepth} levels deep. This may take 30+ minutes.</p>
                                    </div>
                                </div>
                            )}
                        </div>

                        <div className="space-y-4 flex flex-col justify-end">
                            {scrapeMode === 'full' && (
                                <label className="flex items-center gap-2 cursor-pointer p-3 border border-white/10 rounded-lg bg-slate-950">
                                    <input
                                        type="checkbox"
                                        checked={autoClear}
                                        onChange={e => setAutoClear(e.target.checked)}
                                    />
                                    <div className="text-sm">
                                        <span className="block text-white">Clear Old Knowledge</span>
                                        <span className="text-slate-500 text-xs">Recommended for fresh imports</span>
                                    </div>
                                </label>
                            )}

                            <button
                                onClick={startScraping}
                                disabled={isScraping || !scrappingUrl}
                                className="w-full py-3 bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 disabled:cursor-not-allowed text-white font-bold rounded-lg transition-all flex items-center justify-center gap-2 shadow-lg shadow-blue-900/20"
                            >
                                {isScraping ? (
                                    <><Loader2 className="w-5 h-5 animate-spin" /> Scraping in Progress...</>
                                ) : (
                                    <><Play className="w-5 h-5" /> Start Extraction</>
                                )}
                            </button>
                        </div>
                    </div>
                </div>

                {/* Active Job Progress */}
                {activeJob && (
                    <div className="bg-gradient-to-r from-blue-900/40 to-slate-900 border border-blue-500/30 rounded-xl p-6 mb-8 relative overflow-hidden">
                        <div className="absolute top-0 left-0 w-full h-1 bg-blue-500/20">
                            <div className="h-full bg-blue-500 animate-progress"></div>
                        </div>

                        <div className="flex justify-between items-start mb-6">
                            <div>
                                <h3 className="text-lg font-bold text-white mb-1">Active Job #{activeJob.id}</h3>
                                <p className="text-sm text-blue-300">Crawling {activeJob.start_url}</p>
                            </div>
                            <span className="px-3 py-1 bg-blue-500/20 text-blue-300 rounded-full text-xs font-mono">
                                Running for {formatDuration(activeJob.duration_minutes)}
                            </span>
                        </div>

                        <div className="grid grid-cols-4 gap-4 text-center">
                            <div className="p-4 bg-slate-950/50 rounded-lg">
                                <div className="text-2xl font-bold text-white">{activeJob.pages_scraped}</div>
                                <div className="text-xs text-slate-400 uppercase tracking-wider mt-1">Found</div>
                            </div>
                            <div className="p-4 bg-slate-950/50 rounded-lg">
                                <div className="text-2xl font-bold text-blue-400">{activeJob.pages_indexed}</div>
                                <div className="text-xs text-slate-400 uppercase tracking-wider mt-1">Indexed</div>
                            </div>
                            <div className="p-4 bg-slate-950/50 rounded-lg">
                                <div className="text-2xl font-bold text-red-400">{activeJob.pages_failed}</div>
                                <div className="text-xs text-slate-400 uppercase tracking-wider mt-1">Failed</div>
                            </div>
                            <div className="p-4 bg-slate-950/50 rounded-lg">
                                <div className="text-2xl font-bold text-white">{activeJob.current_depth || 1}/{activeJob.max_depth || 10}</div>
                                <div className="text-xs text-slate-400 uppercase tracking-wider mt-1">Depth</div>
                            </div>
                        </div>
                    </div>
                )}

                {/* History Table */}
                <div className="bg-slate-900/50 border border-white/10 rounded-xl overflow-hidden">
                    <div className="p-6 border-b border-white/10 flex justify-between items-center">
                        <h2 className="text-lg font-bold text-white">Scraping History</h2>
                        <div className="relative">
                            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                            <input
                                type="text"
                                placeholder="Search logs..."
                                className="bg-slate-950 border border-white/10 rounded-lg pl-9 pr-4 py-2 text-sm text-white focus:border-blue-500 outline-none w-64"
                            />
                        </div>
                    </div>

                    <div className="overflow-x-auto">
                        <table className="w-full text-left">
                            <thead className="bg-slate-950/50 text-slate-400 text-xs uppercase">
                                <tr>
                                    <th className="px-6 py-4 font-semibold">Status</th>
                                    <th className="px-6 py-4 font-semibold">Job ID</th>
                                    <th className="px-6 py-4 font-semibold">URL</th>
                                    <th className="px-6 py-4 font-semibold">Pages</th>
                                    <th className="px-6 py-4 font-semibold">Duration</th>
                                    <th className="px-6 py-4 font-semibold">Date</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-white/5">
                                {logs.map((log) => (
                                    <tr
                                        key={log.id}
                                        onClick={() => fetchLogDetails(log.id)}
                                        className="hover:bg-white/5 transition-colors cursor-pointer group"
                                    >
                                        <td className="px-6 py-4">
                                            {log.status === 'completed' && <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-green-500/10 text-green-400"><CheckCircle className="w-3 h-3" /> Completed</span>}
                                            {log.status === 'failed' && <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-red-500/10 text-red-400"><XCircle className="w-3 h-3" /> Failed</span>}
                                            {(log.status === 'started' || log.status === 'in_progress') && <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-blue-500/10 text-blue-400"><Loader2 className="w-3 h-3 animate-spin" /> Running</span>}
                                        </td>
                                        <td className="px-6 py-4 text-sm text-slate-300 group-hover:text-white">#{log.id}</td>
                                        <td className="px-6 py-4 text-sm text-white font-medium truncate max-w-[200px]">{log.start_url}</td>
                                        <td className="px-6 py-4 text-sm text-slate-300">
                                            {log.pages_indexed} / {log.pages_scraped}
                                        </td>
                                        <td className="px-6 py-4 text-sm text-slate-400 font-mono">
                                            {formatDuration(log.duration_minutes)}
                                        </td>
                                        <td className="px-6 py-4 text-sm text-slate-400">
                                            {new Date(log.started_at).toLocaleDateString()}
                                            <span className="text-xs ml-2 opacity-50">
                                                {new Date(log.started_at).toLocaleTimeString()}
                                            </span>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>

            {/* Details Modal */}
            {selectedLogId && (
                <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-in fade-in duration-200">
                    <div className="bg-slate-900 border border-white/10 rounded-xl w-full max-w-5xl max-h-[85vh] flex flex-col shadow-2xl animate-in zoom-in-95 duration-200">
                        <div className="p-6 border-b border-white/10 flex justify-between items-center bg-slate-950/50 rounded-t-xl">
                            <div>
                                <h2 className="text-xl font-bold text-white flex items-center gap-2">
                                    Scraped Pages Report <span className="text-slate-500 text-base font-normal">#{selectedLogId}</span>
                                </h2>
                                <p className="text-slate-400 text-xs mt-1">Detailed list of all URLs processed in this job</p>
                            </div>
                            <button
                                onClick={() => setSelectedLogId(null)}
                                className="p-2 hover:bg-white/10 rounded-full text-slate-400 hover:text-white transition-colors"
                            >
                                <XCircle className="w-6 h-6" />
                            </button>
                        </div>

                        <div className="flex-1 overflow-y-auto p-0">
                            {loadingDetails ? (
                                <div className="flex flex-col items-center justify-center py-20">
                                    <Loader2 className="w-10 h-10 animate-spin text-blue-500 mb-4" />
                                    <p className="text-slate-400">Loading page details...</p>
                                </div>
                            ) : logDetails.length === 0 ? (
                                <div className="flex flex-col items-center justify-center py-20 text-slate-500">
                                    <AlertCircle className="w-10 h-10 mb-2 opacity-50" />
                                    <p>No detailed page records found for this job.</p>
                                </div>
                            ) : (
                                <table className="w-full text-left border-collapse">
                                    <thead className="bg-slate-950 text-slate-400 text-xs uppercase sticky top-0 z-10 shadow-sm">
                                        <tr>
                                            <th className="px-6 py-4 font-semibold border-b border-white/10 bg-slate-950">URL</th>
                                            <th className="px-6 py-4 font-semibold border-b border-white/10 bg-slate-950">Title</th>
                                            <th className="px-6 py-4 font-semibold text-center border-b border-white/10 bg-slate-950">Chunks</th>
                                            <th className="px-6 py-4 font-semibold text-center border-b border-white/10 bg-slate-950">Depth</th>
                                            <th className="px-6 py-4 font-semibold text-right border-b border-white/10 bg-slate-950">Status</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-white/5">
                                        {logDetails.map((page) => (
                                            <tr key={page.id} className="hover:bg-blue-500/5 transition-colors group">
                                                <td className="px-6 py-3 text-sm max-w-[400px]">
                                                    <a
                                                        href={page.url}
                                                        target="_blank"
                                                        rel="noopener noreferrer"
                                                        className="text-blue-400 hover:text-blue-300 hover:underline flex items-start gap-2 truncate"
                                                        onClick={e => e.stopPropagation()}
                                                    >
                                                        <LinkIcon className="w-4 h-4 shrink-0 mt-0.5 opacity-50" />
                                                        <span className="truncate">{page.url}</span>
                                                    </a>
                                                </td>
                                                <td className="px-6 py-3 text-sm text-slate-300 max-w-[250px] truncate" title={page.title || ''}>
                                                    {page.title || <span className="text-slate-600 italic">No title</span>}
                                                </td>
                                                <td className="px-6 py-3 text-sm text-slate-400 text-center font-mono bg-slate-900/30">
                                                    {page.chunks_count}
                                                </td>
                                                <td className="px-6 py-3 text-sm text-slate-400 text-center font-mono">
                                                    {page.depth}
                                                </td>
                                                <td className="px-6 py-3 text-sm text-right">
                                                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium capitalize
                                                        ${page.status === 'success' ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'}`}>
                                                        {page.status || 'unknown'}
                                                    </span>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            )}
                        </div>
                        <div className="p-4 border-t border-white/10 bg-slate-950/50 rounded-b-xl text-right">
                            <span className="text-xs text-slate-500">Total {logDetails.length} pages processed</span>
                        </div>
                    </div>
                </div>
            )}

            {/* Vector Search Explorer */}
            <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mt-8">
                <h2 className="text-lg font-bold text-white mb-6 flex items-center gap-2">
                    <Database className="w-5 h-5 text-purple-400" /> Knowledge Base Explorer
                </h2>

                <div className="flex gap-4 mb-8">
                    <div className="flex-1 relative">
                        <Search className="w-5 h-5 absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" />
                        <input
                            type="text"
                            value={searchQuery}
                            onChange={e => setSearchQuery(e.target.value)}
                            onKeyDown={e => e.key === 'Enter' && handleVectorSearch()}
                            placeholder="Ask a question or search for specific content (e.g. 'interest rates')"
                            className="w-full bg-slate-950 border border-white/10 rounded-lg pl-12 pr-4 py-3 text-white focus:border-purple-500 outline-none transition-colors"
                        />
                    </div>
                    <button
                        onClick={handleVectorSearch}
                        disabled={isSearching}
                        className="px-6 py-3 bg-purple-600 hover:bg-purple-500 text-white font-bold rounded-lg transition-all flex items-center gap-2 disabled:opacity-50"
                    >
                        {isSearching ? <Loader2 className="w-5 h-5 animate-spin" /> : <Sparkles className="w-5 h-5" />}
                        Semantic Search
                    </button>
                </div>

                <div className="grid grid-cols-1 gap-4">
                    {searchResults.length > 0 ? (
                        searchResults.map((res, i) => (
                            <div key={i} className="p-4 bg-slate-950/50 rounded-lg border border-white/5 hover:border-purple-500/30 transition-all group">
                                <div className="flex justify-between items-start mb-3">
                                    <div className="flex items-center gap-3">
                                        <span className="px-2 py-1 bg-purple-500/10 text-purple-300 rounded text-xs font-mono">
                                            Score: {res.score.toFixed(4)}
                                        </span>
                                        {res.scraped_at && (
                                            <span className="flex items-center gap-1 text-xs text-slate-500">
                                                <Clock className="w-3 h-3" /> {new Date(res.scraped_at).toLocaleDateString()}
                                            </span>
                                        )}
                                    </div>
                                    <a href={res.source} target="_blank" className="text-xs text-blue-400 hover:underline flex items-center gap-1 opacity-50 group-hover:opacity-100 transition-opacity">
                                        <LinkIcon className="w-3 h-3" /> {res.source}
                                    </a>
                                </div>
                                <p className="text-sm text-slate-300 font-serif leading-relaxed whitespace-pre-wrap pl-3 border-l-2 border-slate-700">
                                    {res.content}
                                </p>
                            </div>
                        ))
                    ) : (
                        <div className="text-center py-12 text-slate-500 border-2 border-dashed border-white/5 rounded-lg">
                            <Search className="w-8 h-8 mx-auto mb-2 opacity-50" />
                            <p>Enter a query to verify knowledge base content</p>
                        </div>
                    )}
                </div>
            </div>
        </BankAdminLayout>
    );
}

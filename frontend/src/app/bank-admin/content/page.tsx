'use client';

import { useEffect, useState } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import { RefreshCw, FileText, CheckCircle, XCircle, Clock } from 'lucide-react';

export default function ContentPage() {
    const [scrapingJobs, setScrapingJobs] = useState<any[]>([]);
    const [documents, setDocuments] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);
    const [bankId, setBankId] = useState<number | null>(null);
    const [triggering, setTriggering] = useState(false);

    useEffect(() => {
        fetchBankId();
    }, []);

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
            if (banks.length > 0) {
                setBankId(banks[0].id);
            }
        } catch (error) {
            console.error('Error:', error);
        }
    };

    const fetchData = async () => {
        try {
            const token = localStorage.getItem('token');

            // Fetch scraping jobs
            const jobsResponse = await fetch(`http://127.0.0.1:8000/api/analytics/bank/${bankId}/scraping-logs`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const jobsData = await jobsResponse.json();
            setScrapingJobs(jobsData);

            // Fetch documents
            const docsResponse = await fetch(`http://127.0.0.1:8000/api/analytics/bank/${bankId}/document-index?limit=50`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const docsData = await docsResponse.json();
            setDocuments(docsData);
        } catch (error) {
            console.error('Error:', error);
        } finally {
            setLoading(false);
        }
    };

    const triggerScraping = async () => {
        if (!bankId) return;

        setTriggering(true);
        try {
            const token = localStorage.getItem('token');
            const response = await fetch(`http://127.0.0.1:8000/api/scraping/admin/scrape/${bankId}`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` }
            });

            if (response.ok) {
                alert('Scraping job started! Refresh in a few minutes to see results.');
                fetchData();
            }
        } catch (error) {
            console.error('Error:', error);
            alert('Failed to trigger scraping');
        } finally {
            setTriggering(false);
        }
    };

    const getStatusIcon = (status: string) => {
        switch (status) {
            case 'completed':
                return <CheckCircle className="w-5 h-5 text-green-400" />;
            case 'failed':
                return <XCircle className="w-5 h-5 text-red-400" />;
            case 'running':
                return <Clock className="w-5 h-5 text-blue-400 animate-spin" />;
            default:
                return <Clock className="w-5 h-5 text-slate-400" />;
        }
    };

    return (
        <BankAdminLayout>
            <div className="p-8">
                <div className="mb-8 flex items-center justify-between">
                    <div>
                        <h1 className="text-3xl font-bold text-white mb-2">Content & Scraping</h1>
                        <p className="text-slate-400">Manage website scraping and indexed documents</p>
                    </div>
                    <button
                        onClick={triggerScraping}
                        disabled={triggering}
                        className="flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors disabled:opacity-50"
                    >
                        <RefreshCw className={`w-5 h-5 ${triggering ? 'animate-spin' : ''}`} />
                        {triggering ? 'Starting...' : 'Trigger New Scrape'}
                    </button>
                </div>

                {loading ? (
                    <div className="flex items-center justify-center h-64">
                        <div className="w-12 h-12 border-4 border-blue-500/30 border-t-blue-500 rounded-full animate-spin" />
                    </div>
                ) : (
                    <>
                        {/* Scraping Jobs */}
                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-6">
                            <h2 className="text-xl font-bold text-white mb-4">Recent Scraping Jobs</h2>
                            <div className="space-y-3">
                                {scrapingJobs.length === 0 ? (
                                    <p className="text-slate-400 text-center py-8">No scraping jobs yet</p>
                                ) : (
                                    scrapingJobs.map((job) => (
                                        <div key={job.id} className="flex items-center justify-between p-4 bg-slate-800/50 rounded-lg">
                                            <div className="flex items-center gap-3">
                                                {getStatusIcon(job.status)}
                                                <div>
                                                    <p className="font-medium text-white capitalize">{job.status}</p>
                                                    <p className="text-sm text-slate-400">
                                                        Started: {new Date(job.started_at || job.created_at).toLocaleString()}
                                                    </p>
                                                </div>
                                            </div>
                                            <div className="text-right">
                                                <p className="text-sm text-white">{job.pages_scraped} pages</p>
                                                <p className="text-sm text-slate-400">{job.pdfs_processed} PDFs</p>
                                            </div>
                                        </div>
                                    ))
                                )}
                            </div>
                        </div>

                        {/* Indexed Documents */}
                        <div className="bg-slate-900/50 border border-white/10 rounded-xl overflow-hidden">
                            <div className="p-6 border-b border-white/10">
                                <h2 className="text-xl font-bold text-white">Indexed Documents</h2>
                                <p className="text-sm text-slate-400 mt-1">{documents.length} documents indexed</p>
                            </div>
                            <div className="overflow-x-auto">
                                <table className="w-full">
                                    <thead className="bg-slate-800/50 border-b border-white/10">
                                        <tr>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">URL</th>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">Type</th>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">Title</th>
                                            <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">Scraped At</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-white/5">
                                        {documents.length === 0 ? (
                                            <tr>
                                                <td colSpan={4} className="px-6 py-12 text-center text-slate-400">
                                                    <FileText className="w-12 h-12 mx-auto mb-3 opacity-50" />
                                                    <p>No documents indexed yet. Trigger a scraping job to get started.</p>
                                                </td>
                                            </tr>
                                        ) : (
                                            documents.map((doc) => (
                                                <tr key={doc.id} className="hover:bg-white/5">
                                                    <td className="px-6 py-4 text-sm text-blue-400 max-w-md truncate">
                                                        <a href={doc.url} target="_blank" rel="noopener noreferrer" className="hover:underline">
                                                            {doc.url}
                                                        </a>
                                                    </td>
                                                    <td className="px-6 py-4 text-sm">
                                                        <span className="px-2 py-1 bg-purple-500/20 text-purple-300 rounded text-xs uppercase">
                                                            {doc.content_type}
                                                        </span>
                                                    </td>
                                                    <td className="px-6 py-4 text-sm text-white max-w-xs truncate">
                                                        {doc.title || 'Untitled'}
                                                    </td>
                                                    <td className="px-6 py-4 text-sm text-slate-300">
                                                        {new Date(doc.scraped_at).toLocaleString()}
                                                    </td>
                                                </tr>
                                            ))
                                        )}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </>
                )}
            </div>
        </BankAdminLayout>
    );
}

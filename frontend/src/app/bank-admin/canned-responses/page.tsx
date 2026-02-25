'use client';

import { useState, useEffect } from 'react';
import { Plus, Edit2, Trash2, Search, X, MessageSquare, Save } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

interface CannedResponse {
    id: number;
    category: string;
    title: string;
    content: string;
}

import BankAdminLayout from '@/components/BankAdminLayout';

export default function CannedResponsesPage() {
    const [responses, setResponses] = useState<CannedResponse[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [searchTerm, setSearchTerm] = useState('');
    const [showModal, setShowModal] = useState(false);
    const [editingResponse, setEditingResponse] = useState<CannedResponse | null>(null);
    const [deleteConfirmId, setDeleteConfirmId] = useState<number | null>(null);
    const [formData, setFormData] = useState({ category: 'General', title: '', content: '' });

    useEffect(() => {
        fetchResponses();
    }, []);

    const fetchResponses = async () => {
        try {
            const token = localStorage.getItem('token');
            const res = await fetch('http://127.0.0.1:8000/api/live-agent/canned-responses', {
                headers: { Authorization: `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setResponses(data);
            }
        } catch (error) {
            console.error(error);
        } finally {
            setIsLoading(false);
        }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        const token = localStorage.getItem('token');
        const url = editingResponse
            ? `http://127.0.0.1:8000/api/live-agent/canned-responses/${editingResponse.id}`
            : 'http://127.0.0.1:8000/api/live-agent/canned-responses';

        const method = editingResponse ? 'PUT' : 'POST';

        try {
            const res = await fetch(url, {
                method: method,
                headers: {
                    'Content-Type': 'application/json',
                    Authorization: `Bearer ${token}`
                },
                body: JSON.stringify(formData)
            });

            if (res.ok) {
                fetchResponses();
                setShowModal(false);
                setEditingResponse(null);
                setFormData({ category: 'General', title: '', content: '' });
            }
        } catch (error) {
            console.error(error);
        }
    };

    const handleDelete = async (id: number | null) => {
        if (!id) return;
        const token = localStorage.getItem('token');
        try {
            await fetch(`http://127.0.0.1:8000/api/live-agent/canned-responses/${id}`, {
                method: 'DELETE',
                headers: { Authorization: `Bearer ${token}` }
            });
            fetchResponses();
            setDeleteConfirmId(null);
        } catch (error) {
            console.error(error);
        }
    };

    const handleEdit = (resp: CannedResponse) => {
        setEditingResponse(resp);
        setFormData({ category: resp.category, title: resp.title, content: resp.content });
        setShowModal(true);
    };

    const filteredResponses = responses.filter(r =>
        r.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
        r.content.toLowerCase().includes(searchTerm.toLowerCase()) ||
        r.category.toLowerCase().includes(searchTerm.toLowerCase())
    );

    const categories = ['General', 'Accounts', 'Loans', 'Cards', 'Technical Support', 'Closing'];

    return (
        <BankAdminLayout>
            <div className="p-8 max-w-7xl mx-auto">
                <div className="flex justify-between items-center mb-8">
                    <div>
                        <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-400 to-purple-400 bg-clip-text text-transparent">
                            Canned Responses
                        </h1>
                        <p className="text-slate-400 mt-1">Manage quick reply templates for live agents</p>
                    </div>
                    <button
                        onClick={() => {
                            setEditingResponse(null);
                            setFormData({ category: 'General', title: '', content: '' });
                            setShowModal(true);
                        }}
                        className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-xl font-medium transition-all shadow-lg shadow-blue-500/20"
                    >
                        <Plus className="w-5 h-5" />
                        New Response
                    </button>
                </div>

                {/* Search */}
                <div className="mb-6 relative">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 w-5 h-5" />
                    <input
                        type="text"
                        placeholder="Search templates..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-xl pl-10 pr-4 py-3 text-slate-200 focus:border-blue-500 outline-none transition-all"
                    />
                </div>

                {/* Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {filteredResponses.map(resp => (
                        <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            key={resp.id}
                            className="bg-slate-900 border border-slate-800 rounded-xl p-5 hover:border-slate-700 transition-all group"
                        >
                            <div className="flex justify-between items-start mb-3">
                                <span className="text-xs font-semibold px-2 py-1 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
                                    {resp.category}
                                </span>
                                <div className="flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                                    <button onClick={() => handleEdit(resp)} className="p-1.5 text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg">
                                        <Edit2 className="w-4 h-4" />
                                    </button>
                                    <button onClick={() => setDeleteConfirmId(resp.id)} className="p-1.5 text-slate-400 hover:text-red-400 hover:bg-slate-800 rounded-lg">
                                        <Trash2 className="w-4 h-4" />
                                    </button>
                                </div>
                            </div>
                            <h3 className="font-semibold text-white mb-2">{resp.title}</h3>
                            <p className="text-sm text-slate-400 line-clamp-3 font-mono text-xs">{resp.content}</p>
                        </motion.div>
                    ))}
                </div>

                {/* Delete Confirmation Modal */}
                {deleteConfirmId !== null && (
                    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-[60] flex items-center justify-center p-4">
                        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 max-w-sm w-full shadow-2xl transform scale-100 transition-all">
                            <h3 className="text-lg font-bold text-white mb-2">Delete Response?</h3>
                            <p className="text-slate-400 mb-6">Are you sure you want to delete this canned response? This action cannot be undone.</p>
                            <div className="flex justify-end gap-3">
                                <button onClick={() => setDeleteConfirmId(null)} className="px-4 py-2 text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg transition-colors">Cancel</button>
                                <button onClick={() => handleDelete(deleteConfirmId)} className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors shadow-lg">Delete</button>
                            </div>
                        </div>
                    </div>
                )}

                {/* Modal */}
                <AnimatePresence>
                    {showModal && (
                        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                            <motion.div
                                initial={{ scale: 0.95, opacity: 0 }}
                                animate={{ scale: 1, opacity: 1 }}
                                exit={{ scale: 0.95, opacity: 0 }}
                                className="bg-slate-900 border border-slate-700 rounded-2xl w-full max-w-lg shadow-2xl overflow-hidden"
                            >
                                <div className="p-6 border-b border-slate-800 flex justify-between items-center">
                                    <h2 className="text-xl font-bold text-white">
                                        {editingResponse ? 'Edit Response' : 'Create Response'}
                                    </h2>
                                    <button onClick={() => setShowModal(false)} className="text-slate-500 hover:text-white">
                                        <X className="w-5 h-5" />
                                    </button>
                                </div>
                                <form onSubmit={handleSubmit} className="p-6 space-y-4">
                                    <div>
                                        <label className="block text-sm font-medium text-slate-400 mb-1">Category</label>
                                        <select
                                            value={formData.category}
                                            onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                                            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white focus:border-blue-500 outline-none"
                                        >
                                            {categories.map(c => <option key={c} value={c}>{c}</option>)}
                                        </select>
                                    </div>
                                    <div>
                                        <label className="block text-sm font-medium text-slate-400 mb-1">Title</label>
                                        <input
                                            type="text"
                                            value={formData.title}
                                            onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                                            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white focus:border-blue-500 outline-none"
                                            placeholder="e.g. Greeting"
                                            required
                                        />
                                    </div>
                                    <div>
                                        <label className="block text-sm font-medium text-slate-400 mb-1">Content (Markdown Supported)</label>
                                        <div className="flex gap-1 mb-2">
                                            {[
                                                { icon: 'B', format: '**', label: 'Bold' },
                                                { icon: 'I', format: '*', label: 'Italic' },
                                                { icon: 'Code', format: '`', label: 'Code' },
                                            ].map(btn => (
                                                <button
                                                    key={btn.label}
                                                    type="button"
                                                    onClick={() => {
                                                        const el = document.getElementById('content-textarea') as HTMLTextAreaElement;
                                                        if (!el) return;
                                                        const start = el.selectionStart;
                                                        const end = el.selectionEnd;
                                                        const text = formData.content;
                                                        const before = text.substring(0, start);
                                                        const selected = text.substring(start, end);
                                                        const after = text.substring(end);
                                                        const newText = `${before}${btn.format}${selected}${btn.format}${after}`;
                                                        setFormData({ ...formData, content: newText });
                                                        setTimeout(() => {
                                                            el.focus();
                                                            el.setSelectionRange(start + btn.format.length, end + btn.format.length);
                                                        }, 0);
                                                    }}
                                                    className="px-2 py-1 text-xs font-bold bg-slate-800 text-slate-300 rounded hover:bg-slate-700 border border-slate-700"
                                                    title={btn.label}
                                                >
                                                    {btn.icon}
                                                </button>
                                            ))}
                                        </div>
                                        <textarea
                                            id="content-textarea"
                                            value={formData.content}
                                            onChange={(e) => setFormData({ ...formData, content: e.target.value })}
                                            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-white focus:border-blue-500 outline-none min-h-[120px] font-mono text-sm"
                                            placeholder="Enter the template message... (Markdown supported)"
                                            required
                                        />
                                    </div>
                                    <div className="pt-4 flex justify-end gap-3">
                                        <button
                                            type="button"
                                            onClick={() => setShowModal(false)}
                                            className="px-4 py-2 text-slate-400 hover:text-white"
                                        >
                                            Cancel
                                        </button>
                                        <button
                                            type="submit"
                                            className="bg-blue-600 hover:bg-blue-500 text-white px-6 py-2 rounded-xl font-medium shadow-lg shadow-blue-500/20"
                                        >
                                            {editingResponse ? 'Update Response' : 'Create Response'}
                                        </button>
                                    </div>
                                </form>
                            </motion.div>
                        </div>
                    )}
                </AnimatePresence>
            </div>
        </BankAdminLayout>
    );
}

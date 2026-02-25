'use client';

import { useEffect, useState } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import { Plus, Edit, Trash2, Menu as MenuIcon, ChevronRight } from 'lucide-react';

interface MenuItem {
    id: number;
    title: string;
    description?: string;
    icon?: string;
    tool_id?: number;
    tool_name?: string;
    children: MenuItem[];
}

export default function MenuConfigPage() {
    const [bankId, setBankId] = useState<number | null>(null);
    const [menu, setMenu] = useState<MenuItem[]>([]);
    const [tools, setTools] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);
    const [showAddForm, setShowAddForm] = useState(false);
    const [editingItem, setEditingItem] = useState<MenuItem | null>(null);
    const [formData, setFormData] = useState({
        title: '',
        description: '',
        icon: '',
        parent_id: null as number | null,
        tool_id: null as number | null
    });

    useEffect(() => {
        fetchData();
    }, []);

    const fetchData = async () => {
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

                // Get menu
                const menuResponse = await fetch(`http://127.0.0.1:8000/api/agentic/banks/${bank.id}/menu`);
                const menuData = await menuResponse.json();
                setMenu(menuData);

                // Get tools
                const toolsResponse = await fetch('http://127.0.0.1:8000/api/agentic/tools');
                const toolsData = await toolsResponse.json();
                setTools(toolsData);
            }
        } catch (error) {
            console.error('Error:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();

        try {
            const token = localStorage.getItem('token');

            if (editingItem) {
                // Update
                await fetch(`http://127.0.0.1:8000/api/agentic/banks/${bankId}/menu/${editingItem.id}`, {
                    method: 'PUT',
                    headers: {
                        'Authorization': `Bearer ${token}`,
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(formData)
                });
            } else {
                // Create
                await fetch(`http://127.0.0.1:8000/api/agentic/banks/${bankId}/menu`, {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${token}`,
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(formData)
                });
            }

            // Reset and refresh
            setFormData({ title: '', description: '', icon: '', parent_id: null, tool_id: null });
            setShowAddForm(false);
            setEditingItem(null);
            fetchData();
        } catch (error) {
            console.error('Error:', error);
        }
    };

    const handleDelete = async (menuId: number) => {
        if (!confirm('Are you sure you want to delete this menu item?')) return;

        try {
            const token = localStorage.getItem('token');
            await fetch(`http://127.0.0.1:8000/api/agentic/banks/${bankId}/menu/${menuId}`, {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            fetchData();
        } catch (error) {
            console.error('Error:', error);
        }
    };

    const renderMenuItem = (item: MenuItem, level = 0) => (
        <div key={item.id} className={`${level > 0 ? 'ml-8' : ''}`}>
            <div className="bg-slate-800/50 border border-white/10 rounded-lg p-4 mb-2 flex items-center justify-between">
                <div className="flex items-center gap-3">
                    {item.icon && <span className="text-2xl">{item.icon}</span>}
                    <div>
                        <h4 className="font-medium text-white">{item.title}</h4>
                        {item.description && <p className="text-sm text-slate-400">{item.description}</p>}
                        {item.tool_name && (
                            <span className="text-xs text-blue-400">→ Tool: {item.tool_name}</span>
                        )}
                    </div>
                </div>

                <div className="flex gap-2">
                    <button
                        onClick={() => {
                            setEditingItem(item);
                            setFormData({
                                title: item.title,
                                description: item.description || '',
                                icon: item.icon || '',
                                parent_id: null,
                                tool_id: item.tool_id || null
                            });
                            setShowAddForm(true);
                        }}
                        className="p-2 text-blue-400 hover:bg-blue-500/10 rounded"
                    >
                        <Edit className="w-4 h-4" />
                    </button>
                    <button
                        onClick={() => handleDelete(item.id)}
                        className="p-2 text-red-400 hover:bg-red-500/10 rounded"
                    >
                        <Trash2 className="w-4 h-4" />
                    </button>
                </div>
            </div>

            {item.children && item.children.map(child => renderMenuItem(child, level + 1))}
        </div>
    );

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
                <div className="mb-8 flex items-center justify-between">
                    <div>
                        <h1 className="text-3xl font-bold text-white mb-2">Menu Configuration</h1>
                        <p className="text-slate-400">Manage your chatbot's menu structure</p>
                    </div>
                    <button
                        onClick={() => {
                            setShowAddForm(true);
                            setEditingItem(null);
                            setFormData({ title: '', description: '', icon: '', parent_id: null, tool_id: null });
                        }}
                        className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg"
                    >
                        <Plus className="w-5 h-5" />
                        Add Menu Item
                    </button>
                </div>

                {showAddForm && (
                    <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-6">
                        <h2 className="text-xl font-bold text-white mb-4">
                            {editingItem ? 'Edit Menu Item' : 'Add New Menu Item'}
                        </h2>
                        <form onSubmit={handleSubmit} className="space-y-4">
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-2">Title *</label>
                                    <input
                                        type="text"
                                        value={formData.title}
                                        onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                                        className="w-full px-4 py-2 bg-slate-800 border border-white/10 rounded-lg text-white"
                                        required
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-2">Icon (Emoji)</label>
                                    <input
                                        type="text"
                                        value={formData.icon}
                                        onChange={(e) => setFormData({ ...formData, icon: e.target.value })}
                                        className="w-full px-4 py-2 bg-slate-800 border border-white/10 rounded-lg text-white"
                                        placeholder="💳"
                                    />
                                </div>
                            </div>

                            <div>
                                <label className="block text-sm font-medium text-slate-300 mb-2">Description</label>
                                <input
                                    type="text"
                                    value={formData.description}
                                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                                    className="w-full px-4 py-2 bg-slate-800 border border-white/10 rounded-lg text-white"
                                />
                            </div>

                            <div>
                                <label className="block text-sm font-medium text-slate-300 mb-2">Assign Tool (Optional)</label>
                                <select
                                    value={formData.tool_id || ''}
                                    onChange={(e) => setFormData({ ...formData, tool_id: e.target.value ? parseInt(e.target.value) : null })}
                                    className="w-full px-4 py-2 bg-slate-800 border border-white/10 rounded-lg text-white"
                                >
                                    <option value="">No Tool (Use LLM)</option>
                                    {Array.isArray(tools) && tools.map(tool => (
                                        <option key={tool.id} value={tool.id}>{tool.display_name}</option>
                                    ))}
                                </select>
                            </div>

                            <div className="flex gap-2">
                                <button type="submit" className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg">
                                    {editingItem ? 'Update' : 'Create'}
                                </button>
                                <button
                                    type="button"
                                    onClick={() => {
                                        setShowAddForm(false);
                                        setEditingItem(null);
                                    }}
                                    className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg"
                                >
                                    Cancel
                                </button>
                            </div>
                        </form>
                    </div>
                )}

                <div className="space-y-2">
                    {(!menu || menu.length === 0) ? (
                        <div className="text-center py-12 text-slate-400">
                            <MenuIcon className="w-12 h-12 mx-auto mb-3 opacity-50" />
                            <p>No menu items yet. Add your first menu item to get started.</p>
                        </div>
                    ) : (
                        Array.isArray(menu) && menu.map(item => renderMenuItem(item))
                    )}
                </div>
            </div>
        </BankAdminLayout>
    );
}

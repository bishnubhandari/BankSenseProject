'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { bankAPI, scrapingAPI } from '@/utils/api';
import Link from 'next/link';
import ProtectedRoute from '@/components/ProtectedRoute';
import AdminHeader from '@/components/AdminHeader';
import {
    ArrowLeft,
    Plus,
    Edit,
    Trash2,
    Upload,
    RefreshCw,
    Building2,
} from 'lucide-react';

function AdminBanksPageContent() {
    const queryClient = useQueryClient();
    const router = useRouter(); // Import useRouter at top level first
    const [showAddForm, setShowAddForm] = useState(false);
    const [editingBank, setEditingBank] = useState<any>(null);

    const { data: banksData, isLoading } = useQuery({
        queryKey: ['admin-banks'],
        queryFn: async () => {
            const response = await bankAPI.getAllAdmin();
            return response.data;
        },
    });

    const createMutation = useMutation({
        mutationFn: (data: any) => bankAPI.create(data),
        onSuccess: (data: any) => { // Receive created bank data
            queryClient.invalidateQueries({ queryKey: ['admin-banks'] });
            setShowAddForm(false);
            // Redirect to the detail page of the newly created bank
            if (data?.data?.id) {
                router.push(`/admin/banks/${data.data.id}`);
            } else if (data?.id) {
                // Fallback if data structure is different
                router.push(`/admin/banks/${data.id}`);
            }
        },
    });

    const updateMutation = useMutation({
        mutationFn: ({ id, data }: any) => bankAPI.update(id, data),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['admin-banks'] });
            setEditingBank(null);
        },
    });

    const deleteMutation = useMutation({
        mutationFn: (id: number) => bankAPI.delete(id),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['admin-banks'] });
        },
    });

    const scrapeMutation = useMutation({
        mutationFn: (bankId: number) => scrapingAPI.triggerScraping(bankId),
        onSuccess: () => {
            alert('Scraping job started! Check the Scraping tab for progress.');
        },
    });

    const banks = banksData || [];

    return (
        <div className="min-h-screen bg-slate-950">
            {/* Content */}
            <div className="container mx-auto px-4 py-8">
                {/* Add Bank Button */}
                <div className="flex justify-between items-center mb-6">
                    <h2 className="text-2xl font-bold text-white">Manage Banks</h2>
                    <button
                        onClick={() => setShowAddForm(true)}
                        className="btn-primary flex items-center gap-2"
                    >
                        <Plus className="w-5 h-5" />
                        Add Bank
                    </button>
                </div>

                {/* Add/Edit Form */}
                {(showAddForm || editingBank) && (
                    <BankForm
                        bank={editingBank}
                        onSubmit={(data: any) => {
                            if (editingBank) {
                                updateMutation.mutate({ id: editingBank.id, data });
                            } else {
                                createMutation.mutate(data);
                            }
                        }}
                        onCancel={() => {
                            setShowAddForm(false);
                            setEditingBank(null);
                        }}
                    />
                )}

                {/* Banks List */}
                <div className="bg-slate-900/50 rounded-xl shadow-lg overflow-hidden border border-white/10">
                    <table className="w-full">
                        <thead className="bg-slate-800/50 border-b border-white/10">
                            <tr>
                                <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">
                                    Bank
                                </th>
                                <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">
                                    Website
                                </th>
                                <th className="px-6 py-3 text-left text-xs font-medium text-slate-300 uppercase">
                                    Status
                                </th>
                                <th className="px-6 py-3 text-right text-xs font-medium text-slate-300 uppercase">
                                    Actions
                                </th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-white/5">
                            {banks.map((bank: any) => (
                                <tr key={bank.id} className="hover:bg-white/5">
                                    <td className="px-6 py-4">
                                        <div className="flex items-center gap-3">
                                            {bank.logo_url ? (
                                                <img
                                                    src={bank.logo_url}
                                                    alt={bank.name}
                                                    className="h-10 w-10 object-contain"
                                                />
                                            ) : (
                                                <Building2 className="h-10 w-10 text-slate-400" />
                                            )}
                                            <div>
                                                <div className="font-semibold text-white">{bank.name}</div>
                                                <div className="text-sm text-slate-400">{bank.slug}</div>
                                            </div>
                                        </div>
                                    </td>
                                    <td className="px-6 py-4">
                                        <a
                                            href={bank.website_url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="text-blue-400 hover:underline text-sm"
                                        >
                                            {bank.website_url}
                                        </a>
                                    </td>
                                    <td className="px-6 py-4">
                                        <span
                                            className={`px-2 py-1 rounded-full text-xs font-semibold ${bank.is_active
                                                ? 'bg-green-500/20 text-green-300'
                                                : 'bg-red-500/20 text-red-300'
                                                }`}
                                        >
                                            {bank.is_active ? 'Active' : 'Inactive'}
                                        </span>
                                    </td>
                                    <td className="px-6 py-4 text-right">
                                        <div className="flex items-center justify-end gap-2">
                                            <button
                                                onClick={() => scrapeMutation.mutate(bank.id)}
                                                className="p-2 text-purple-400 hover:bg-purple-500/10 rounded"
                                                title="Trigger Scraping"
                                            >
                                                <RefreshCw className="w-4 h-4" />
                                            </button>
                                            <Link
                                                href={`/admin/banks/${bank.id}`}
                                                className="p-2 text-blue-400 hover:bg-blue-500/10 rounded"
                                                title="Edit & Settings"
                                            >
                                                <Edit className="w-4 h-4" />
                                            </Link>
                                            <button
                                                onClick={() => {
                                                    if (confirm(`Delete ${bank.name}?`)) {
                                                        deleteMutation.mutate(bank.id);
                                                    }
                                                }}
                                                className="p-2 text-red-400 hover:bg-red-500/10 rounded"
                                            >
                                                <Trash2 className="w-4 h-4" />
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}

function BankForm({ bank, onSubmit, onCancel }: any) {
    const [formData, setFormData] = useState({
        name: bank?.name || '',
        slug: bank?.slug || '',
        website_url: bank?.website_url || '',
        sitemap_url: bank?.sitemap_url || '',
        theme_color: bank?.theme_color || '#1E40AF',
        is_active: bank?.is_active ?? true,
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        onSubmit(formData);
    };

    return (
        <div className="bg-white rounded-xl shadow-lg p-6 mb-6">
            <h2 className="text-xl font-bold mb-4">
                {bank ? 'Edit Bank' : 'Add New Bank'}
            </h2>
            <p className="text-sm text-gray-500 mb-6">
                Fill in the basic details to create the bank. You can add documents, upload logos, and configure advanced settings on the next screen.
            </p>
            <form onSubmit={handleSubmit} className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Bank Name
                        </label>
                        <input
                            type="text"
                            value={formData.name}
                            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                            className="input-field"
                            required
                        />
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Slug
                        </label>
                        <input
                            type="text"
                            value={formData.slug}
                            onChange={(e) => setFormData({ ...formData, slug: e.target.value })}
                            className="input-field"
                            required
                        />
                    </div>
                </div>

                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Website URL
                    </label>
                    <input
                        type="url"
                        value={formData.website_url}
                        onChange={(e) =>
                            setFormData({ ...formData, website_url: e.target.value })
                        }
                        className="input-field"
                        required
                    />
                </div>

                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                        Sitemap URL (Optional)
                    </label>
                    <input
                        type="url"
                        value={formData.sitemap_url}
                        placeholder="https://example.com/sitemap.xml"
                        onChange={(e) =>
                            setFormData({ ...formData, sitemap_url: e.target.value })
                        }
                        className="input-field"
                    />
                </div>

                <div className="grid grid-cols-2 gap-4">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Theme Color
                        </label>
                        <input
                            type="color"
                            value={formData.theme_color}
                            onChange={(e) =>
                                setFormData({ ...formData, theme_color: e.target.value })
                            }
                            className="h-12 w-full rounded-lg border-2 border-gray-200"
                        />
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Status
                        </label>
                        <select
                            value={formData.is_active ? 'active' : 'inactive'}
                            onChange={(e) =>
                                setFormData({ ...formData, is_active: e.target.value === 'active' })
                            }
                            className="input-field"
                        >
                            <option value="active">Active</option>
                            <option value="inactive">Inactive</option>
                        </select>
                    </div>
                </div>

                <div className="flex gap-2">
                    <button type="submit" className="btn-primary">
                        {bank ? 'Update' : 'Create & Configure'} Bank
                    </button>
                    <button type="button" onClick={onCancel} className="btn-secondary">
                        Cancel
                    </button>
                </div>
            </form>
        </div>
    );
}

import BankAdminLayout from '@/components/BankAdminLayout';

export default function AdminBanksPage() {
    return (
        <ProtectedRoute requireAdmin={true}>
            <BankAdminLayout>
                <AdminBanksPageContent />
            </BankAdminLayout>
        </ProtectedRoute>
    );
}

'use client';

import { useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { bankAPI, documentAPI, scrapingAPI } from '@/utils/api';
import Link from 'next/link';
import {
    ArrowLeft,
    Save,
    Upload,
    FileText,
    RefreshCw,
    Trash2,
    Check,
    AlertCircle,
    Globe,
    Settings,
    Database,
    File as FileIcon,
    Building2,
    Code
} from 'lucide-react';

export default function BankDetailPage() {
    const params = useParams();
    const router = useRouter();
    const queryClient = useQueryClient();
    const bankId = parseInt(params.id as string);
    const [activeTab, setActiveTab] = useState('settings');

    // Fetch Bank Details
    const { data: bank, isLoading: isBankLoading } = useQuery({
        queryKey: ['admin-bank', bankId],
        queryFn: async () => {
            const response = await bankAPI.getById(bankId);
            return response.data;
        },
    });

    // Fetch Documents
    const { data: documents, isLoading: isDocsLoading } = useQuery({
        queryKey: ['admin-bank-docs', bankId],
        queryFn: async () => {
            const response = await documentAPI.getAll(bankId);
            return response.data;
        },
    });

    // Fetch Scraped Content Stats (Optional, could add later)

    const updateMutation = useMutation({
        mutationFn: (data: any) => bankAPI.update(bankId, data),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['admin-bank', bankId] });
            alert('Bank settings updated successfully');
        },
    });

    const uploadLogoMutation = useMutation({
        mutationFn: (file: File) => bankAPI.uploadLogo(bankId, file),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['admin-bank', bankId] });
            alert('Logo uploaded successfully');
        },
    });

    const uploadDocMutation = useMutation({
        mutationFn: (file: File) => documentAPI.upload(bankId, file),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['admin-bank-docs', bankId] });
            alert('Document uploaded and indexed successfully');
        },
        onError: (error: any) => {
            alert(`Upload failed: ${error.response?.data?.detail || error.message}`);
        }
    });

    const scrapeMutation = useMutation({
        mutationFn: () => scrapingAPI.triggerScraping(bankId),
        onSuccess: () => {
            alert('Scraping job started!');
        },
    });

    if (isBankLoading) {
        return <div className="p-8 text-center text-gray-500">Loading bank details...</div>;
    }

    if (!bank) {
        return <div className="p-8 text-center text-red-500">Bank not found</div>;
    }

    return (
        <div className="min-h-screen bg-gray-50">
            {/* Header */}
            <header className="bg-white border-b border-gray-200">
                <div className="container mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-4">
                            <Link href="/admin" className="text-gray-600 hover:text-gray-800">
                                <ArrowLeft className="w-6 h-6" />
                            </Link>
                            <div>
                                <h1 className="text-2xl font-bold text-gray-800">{bank.name}</h1>
                                <p className="text-sm text-gray-500">Admin Portal</p>
                            </div>
                        </div>
                        <div className="flex gap-2">
                            <a
                                href={bank.website_url}
                                target="_blank"
                                className="btn-secondary flex items-center gap-2 text-sm"
                            >
                                <Globe className="w-4 h-4" />
                                Visit Website
                            </a>
                        </div>
                    </div>
                </div>
            </header>

            {/* Content */}
            <div className="container mx-auto px-4 py-8">
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
                    {/* Sidebar Tabs */}
                    <div className="lg:col-span-1 space-y-2">
                        <button
                            onClick={() => setActiveTab('settings')}
                            className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg font-medium transition-colors ${activeTab === 'settings'
                                ? 'bg-blue-50 text-blue-700'
                                : 'bg-white text-gray-600 hover:bg-gray-50'
                                }`}
                        >
                            <Settings className="w-5 h-5" />
                            General Settings
                        </button>
                        <button
                            onClick={() => setActiveTab('documents')}
                            className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg font-medium transition-colors ${activeTab === 'documents'
                                ? 'bg-blue-50 text-blue-700'
                                : 'bg-white text-gray-600 hover:bg-gray-50'
                                }`}
                        >
                            <FileText className="w-5 h-5" />
                            Internal Documents
                        </button>
                        <button
                            onClick={() => setActiveTab('scraping')}
                            className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg font-medium transition-colors ${activeTab === 'scraping'
                                ? 'bg-blue-50 text-blue-700'
                                : 'bg-white text-gray-600 hover:bg-gray-50'
                                }`}
                        >
                            <Database className="w-5 h-5" />
                            Web Scraping
                        </button>
                        <button
                            onClick={() => setActiveTab('embed')}
                            className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg font-medium transition-colors ${activeTab === 'embed'
                                ? 'bg-blue-50 text-blue-700'
                                : 'bg-white text-gray-600 hover:bg-gray-50'
                                }`}
                        >
                            <Code className="w-5 h-5" />
                            Embed Code
                        </button>
                    </div>

                    {/* Main Content */}
                    <div className="lg:col-span-3">
                        {/* Settings Tab */}
                        {activeTab === 'settings' && (
                            <div className="bg-white rounded-xl shadow-lg p-6 space-y-6">
                                <h2 className="text-xl font-bold border-b pb-4">General Configuration</h2>
                                <BankSettingsForm
                                    bank={bank}
                                    onSubmit={(data: any) => updateMutation.mutate(data)}
                                    onUploadLogo={(file: File) => uploadLogoMutation.mutate(file)}
                                />
                            </div>
                        )}

                        {/* Documents Tab */}
                        {activeTab === 'documents' && (
                            <div className="bg-white rounded-xl shadow-lg p-6 space-y-6">
                                <div className="flex items-center justify-between border-b pb-4">
                                    <h2 className="text-xl font-bold">Internal Documents (RAG)</h2>
                                    <div className="relative">
                                        <input
                                            type="file"
                                            id="doc-upload"
                                            className="hidden"
                                            accept=".pdf"
                                            onChange={(e) => {
                                                const file = e.target.files?.[0];
                                                if (file) uploadDocMutation.mutate(file);
                                            }}
                                        />
                                        <label
                                            htmlFor="doc-upload"
                                            className="btn-primary flex items-center gap-2 cursor-pointer"
                                        >
                                            {uploadDocMutation.isPending ? (
                                                <RefreshCw className="w-4 h-4 animate-spin" />
                                            ) : (
                                                <Upload className="w-4 h-4" />
                                            )}
                                            Upload Document
                                        </label>
                                    </div>
                                </div>
                                <p className="text-sm text-gray-500">
                                    Upload PDF documents (policies, FAQs, etc.) to include them in the chatbot's knowledge base.
                                </p>

                                <div className="space-y-4">
                                    {isDocsLoading ? (
                                        <div className="text-center py-8 text-gray-500">Loading documents...</div>
                                    ) : documents?.length > 0 ? (
                                        documents.map((doc: any) => (
                                            <div key={doc.id} className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50">
                                                <div className="flex items-center gap-3">
                                                    <div className="p-2 bg-red-100 text-red-600 rounded">
                                                        <FileIcon className="w-5 h-5" />
                                                    </div>
                                                    <div>
                                                        <a href="#" className="font-medium text-gray-900 hover:text-blue-600">
                                                            {doc.meta_data?.original_filename || doc.title}
                                                        </a>
                                                        <div className="text-sm text-gray-500">
                                                            {(doc.meta_data?.file_size / 1024).toFixed(1)} KB • Uploaded {new Date(doc.scraped_at).toLocaleDateString()}
                                                        </div>
                                                    </div>
                                                </div>
                                                <div className="flex items-center gap-2">
                                                    <span className="px-2 py-1 bg-green-100 text-green-700 text-xs rounded-full">Indexed</span>
                                                </div>
                                            </div>
                                        ))
                                    ) : (
                                        <div className="text-center py-12 border-2 border-dashed border-gray-200 rounded-xl">
                                            <FileText className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                                            <p className="text-gray-500">No documents uploaded yet</p>
                                        </div>
                                    )}
                                </div>
                            </div>
                        )}

                        {/* Scraping Tab */}
                        {activeTab === 'scraping' && (
                            <div className="bg-white rounded-xl shadow-lg p-6 space-y-6">
                                <div className="flex items-center justify-between border-b pb-4">
                                    <h2 className="text-xl font-bold">Web Scraping</h2>
                                    <button
                                        onClick={() => scrapeMutation.mutate()}
                                        className="btn-primary flex items-center gap-2"
                                    >
                                        <RefreshCw className="w-4 h-4" />
                                        Trigger New Scrape
                                    </button>
                                </div>
                                <div className="space-y-4">
                                    <div className="p-4 bg-gray-50 rounded-lg">
                                        <h3 className="font-medium mb-2">Configuration</h3>
                                        <p className="text-sm text-gray-600">
                                            <strong>Website URL:</strong> {bank.website_url}<br />
                                            <strong>Sitemap URL:</strong> {bank.sitemap_url || 'Not set (will allow recursive crawling)'}
                                        </p>
                                    </div>

                                    <div className="p-4 border border-blue-100 bg-blue-50 rounded-lg flex gap-3">
                                        <AlertCircle className="w-5 h-5 text-blue-600 flex-shrink-0" />
                                        <div className="text-sm text-blue-800">
                                            System will prioritize the Sitemap if provided. Otherwise it will crawl the website distinctively starting from the home page.
                                        </div>
                                    </div>
                                </div>
                            </div>
                        )}

                        {/* Embed Code Tab */}
                        {activeTab === 'embed' && (
                            <div className="bg-white rounded-xl shadow-lg p-6 space-y-6">
                                <div className="border-b pb-4">
                                    <h2 className="text-xl font-bold">Embed Code</h2>
                                    <p className="text-sm text-gray-500 mt-2">
                                        Copy and paste this code into your website to add the chatbot widget.
                                    </p>
                                </div>

                                <EmbedCodeDisplay bankSlug={bank.slug} />
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}

function EmbedCodeDisplay({ bankSlug }: { bankSlug: string }) {
    const [copied, setCopied] = useState(false);
    const embedCode = `<!-- BankSense Chatbot Widget -->
<script 
  src="http://localhost:3000/embed.js" 
  data-bank-id="${bankSlug}"
  data-base-url="http://localhost:3000"
></script>`;

    const handleCopy = () => {
        navigator.clipboard.writeText(embedCode);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    return (
        <div className="space-y-4">
            <div className="relative">
                <pre className="bg-slate-950 text-slate-100 p-6 rounded-lg overflow-x-auto text-sm">
                    <code>{embedCode}</code>
                </pre>
                <button
                    onClick={handleCopy}
                    className="absolute top-4 right-4 btn-secondary flex items-center gap-2 text-sm"
                >
                    {copied ? (
                        <>
                            <Check className="w-4 h-4 text-green-600" />
                            Copied!
                        </>
                    ) : (
                        <>
                            <Code className="w-4 h-4" />
                            Copy Code
                        </>
                    )}
                </button>
            </div>

            <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                <h3 className="font-medium text-blue-900 mb-2">How to Use:</h3>
                <ol className="text-sm text-blue-800 space-y-1 list-decimal list-inside">
                    <li>Copy the code above</li>
                    <li>Paste it before the closing <code className="bg-blue-100 px-1 rounded">&lt;/body&gt;</code> tag in your HTML</li>
                    <li>The chatbot will appear as a floating button on the bottom-right of your website</li>
                </ol>
            </div>

            <div className="p-4 bg-gray-50 rounded-lg">
                <h3 className="font-medium text-gray-900 mb-2">Preview:</h3>
                <a
                    href={`/bank/${bankSlug}`}
                    target="_blank"
                    className="text-blue-600 hover:underline text-sm"
                >
                    View chatbot in action →
                </a>
            </div>
        </div>
    );
}

function BankSettingsForm({ bank, onSubmit, onUploadLogo }: any) {
    const [formData, setFormData] = useState({
        name: bank.name,
        slug: bank.slug,
        website_url: bank.website_url,
        sitemap_url: bank.sitemap_url || '',
        theme_color: bank.theme_color,
        is_active: bank.is_active,
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        onSubmit(formData);
    };

    return (
        <form onSubmit={handleSubmit} className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Bank Name</label>
                    <input
                        type="text"
                        value={formData.name}
                        onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                        className="input-field"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Slug</label>
                    <input
                        type="text"
                        value={formData.slug}
                        readOnly
                        className="input-field bg-gray-50"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Website URL</label>
                    <input
                        type="url"
                        value={formData.website_url}
                        onChange={(e) => setFormData({ ...formData, website_url: e.target.value })}
                        className="input-field"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Sitemap URL (Optional)</label>
                    <input
                        type="url"
                        value={formData.sitemap_url}
                        placeholder="https://example.com/sitemap.xml"
                        onChange={(e) => setFormData({ ...formData, sitemap_url: e.target.value })}
                        className="input-field"
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Theme Color</label>
                    <div className="flex gap-2">
                        <input
                            type="color"
                            value={formData.theme_color}
                            onChange={(e) => setFormData({ ...formData, theme_color: e.target.value })}
                            className="h-10 w-20 rounded border border-gray-300"
                        />
                        <input
                            type="text"
                            value={formData.theme_color}
                            onChange={(e) => setFormData({ ...formData, theme_color: e.target.value })}
                            className="input-field flex-1"
                        />
                    </div>
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Bank Status</label>
                    <select
                        value={formData.is_active ? 'active' : 'inactive'}
                        onChange={(e) => setFormData({ ...formData, is_active: e.target.value === 'active' })}
                        className="input-field"
                    >
                        <option value="active">Active (Visible)</option>
                        <option value="inactive">Inactive (Hidden)</option>
                    </select>
                </div>
            </div>

            <div className="border-t pt-6">
                <h3 className="text-sm font-medium text-gray-700 mb-4">Bank Logo</h3>
                <div className="flex items-center gap-6">
                    <div className="w-24 h-24 bg-gray-100 rounded-lg flex items-center justify-center border border-gray-200 overflow-hidden">
                        {bank.logo_url ? (
                            <img src={bank.logo_url} alt="Logo" className="w-full h-full object-contain" />
                        ) : (
                            <Building2 className="w-8 h-8 text-gray-400" />
                        )}
                    </div>
                    <div>
                        <input
                            type="file"
                            id="logo-upload"
                            className="hidden"
                            accept="image/*"
                            onChange={(e) => {
                                const file = e.target.files?.[0];
                                if (file) onUploadLogo(file);
                            }}
                        />
                        <label htmlFor="logo-upload" className="btn-secondary cursor-pointer inline-flex items-center gap-2">
                            <Upload className="w-4 h-4" />
                            Upload New Logo
                        </label>
                        <p className="text-xs text-gray-500 mt-2">Recommended size: 200x200px (PNG/SVG)</p>
                    </div>
                </div>
            </div>

            <div className="flex justify-end pt-4 border-t">
                <button type="submit" className="btn-primary flex items-center gap-2">
                    <Save className="w-4 h-4" />
                    Save Changes
                </button>
            </div>
        </form>
    );
}

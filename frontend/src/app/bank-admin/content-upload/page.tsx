'use client';

import { useState } from 'react';
import { Upload, FileText, Link as LinkIcon, Trash2, Check, X } from 'lucide-react';
import BankAdminLayout from '@/components/BankAdminLayout';

export default function ContentUploadPage() {
    const [uploadType, setUploadType] = useState<'file' | 'url'>('file');
    const [uploading, setUploading] = useState(false);
    const [uploadedFiles, setUploadedFiles] = useState<any[]>([]);

    const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const files = e.target.files;
        if (!files) return;

        setUploading(true);
        // Simulate upload
        setTimeout(() => {
            const newFiles = Array.from(files).map(file => ({
                id: Date.now() + Math.random(),
                name: file.name,
                size: (file.size / 1024).toFixed(2) + ' KB',
                type: file.type,
                status: 'processed',
                uploadedAt: new Date().toLocaleString()
            }));
            setUploadedFiles([...uploadedFiles, ...newFiles]);
            setUploading(false);
        }, 2000);
    };

    const handleUrlSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        const formData = new FormData(e.target as HTMLFormElement);
        const url = formData.get('url') as string;

        setUploading(true);
        // Simulate scraping
        setTimeout(() => {
            const newFile = {
                id: Date.now(),
                name: url,
                size: 'N/A',
                type: 'url',
                status: 'processed',
                uploadedAt: new Date().toLocaleString()
            };
            setUploadedFiles([...uploadedFiles, newFile]);
            setUploading(false);
            (e.target as HTMLFormElement).reset();
        }, 3000);
    };

    const deleteFile = (id: number) => {
        setUploadedFiles(uploadedFiles.filter(f => f.id !== id));
    };

    return (
        <BankAdminLayout>
            <div className="p-8">
                <div className="max-w-6xl mx-auto">
                    <h1 className="text-3xl font-bold text-gray-100 mb-2">Content Upload</h1>
                    <p className="text-gray-400 mb-8">
                        Upload documents or scrape URLs to train your AI chatbot
                    </p>

                    {/* Upload Type Selector */}
                    <div className="flex gap-4 mb-6">
                        <button
                            onClick={() => setUploadType('file')}
                            className={`flex-1 py-3 px-6 rounded-xl font-medium transition-all ${uploadType === 'file'
                                ? 'bg-blue-600 text-white'
                                : 'glass-effect text-gray-400 hover:text-white'
                                }`}
                        >
                            <FileText className="w-5 h-5 inline mr-2" />
                            Upload Files
                        </button>
                        <button
                            onClick={() => setUploadType('url')}
                            className={`flex-1 py-3 px-6 rounded-xl font-medium transition-all ${uploadType === 'url'
                                ? 'bg-blue-600 text-white'
                                : 'glass-effect text-gray-400 hover:text-white'
                                }`}
                        >
                            <LinkIcon className="w-5 h-5 inline mr-2" />
                            Scrape URL
                        </button>
                    </div>

                    {/* Upload Area */}
                    <div className="glass-effect rounded-2xl p-8 mb-8">
                        {uploadType === 'file' ? (
                            <div>
                                <label className="block">
                                    <div className="border-2 border-dashed border-white/20 rounded-xl p-12 text-center hover:border-blue-500 transition-colors cursor-pointer">
                                        <Upload className="w-12 h-12 mx-auto mb-4 text-gray-400" />
                                        <p className="text-gray-300 mb-2">
                                            Click to upload or drag and drop
                                        </p>
                                        <p className="text-sm text-gray-500">
                                            PDF, DOC, DOCX, TXT (Max 10MB)
                                        </p>
                                        <input
                                            type="file"
                                            multiple
                                            accept=".pdf,.doc,.docx,.txt"
                                            onChange={handleFileUpload}
                                            className="hidden"
                                        />
                                    </div>
                                </label>
                            </div>
                        ) : (
                            <form onSubmit={handleUrlSubmit}>
                                <label className="block text-sm font-medium text-gray-300 mb-2">
                                    Website URL
                                </label>
                                <div className="flex gap-2">
                                    <input
                                        type="url"
                                        name="url"
                                        placeholder="https://example.com"
                                        className="input-field-dark flex-1"
                                        required
                                    />
                                    <button
                                        type="submit"
                                        disabled={uploading}
                                        className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-xl font-medium transition-colors disabled:opacity-50"
                                    >
                                        {uploading ? 'Scraping...' : 'Scrape'}
                                    </button>
                                </div>
                                <p className="text-sm text-gray-500 mt-2">
                                    Enter a URL to automatically scrape and index its content
                                </p>
                            </form>
                        )}

                        {uploading && (
                            <div className="mt-6 flex items-center justify-center gap-3 text-blue-400">
                                <div className="w-5 h-5 border-2 border-blue-400 border-t-transparent rounded-full animate-spin"></div>
                                <span>Processing content...</span>
                            </div>
                        )}
                    </div>

                    {/* Uploaded Files */}
                    <div className="glass-effect rounded-2xl overflow-hidden">
                        <div className="bg-white/5 px-6 py-4 border-b border-white/10">
                            <h2 className="font-semibold text-gray-100">
                                Uploaded Content ({uploadedFiles.length})
                            </h2>
                        </div>
                        <div className="divide-y divide-white/10">
                            {uploadedFiles.length === 0 ? (
                                <div className="p-12 text-center text-gray-500">
                                    No content uploaded yet
                                </div>
                            ) : (
                                uploadedFiles.map((file) => (
                                    <div key={file.id} className="p-4 hover:bg-white/5 transition-colors">
                                        <div className="flex items-center justify-between">
                                            <div className="flex items-center gap-4 flex-1">
                                                <div className="w-10 h-10 bg-blue-600/20 rounded-lg flex items-center justify-center">
                                                    {file.type === 'url' ? (
                                                        <LinkIcon className="w-5 h-5 text-blue-400" />
                                                    ) : (
                                                        <FileText className="w-5 h-5 text-blue-400" />
                                                    )}
                                                </div>
                                                <div className="flex-1">
                                                    <p className="text-gray-200 font-medium truncate">
                                                        {file.name}
                                                    </p>
                                                    <p className="text-sm text-gray-500">
                                                        {file.size} • {file.uploadedAt}
                                                    </p>
                                                </div>
                                            </div>
                                            <div className="flex items-center gap-3">
                                                <span className="flex items-center gap-1 text-sm text-green-400">
                                                    <Check className="w-4 h-4" />
                                                    {file.status}
                                                </span>
                                                <button
                                                    onClick={() => deleteFile(file.id)}
                                                    className="p-2 hover:bg-red-500/20 text-red-400 rounded-lg transition-colors"
                                                >
                                                    <Trash2 className="w-4 h-4" />
                                                </button>
                                            </div>
                                        </div>
                                    </div>
                                ))
                            )}
                        </div>
                    </div>

                    {/* Info Box */}
                    <div className="glass-effect rounded-2xl p-6 mt-6">
                        <h3 className="font-semibold text-gray-100 mb-3">ℹ️ How it works</h3>
                        <ul className="space-y-2 text-sm text-gray-400">
                            <li>• Uploaded content is automatically processed and indexed</li>
                            <li>• The AI chatbot uses this content to answer customer questions</li>
                            <li>• Supported formats: PDF, DOC, DOCX, TXT, and web URLs</li>
                            <li>• Content is securely stored and only accessible by your chatbot</li>
                            <li>• You can delete content anytime to remove it from the knowledge base</li>
                        </ul>
                    </div>
                </div>
            </div>
        </BankAdminLayout>
    );
}

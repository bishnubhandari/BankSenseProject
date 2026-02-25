'use client';

import { useState } from 'react';
import { Code, Copy, Check } from 'lucide-react';
import BankAdminLayout from '@/components/BankAdminLayout';

export default function EmbedCodePage() {
    const [copied, setCopied] = useState(false);
    const [bankSlug, setBankSlug] = useState('nic-asia'); // This should come from auth context

    const embedCode = `<!-- BankSense AI Chatbot -->
<script>
  (function() {
    var chatWidget = document.createElement('div');
    chatWidget.id = 'banksense-chat-widget';
    document.body.appendChild(chatWidget);
    
    var script = document.createElement('script');
    script.src = 'https://banksense.ai/widget.js';
    script.setAttribute('data-bank-slug', '${bankSlug}');
    script.async = true;
    document.body.appendChild(script);
  })();
</script>
<!-- End BankSense AI Chatbot -->`;

    const copyToClipboard = () => {
        navigator.clipboard.writeText(embedCode);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    return (
        <BankAdminLayout>
            <div className="p-8">
                <div className="max-w-4xl mx-auto">
                    <h1 className="text-3xl font-bold text-gray-100 mb-2">Embed Code</h1>
                    <p className="text-gray-400 mb-8">
                        Add this code to your website to integrate the AI chatbot
                    </p>

                    {/* Instructions */}
                    <div className="glass-effect rounded-2xl p-6 mb-6">
                        <h2 className="text-xl font-bold text-gray-100 mb-4 flex items-center gap-2">
                            <Code className="w-5 h-5" />
                            How to Install
                        </h2>
                        <ol className="space-y-3 text-gray-300">
                            <li className="flex gap-3">
                                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-blue-600 text-white text-sm flex items-center justify-center">1</span>
                                <span>Copy the embed code below</span>
                            </li>
                            <li className="flex gap-3">
                                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-blue-600 text-white text-sm flex items-center justify-center">2</span>
                                <span>Paste it before the closing <code className="bg-white/10 px-2 py-1 rounded">&lt;/body&gt;</code> tag of your website</span>
                            </li>
                            <li className="flex gap-3">
                                <span className="flex-shrink-0 w-6 h-6 rounded-full bg-blue-600 text-white text-sm flex items-center justify-center">3</span>
                                <span>The chatbot will automatically appear on all pages</span>
                            </li>
                        </ol>
                    </div>

                    {/* Embed Code */}
                    <div className="glass-effect rounded-2xl overflow-hidden">
                        <div className="bg-white/5 px-6 py-4 flex items-center justify-between border-b border-white/10">
                            <h3 className="font-semibold text-gray-100">Embed Code</h3>
                            <button
                                onClick={copyToClipboard}
                                className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                            >
                                {copied ? (
                                    <>
                                        <Check className="w-4 h-4" />
                                        Copied!
                                    </>
                                ) : (
                                    <>
                                        <Copy className="w-4 h-4" />
                                        Copy Code
                                    </>
                                )}
                            </button>
                        </div>
                        <div className="p-6">
                            <pre className="bg-slate-900 p-4 rounded-lg overflow-x-auto">
                                <code className="text-sm text-green-400 font-mono">
                                    {embedCode}
                                </code>
                            </pre>
                        </div>
                    </div>

                    {/* Preview */}
                    <div className="glass-effect rounded-2xl p-6 mt-6">
                        <h3 className="font-semibold text-gray-100 mb-4">Preview</h3>
                        <p className="text-gray-400 mb-4">
                            The chatbot will appear as a floating button in the bottom-right corner of your website.
                        </p>
                        <div className="bg-slate-900 rounded-lg p-8 relative h-64">
                            <div className="absolute bottom-4 right-4">
                                <div className="w-14 h-14 bg-blue-600 rounded-full flex items-center justify-center shadow-2xl">
                                    <svg className="w-7 h-7 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
                                    </svg>
                                </div>
                            </div>
                            <div className="text-center text-gray-500 mt-20">
                                Your Website Content
                            </div>
                        </div>
                    </div>

                    {/* Customization Options */}
                    <div className="glass-effect rounded-2xl p-6 mt-6">
                        <h3 className="font-semibold text-gray-100 mb-4">Customization Options</h3>
                        <div className="space-y-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">
                                    Position
                                </label>
                                <select className="input-field-dark w-full">
                                    <option>Bottom Right (Default)</option>
                                    <option>Bottom Left</option>
                                    <option>Top Right</option>
                                    <option>Top Left</option>
                                </select>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">
                                    Theme Color
                                </label>
                                <input type="color" className="input-field-dark w-full h-12" defaultValue="#3b82f6" />
                            </div>
                            <div className="flex items-center gap-2">
                                <input type="checkbox" id="auto-open" className="rounded" defaultChecked />
                                <label htmlFor="auto-open" className="text-sm text-gray-300">
                                    Auto-open chat on page load
                                </label>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </BankAdminLayout>
    );
}

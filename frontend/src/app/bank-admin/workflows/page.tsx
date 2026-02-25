'use client';

import { useState, useEffect } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import {
    Plus,
    Trash2,
    Save,
    Edit,
    Check,
    X,
    List,
    MessageSquare,
    ArrowRight,
    GripVertical,
    FileJson
} from 'lucide-react';

export default function WorkflowsPage() {
    const [workflows, setWorkflows] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);
    const [isEditing, setIsEditing] = useState(false);

    // Form State
    const [selectedId, setSelectedId] = useState<number | null>(null);
    const [formData, setFormData] = useState<any>({
        name: '',
        description: '',
        trigger_phrases: [],
        steps: [],
        final_tool: '',
        initial_message: '',
        success_message: '',
        failure_message: ''
    });

    // UI Helper State
    const [jsonMode, setJsonMode] = useState(false); // Toggle between UI builder and JSON
    const [triggerTextInput, setTriggerTextInput] = useState('');

    useEffect(() => {
        fetchWorkflows();
    }, []);

    const fetchWorkflows = async () => {
        try {
            const token = localStorage.getItem('token');
            const res = await fetch('http://127.0.0.1:8000/api/admin/workflows/', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (res.ok) {
                setWorkflows(await res.json());
            }
        } catch (error) {
            console.error(error);
        } finally {
            setLoading(false);
        }
    };

    const handleCreateNew = () => {
        setSelectedId(null);
        setFormData({
            name: 'New Workflow',
            description: '',
            trigger_phrases: [],
            steps: [
                { id: 'accountNo', label: 'Customer Account Number', type: 'text', validation: { regex: '^[0-9]{10}$', error: 'Must be 10 digits' } }
            ],
            final_tool: '',
            initial_message: '',
            success_message: '',
            failure_message: ''
        });
        setTriggerTextInput('');
        setIsEditing(true);
    };

    const handleEdit = (w: any) => {
        setSelectedId(w.id);
        setFormData(JSON.parse(JSON.stringify(w)));
        setTriggerTextInput(w.trigger_phrases ? w.trigger_phrases.join(', ') : '');
        setIsEditing(true);
    };

    const handleDelete = async (id: number) => {
        if (!confirm('Are you sure?')) return;
        const token = localStorage.getItem('token');
        await fetch(`http://127.0.0.1:8000/api/admin/workflows/${id}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${token}` }
        });
        fetchWorkflows();
        if (selectedId === id) setIsEditing(false);
    };

    const handleSave = async () => {
        const token = localStorage.getItem('token');
        const method = selectedId ? 'PUT' : 'POST';
        const url = selectedId
            ? `http://127.0.0.1:8000/api/admin/workflows/${selectedId}`
            : `http://127.0.0.1:8000/api/admin/workflows/`;

        // Process triggers from text input if not already updating array
        const triggers = triggerTextInput.split(',').map(t => t.trim()).filter(t => t);

        const payload = {
            ...formData,
            trigger_phrases: triggers
        };

        try {
            const res = await fetch(url, {
                method,
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify(payload)
            });
            if (res.ok) {
                setIsEditing(false);
                fetchWorkflows();
            } else {
                alert('Failed to save');
            }
        } catch (e) {
            alert('Error saving');
        }
    };

    // Step Builder Helpers
    const addStep = () => {
        setFormData({
            ...formData,
            steps: [...formData.steps, { id: '', label: '', type: 'text' }]
        });
    };

    const removeStep = (index: number) => {
        const newSteps = [...formData.steps];
        newSteps.splice(index, 1);
        setFormData({ ...formData, steps: newSteps });
    };

    const updateStep = (index: number, field: string, value: any) => {
        const newSteps = [...formData.steps];
        if (field.startsWith('validation.')) {
            // Handle nested validation object
            const vField = field.split('.')[1];
            newSteps[index].validation = { ...newSteps[index].validation, [vField]: value };
        } else {
            newSteps[index][field] = value;
        }
        setFormData({ ...formData, steps: newSteps });
    };

    // Add check for options field
    const updateOptions = (index: number, value: string) => {
        const newSteps = [...formData.steps];
        // Split by comma for simple options or parse JSON if complex?
        // Store as array of strings
        newSteps[index].options = value.split(',').map(s => s.trim());
        setFormData({ ...formData, steps: newSteps });
    }

    if (isEditing) {
        return (
            <BankAdminLayout>
                <div className="h-full flex flex-col p-6 bg-slate-950">
                    <div className="flex justify-between items-center mb-6">
                        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
                            <Edit className="w-6 h-6 text-blue-400" />
                            {selectedId ? 'Edit Workflow' : 'Create Workflow'}
                        </h1>
                        <div className="flex gap-2">
                            <button onClick={() => setJsonMode(!jsonMode)} className="px-3 py-2 text-slate-400 hover:text-white border border-white/10 rounded-lg text-sm font-bold flex items-center gap-2">
                                <FileJson className="w-4 h-4" /> {jsonMode ? 'Switch to UI Builder' : 'Raw JSON'}
                            </button>
                            <button onClick={() => setIsEditing(false)} className="px-4 py-2 text-slate-400 hover:text-white rounded-lg text-sm font-bold">Cancel</button>
                            <button onClick={handleSave} className="px-6 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm font-bold flex items-center gap-2">
                                <Save className="w-4 h-4" /> Save Workflow
                            </button>
                        </div>
                    </div>

                    <div className="flex-1 overflow-auto max-w-5xl mx-auto w-full space-y-6">

                        {/* Basic Info */}
                        <div className="bg-slate-900 border border-white/10 rounded-xl p-6 space-y-4">
                            <h3 className="text-lg font-bold text-white mb-4 border-b border-white/10 pb-2">Basic Info</h3>
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Workflow Name</label>
                                    <input
                                        className="w-full bg-slate-950 border border-white/10 rounded p-2 text-white font-medium"
                                        value={formData.name}
                                        onChange={e => setFormData({ ...formData, name: e.target.value })}
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Trigger Phrases (comma separated)</label>
                                    <input
                                        className="w-full bg-slate-950 border border-white/10 rounded p-2 text-white"
                                        placeholder="e.g. file complaint, report issue"
                                        value={triggerTextInput}
                                        onChange={e => setTriggerTextInput(e.target.value)}
                                    />
                                </div>
                            </div>
                            <div>
                                <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Description</label>
                                <textarea
                                    className="w-full bg-slate-950 border border-white/10 rounded p-2 text-white h-20"
                                    value={formData.description || ''}
                                    onChange={e => setFormData({ ...formData, description: e.target.value })}
                                />
                            </div>
                            <div>
                                <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Final Tool Name</label>
                                <input
                                    className="w-full bg-slate-950 border border-white/10 rounded p-2 text-blue-400 font-mono"
                                    placeholder="e.g. registerComplaintTool"
                                    value={formData.final_tool || ''}
                                    onChange={e => setFormData({ ...formData, final_tool: e.target.value })}
                                />
                            </div>
                            <div className="col-span-2 grid grid-cols-3 gap-4 border-t border-white/10 pt-4 mt-2">
                                <div>
                                    <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Initial Message</label>
                                    <textarea
                                        className="w-full bg-slate-950 border border-white/10 rounded p-2 text-white h-20 text-xs"
                                        placeholder="Starting workflow..."
                                        value={formData.initial_message || ''}
                                        onChange={e => setFormData({ ...formData, initial_message: e.target.value })}
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Success Message</label>
                                    <textarea
                                        className="w-full bg-slate-950 border border-white/10 rounded p-2 text-white h-20 text-xs"
                                        placeholder="Workflow completed successfully."
                                        value={formData.success_message || ''}
                                        onChange={e => setFormData({ ...formData, success_message: e.target.value })}
                                    />
                                </div>
                                <div>
                                    <label className="block text-xs uppercase text-slate-500 font-bold mb-1">Failure Message</label>
                                    <textarea
                                        className="w-full bg-slate-950 border border-white/10 rounded p-2 text-white h-20 text-xs"
                                        placeholder="Something went wrong."
                                        value={formData.failure_message || ''}
                                        onChange={e => setFormData({ ...formData, failure_message: e.target.value })}
                                    />
                                </div>
                            </div>
                        </div>

                        {/* Steps Builder */}
                        {jsonMode ? (
                            <div className="bg-slate-900 border border-white/10 rounded-xl p-6">
                                <h3 className="text-lg font-bold text-white mb-4">Steps JSON</h3>
                                <textarea
                                    className="w-full h-96 bg-slate-950 border border-white/10 rounded p-4 text-slate-300 font-mono text-xs"
                                    value={JSON.stringify(formData.steps, null, 2)}
                                    onChange={e => {
                                        try {
                                            setFormData({ ...formData, steps: JSON.parse(e.target.value) });
                                        } catch (e) { }
                                    }}
                                />
                            </div>
                        ) : (
                            <div className="bg-slate-900 border border-white/10 rounded-xl p-6">
                                <div className="flex justify-between items-center mb-4 border-b border-white/10 pb-2">
                                    <h3 className="text-lg font-bold text-white">Workflow Steps</h3>
                                    <button onClick={addStep} className="px-3 py-1 bg-blue-600/20 text-blue-400 hover:bg-blue-600 hover:text-white rounded text-xs font-bold transition-all flex items-center gap-1">
                                        <Plus className="w-3 h-3" /> Add Step
                                    </button>
                                </div>

                                <div className="space-y-4">
                                    {formData.steps.map((step: any, idx: number) => (
                                        <div key={idx} className="bg-slate-950 border border-white/10 rounded-lg p-4 flex gap-4 items-start group">
                                            <div className="pt-2 text-slate-600">
                                                <GripVertical className="w-4 h-4" />
                                            </div>
                                            <div className="flex-1 space-y-3">
                                                <div className="grid grid-cols-12 gap-3">
                                                    <div className="col-span-3">
                                                        <label className="block text-[10px] uppercase text-slate-500 font-bold mb-1">ID</label>
                                                        <input
                                                            className="w-full bg-slate-900 border border-white/10 rounded px-2 py-1 text-white text-sm font-mono"
                                                            value={step.id}
                                                            onChange={e => updateStep(idx, 'id', e.target.value)}
                                                            placeholder="stepId"
                                                        />
                                                    </div>
                                                    <div className="col-span-6">
                                                        <label className="block text-[10px] uppercase text-slate-500 font-bold mb-1">Label (Question)</label>
                                                        <input
                                                            className="w-full bg-slate-900 border border-white/10 rounded px-2 py-1 text-white text-sm"
                                                            value={step.label}
                                                            onChange={e => updateStep(idx, 'label', e.target.value)}
                                                            placeholder="What is your..."
                                                        />
                                                    </div>
                                                    <div className="col-span-3">
                                                        <label className="block text-[10px] uppercase text-slate-500 font-bold mb-1">Type</label>
                                                        <select
                                                            className="w-full bg-slate-900 border border-white/10 rounded px-2 py-1 text-white text-sm"
                                                            value={step.type}
                                                            onChange={e => updateStep(idx, 'type', e.target.value)}
                                                        >
                                                            <option value="text">Text</option>
                                                            <option value="dropdown">Dropdown</option>
                                                            <option value="textarea">Text Area</option>
                                                            <option value="otpStep">OTP Step</option>
                                                            <option value="date">Date</option>
                                                        </select>
                                                    </div>
                                                </div>

                                                {/* Advanced Options per Type */}
                                                <div className="p-3 bg-slate-900/50 rounded border border-white/5 grid grid-cols-2 gap-4">
                                                    <div>
                                                        <label className="block text-[10px] uppercase text-slate-500 font-bold mb-1">Validation Regex</label>
                                                        <input
                                                            className="w-full bg-slate-900 border border-white/10 rounded px-2 py-1 text-slate-400 text-xs font-mono"
                                                            value={step.validation?.regex || ''}
                                                            onChange={e => updateStep(idx, 'validation.regex', e.target.value)}
                                                            placeholder="^[0-9]{10}$"
                                                        />
                                                    </div>
                                                    <div>
                                                        <label className="block text-[10px] uppercase text-slate-500 font-bold mb-1">Error Message</label>
                                                        <input
                                                            className="w-full bg-slate-900 border border-white/10 rounded px-2 py-1 text-slate-400 text-xs"
                                                            value={step.validation?.error || ''}
                                                            onChange={e => updateStep(idx, 'validation.error', e.target.value)}
                                                            placeholder="Invalid input"
                                                        />
                                                    </div>
                                                    {step.type === 'dropdown' && (
                                                        <div className="col-span-2">
                                                            <label className="block text-[10px] uppercase text-slate-500 font-bold mb-1">Options (comma separated)</label>
                                                            <input
                                                                className="w-full bg-slate-900 border border-white/10 rounded px-2 py-1 text-slate-400 text-xs"
                                                                value={step.options ? step.options.join(', ') : ''}
                                                                onChange={e => updateOptions(idx, e.target.value)}
                                                                placeholder="Option 1, Option 2, ..."
                                                            />
                                                        </div>
                                                    )}
                                                </div>
                                            </div>
                                            <button onClick={() => removeStep(idx)} className="text-slate-600 hover:text-red-400 p-1">
                                                <Trash2 className="w-4 h-4" />
                                            </button>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}

                    </div>
                </div>
            </BankAdminLayout>
        );
    }

    return (
        <BankAdminLayout>
            <div className="min-h-screen bg-slate-950 p-6">
                <div className="flex justify-between items-center mb-8">
                    <div>
                        <h1 className="text-2xl font-bold text-white mb-1">Workflow Management</h1>
                        <p className="text-slate-400 text-sm">Define dynamic banking flows and scenarios.</p>
                    </div>
                    <button
                        onClick={handleCreateNew}
                        className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-lg flex items-center gap-2 shadow-lg shadow-blue-900/20"
                    >
                        <Plus className="w-5 h-5" />
                        Create Workflow
                    </button>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {workflows.map(workflow => (
                        <div key={workflow.id} className="bg-slate-900 border border-white/10 rounded-xl p-5 hover:border-blue-500/50 transition-all flex flex-col group">
                            <div className="flex justify-between items-start mb-4">
                                <div className="p-3 bg-blue-500/10 rounded-lg">
                                    <List className="w-6 h-6 text-blue-400" />
                                </div>
                                <div className="flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                                    <button onClick={() => handleEdit(workflow)} className="p-2 hover:bg-white/10 rounded-lg text-slate-400 hover:text-white">
                                        <Edit className="w-4 h-4" />
                                    </button>
                                    <button onClick={() => handleDelete(workflow.id)} className="p-2 hover:bg-red-500/10 rounded-lg text-slate-400 hover:text-red-400">
                                        <Trash2 className="w-4 h-4" />
                                    </button>
                                </div>
                            </div>

                            <h3 className="text-lg font-bold text-white mb-2">{workflow.name}</h3>
                            <p className="text-sm text-slate-400 mb-4 line-clamp-2">{workflow.description || 'No description provided.'}</p>

                            <div className="mt-auto pt-4 border-t border-white/5 flex flex-wrap gap-2">
                                {workflow.trigger_phrases && workflow.trigger_phrases.map((t: string, i: number) => (
                                    <span key={i} className="px-2 py-1 bg-slate-800 rounded text-[10px] text-slate-300 uppercase font-bold tracking-wider">
                                        {t}
                                    </span>
                                ))}
                            </div>

                            <div className="mt-4 flex items-center justify-between text-xs text-slate-500">
                                <span>{workflow.steps?.length || 0} Steps</span>
                                <span className="font-mono text-blue-400/70">{workflow.final_tool}</span>
                            </div>
                        </div>
                    ))}

                    {workflows.length === 0 && !loading && (
                        <div className="col-span-full py-12 flex flex-col items-center justify-center text-slate-500 border border-white/5 bg-slate-900/30 rounded-xl border-dashed">
                            <List className="w-12 h-12 mb-4 opacity-20" />
                            <p>No workflows defined yet.</p>
                        </div>
                    )}
                </div>
            </div>
        </BankAdminLayout>
    );
}

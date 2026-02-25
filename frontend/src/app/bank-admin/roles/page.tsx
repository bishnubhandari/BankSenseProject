'use client';

import { useState, useEffect } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import ProtectedRoute from '@/components/ProtectedRoute';
import { Plus, Edit, Trash2, Shield, Check } from 'lucide-react';

interface Permission {
    id: number;
    name: string;
    description: string;
}

interface Role {
    id: number;
    name: string;
    description: string;
    permissions: Permission[];
}

export default function RoleManagementPage() {
    const [roles, setRoles] = useState<Role[]>([]);
    const [allPermissions, setAllPermissions] = useState<Permission[]>([]);
    const [loading, setLoading] = useState(true);
    const [showForm, setShowForm] = useState(false);
    const [editingRole, setEditingRole] = useState<Role | null>(null);
    const [formData, setFormData] = useState({
        name: '',
        description: '',
        permission_ids: [] as number[]
    });

    useEffect(() => {
        fetchData();
    }, []);

    const fetchData = async () => {
        try {
            const token = localStorage.getItem('token');
            const headers = { 'Authorization': `Bearer ${token}` };

            const [rolesRes, permsRes] = await Promise.all([
                fetch('http://127.0.0.1:8000/api/admin/roles', { headers }),
                fetch('http://127.0.0.1:8000/api/admin/permissions', { headers })
            ]);

            if (rolesRes.ok && permsRes.ok) {
                setRoles(await rolesRes.json());
                setAllPermissions(await permsRes.json());
            }
        } catch (error) {
            console.error(error);
        } finally {
            setLoading(false);
        }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            const token = localStorage.getItem('token');
            const headers = {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            };

            const payload = {
                name: formData.name,
                description: formData.description,
                permission_ids: formData.permission_ids
            };

            if (editingRole) {
                const res = await fetch(`http://127.0.0.1:8000/api/admin/roles/${editingRole.id}`, {
                    method: 'PUT',
                    headers,
                    body: JSON.stringify(payload)
                });
                if (!res.ok) throw new Error('Failed');
            } else {
                const res = await fetch('http://127.0.0.1:8000/api/admin/roles', {
                    method: 'POST',
                    headers,
                    body: JSON.stringify(payload)
                });
                if (!res.ok) throw new Error('Failed');
            }

            setShowForm(false);
            setEditingRole(null);
            setFormData({ name: '', description: '', permission_ids: [] });
            fetchData();
        } catch (error) {
            console.error(error);
            alert('Operation failed');
        }
    };

    const handleDeleteRole = async (roleId: number) => {
        if (!confirm('Are you sure you want to delete this role?')) return;
        try {
            const token = localStorage.getItem('token');
            const res = await fetch(`http://127.0.0.1:8000/api/admin/roles/${roleId}`, {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (res.ok) fetchData();
            else alert('Failed to delete role');
        } catch (error) {
            console.error(error);
        }
    };

    const togglePermission = (permId: number) => {
        setFormData(prev => {
            if (prev.permission_ids.includes(permId)) {
                return { ...prev, permission_ids: prev.permission_ids.filter(id => id !== permId) };
            } else {
                return { ...prev, permission_ids: [...prev.permission_ids, permId] };
            }
        });
    };

    return (
        <ProtectedRoute requireAdmin={true}>
            <BankAdminLayout>
                <div className="p-8">
                    <div className="flex justify-between items-center mb-8">
                        <div>
                            <h1 className="text-3xl font-bold text-white mb-2">Role Management</h1>
                            <p className="text-slate-400">Configure access levels and permissions</p>
                        </div>
                        <button
                            onClick={() => {
                                setShowForm(true);
                                setEditingRole(null);
                                setFormData({ name: '', description: '', permission_ids: [] });
                            }}
                            className="bg-purple-600 hover:bg-purple-700 text-white px-4 py-2 rounded-lg flex items-center gap-2"
                        >
                            <Plus className="w-5 h-5" />
                            Create Role
                        </button>
                    </div>

                    {showForm && (
                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-8">
                            <h2 className="text-xl font-bold text-white mb-4">{editingRole ? 'Edit Role' : 'New Role'}</h2>
                            <form onSubmit={handleSubmit} className="space-y-4">
                                <div className="grid grid-cols-2 gap-4">
                                    <div>
                                        <label className="block text-sm font-medium text-slate-300 mb-1">Role Name</label>
                                        <input
                                            type="text"
                                            value={formData.name}
                                            onChange={e => setFormData({ ...formData, name: e.target.value })}
                                            className="w-full bg-slate-800 border-white/10 rounded-lg px-4 py-2 text-white"
                                            required
                                        />
                                    </div>
                                    <div>
                                        <label className="block text-sm font-medium text-slate-300 mb-1">Description</label>
                                        <input
                                            type="text"
                                            value={formData.description}
                                            onChange={e => setFormData({ ...formData, description: e.target.value })}
                                            className="w-full bg-slate-800 border-white/10 rounded-lg px-4 py-2 text-white"
                                        />
                                    </div>
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-3">Permissions</label>
                                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                                        {allPermissions.map(perm => (
                                            <div
                                                key={perm.id}
                                                onClick={() => togglePermission(perm.id)}
                                                className={`p-3 rounded-lg border cursor-pointer transition-colors flex items-start gap-3
                                                    ${formData.permission_ids.includes(perm.id)
                                                        ? 'bg-blue-600/20 border-blue-500/50'
                                                        : 'bg-slate-800/50 border-white/5 hover:border-white/20'
                                                    }
                                                `}
                                            >
                                                <div className={`mt-0.5 w-4 h-4 rounded border flex items-center justify-center flex-shrink-0
                                                    ${formData.permission_ids.includes(perm.id) ? 'bg-blue-500 border-blue-500' : 'border-slate-500'}
                                                `}>
                                                    {formData.permission_ids.includes(perm.id) && <Check className="w-3 h-3 text-white" />}
                                                </div>
                                                <div>
                                                    <p className="text-sm font-medium text-white">{perm.name}</p>
                                                    <p className="text-xs text-slate-400">{perm.description}</p>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </div>

                                <div className="flex gap-2 pt-4">
                                    <button type="submit" className="bg-purple-600 text-white px-4 py-2 rounded-lg">Save Role</button>
                                    <button
                                        type="button"
                                        onClick={() => setShowForm(false)}
                                        className="bg-slate-700 text-white px-4 py-2 rounded-lg"
                                    >
                                        Cancel
                                    </button>
                                </div>
                            </form>
                        </div>
                    )}

                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {roles.map(role => (
                            <div key={role.id} className="bg-slate-900/50 border border-white/10 rounded-xl p-6 hover:bg-slate-900 transition-colors">
                                <div className="flex justify-between items-start mb-4">
                                    <div className="flex items-center gap-3">
                                        <div className="w-10 h-10 rounded-lg bg-purple-500/20 flex items-center justify-center">
                                            <Shield className="w-5 h-5 text-purple-400" />
                                        </div>
                                        <div>
                                            <h3 className="font-bold text-white text-lg">{role.name}</h3>
                                            <p className="text-sm text-slate-400">{role.description}</p>
                                        </div>
                                    </div>
                                    <div className="flex gap-2">
                                        <button
                                            onClick={() => {
                                                setEditingRole(role);
                                                setFormData({
                                                    name: role.name,
                                                    description: role.description,
                                                    permission_ids: role.permissions.map(p => p.id)
                                                });
                                                setShowForm(true);
                                                window.scrollTo({ top: 0, behavior: 'smooth' });
                                            }}
                                            className="p-2 text-blue-400 hover:bg-blue-500/10 rounded"
                                        >
                                            <Edit className="w-4 h-4" />
                                        </button>
                                        {/* Prevent deleting critical roles */}
                                        {role.name !== 'Super Admin' && role.name !== 'Bank Admin' && (
                                            <button
                                                onClick={() => handleDeleteRole(role.id)}
                                                className="p-2 text-red-400 hover:bg-red-500/10 rounded"
                                            >
                                                <Trash2 className="w-4 h-4" />
                                            </button>
                                        )}
                                    </div>
                                </div>
                                <div className="border-t border-white/10 pt-4">
                                    <h4 className="text-xs font-semibold text-slate-500 uppercase mb-2">Permissions ({role.permissions.length})</h4>
                                    <div className="flex flex-wrap gap-2">
                                        {role.permissions.slice(0, 5).map(p => (
                                            <span key={p.id} className="text-xs bg-slate-800 text-slate-300 px-2 py-1 rounded">
                                                {p.name}
                                            </span>
                                        ))}
                                        {role.permissions.length > 5 && (
                                            <span className="text-xs bg-slate-800 text-slate-400 px-2 py-1 rounded">
                                                +{role.permissions.length - 5} more
                                            </span>
                                        )}
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </BankAdminLayout>
        </ProtectedRoute>
    );
}

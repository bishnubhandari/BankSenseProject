'use client';

import { useState, useEffect } from 'react';
import BankAdminLayout from '@/components/BankAdminLayout';
import ProtectedRoute from '@/components/ProtectedRoute';
import { Plus, Edit, Trash2, User as UserIcon, Shield, Check } from 'lucide-react';

interface User {
    id: number;
    email: string;
    is_active: boolean;
    is_deleted?: boolean;
    role: string;
    role_model?: {
        id: number;
        name: string;
    };
    full_name?: string;
    bank_id?: number;
    bank_details?: {
        id: number;
        name: string;
    };
}

interface Role {
    id: number;
    name: string;
}

interface Bank {
    id: number;
    name: string;
}

export default function UserManagementPage() {
    const [users, setUsers] = useState<User[]>([]);
    const [roles, setRoles] = useState<Role[]>([]);
    const [banks, setBanks] = useState<Bank[]>([]);
    const [loading, setLoading] = useState(true);
    const [showForm, setShowForm] = useState(false);
    const [editingUser, setEditingUser] = useState<User | null>(null);
    const [formData, setFormData] = useState({
        email: '',
        password: '',
        role_id: '',
        bank_id: '',
        is_active: true
    });

    const [showDeleted, setShowDeleted] = useState(false);

    useEffect(() => {
        fetchData();
    }, [showDeleted]);

    const fetchData = async () => {
        try {
            const token = localStorage.getItem('token');
            const headers = { 'Authorization': `Bearer ${token}` };

            const [usersRes, rolesRes, banksRes] = await Promise.all([
                fetch(`http://127.0.0.1:8000/api/admin/users?show_deleted=${showDeleted}`, { headers }),
                fetch('http://127.0.0.1:8000/api/admin/roles', { headers }),
                fetch('http://127.0.0.1:8000/api/auth/my-banks', { headers })
            ]);

            if (usersRes.ok && rolesRes.ok && banksRes.ok) {
                setUsers(await usersRes.json());
                setRoles(await rolesRes.json());
                setBanks(await banksRes.json());
            }
        } catch (error) {
            console.error('Error fetching data:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleRestore = async (userId: number) => {
        if (!confirm('Are you sure you want to restore this user?')) return;
        try {
            const token = localStorage.getItem('token');
            const res = await fetch(`http://127.0.0.1:8000/api/admin/users/${userId}/restore`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (res.ok) fetchData();
        } catch (error) {
            console.error(error);
        }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();

        const action = editingUser ? 'Update' : 'Create';
        if (!confirm(`Are you sure you want to ${action} this user?`)) return;

        try {
            const token = localStorage.getItem('token');
            const headers = {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            };

            const payload: any = {
                email: formData.email,
                role_id: parseInt(formData.role_id),
                is_active: formData.is_active,
                bank_id: formData.bank_id ? parseInt(formData.bank_id) : null
            };

            if (formData.password) {
                payload.password = formData.password;
            }

            if (editingUser) {
                // Update
                const res = await fetch(`http://127.0.0.1:8000/api/admin/users/${editingUser.id}`, {
                    method: 'PUT',
                    headers,
                    body: JSON.stringify(payload)
                });
                if (!res.ok) throw new Error('Failed to update');
            } else {
                // Create
                const res = await fetch('http://127.0.0.1:8000/api/admin/users', {
                    method: 'POST',
                    headers,
                    body: JSON.stringify(payload)
                });
                const resData = await res.json();
                if (!res.ok) throw new Error(resData.detail || 'Failed to create');
            }

            setShowForm(false);
            setEditingUser(null);
            setFormData({ email: '', password: '', role_id: '', bank_id: '', is_active: true });
            fetchData();
        } catch (error) {
            console.error(error);
            alert('Operation failed');
        }
    };

    const handleDelete = async (userId: number) => {
        if (!confirm('Are you sure?')) return;
        try {
            const token = localStorage.getItem('token');
            await fetch(`http://127.0.0.1:8000/api/admin/users/${userId}`, {
                method: 'DELETE',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            fetchData();
        } catch (error) {
            console.error(error);
        }
    };

    // Helper to check if role is Bank Admin
    const isBankAdminRole = (roleId: string) => {
        const role = roles.find(r => r.id === parseInt(roleId));
        return role?.name === 'Bank Admin';
    };

    return (
        <ProtectedRoute requireAdmin={true}>
            <BankAdminLayout>
                <div className="p-8">
                    <div className="flex justify-between items-center mb-8">
                        <div>
                            <h1 className="text-3xl font-bold text-white mb-2">User Management</h1>
                            <p className="text-slate-400">Manage system users and their roles</p>
                        </div>
                        <div className="flex gap-4 items-center">
                            <label className="flex items-center gap-2 text-slate-300 cursor-pointer">
                                <input
                                    type="checkbox"
                                    checked={showDeleted}
                                    onChange={e => setShowDeleted(e.target.checked)}
                                    className="rounded bg-slate-800 border-white/10"
                                />
                                Show Deleted
                            </label>
                            <button
                                onClick={() => {
                                    setShowForm(true);
                                    setEditingUser(null);
                                    setFormData({ email: '', password: '', role_id: '', bank_id: '', is_active: true });
                                }}
                                className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg flex items-center gap-2"
                            >
                                <Plus className="w-5 h-5" />
                                Add User
                            </button>
                        </div>
                    </div>

                    {showForm && (
                        <div className="bg-slate-900/50 border border-white/10 rounded-xl p-6 mb-8">
                            <h2 className="text-xl font-bold text-white mb-4">{editingUser ? 'Edit User' : 'New User'}</h2>
                            <form onSubmit={handleSubmit} className="space-y-4 max-w-lg">
                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-1">Email</label>
                                    <input
                                        type="email"
                                        value={formData.email}
                                        onChange={e => setFormData({ ...formData, email: e.target.value })}
                                        className="w-full bg-slate-800 border-white/10 rounded-lg px-4 py-2 text-white"
                                        required
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-1">
                                        Password {editingUser && '(Leave blank to keep current)'}
                                    </label>
                                    <input
                                        type="password"
                                        value={formData.password}
                                        onChange={e => setFormData({ ...formData, password: e.target.value })}
                                        className="w-full bg-slate-800 border-white/10 rounded-lg px-4 py-2 text-white"
                                        required={!editingUser}
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-1">Role</label>
                                    <select
                                        value={formData.role_id}
                                        onChange={e => setFormData({ ...formData, role_id: e.target.value })}
                                        className="w-full bg-slate-800 border-white/10 rounded-lg px-4 py-2 text-white"
                                        required
                                    >
                                        <option value="">Select Role</option>
                                        {roles.map(role => (
                                            <option key={role.id} value={role.id}>{role.name}</option>
                                        ))}
                                    </select>
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-slate-300 mb-1">
                                        Assign Bank <span className="text-slate-500 text-xs font-normal">(Optional for Global Roles)</span>
                                    </label>
                                    <select
                                        value={formData.bank_id}
                                        onChange={e => setFormData({ ...formData, bank_id: e.target.value })}
                                        className="w-full bg-slate-800 border-white/10 rounded-lg px-4 py-2 text-white"
                                    >
                                        <option value="">Global / System User</option>
                                        {banks.map(bank => (
                                            <option key={bank.id} value={bank.id}>{bank.name}</option>
                                        ))}
                                    </select>
                                </div>

                                <div className="flex items-center gap-2">
                                    <input
                                        type="checkbox"
                                        checked={formData.is_active}
                                        onChange={e => setFormData({ ...formData, is_active: e.target.checked })}
                                        className="rounded bg-slate-800 border-white/10"
                                    />
                                    <label className="text-sm font-medium text-slate-300">Active</label>
                                </div>
                                <div className="flex gap-2 pt-2">
                                    <button type="submit" className="bg-blue-600 text-white px-4 py-2 rounded-lg">Save</button>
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

                    <div className="bg-slate-900/50 border border-white/10 rounded-xl overflow-hidden">
                        <table className="w-full">
                            <thead className="bg-slate-800/50 text-left text-xs uppercase text-slate-400">
                                <tr>
                                    <th className="px-6 py-4">User</th>
                                    <th className="px-6 py-4">Role</th>
                                    <th className="px-6 py-4">Assigned Bank</th>
                                    <th className="px-6 py-4">Status</th>
                                    <th className="px-6 py-4 text-right">Actions</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-white/10 text-sm">
                                {users.map(user => (
                                    <tr key={user.id} className="hover:bg-white/5">
                                        <td className="px-6 py-4 text-white">
                                            <div className="flex items-center gap-3">
                                                <div className="w-8 h-8 rounded-full bg-blue-500/20 flex items-center justify-center">
                                                    <UserIcon className="w-4 h-4 text-blue-400" />
                                                </div>
                                                <div>
                                                    <div className="font-medium">{user.email}</div>
                                                    {user.full_name && <div className="text-xs text-slate-400">{user.full_name}</div>}
                                                </div>
                                            </div>
                                        </td>
                                        <td className="px-6 py-4 text-slate-300">
                                            <div className="flex items-center gap-2">
                                                <Shield className="w-3 h-3 text-purple-400" />
                                                {user.role_model?.name || user.role}
                                            </div>
                                        </td>
                                        <td className="px-6 py-4 text-slate-300">
                                            {/* Show assigned bank (Tenant) */}
                                            {user.bank_details ? (
                                                <div className="flex items-center gap-2">
                                                    <span className="w-2 h-2 rounded-full bg-green-400"></span>
                                                    {user.bank_details.name}
                                                </div>
                                            ) : (
                                                <span className="text-slate-500 text-xs italic">Global / System</span>
                                            )}
                                        </td>
                                        <td className="px-6 py-4">
                                            {user.is_deleted ? (
                                                <span className="px-2 py-1 rounded-full text-xs bg-red-500/20 text-red-400">
                                                    Deleted
                                                </span>
                                            ) : (
                                                <span className={`px-2 py-1 rounded-full text-xs ${user.is_active ? 'bg-green-500/20 text-green-400' : 'bg-yellow-500/20 text-yellow-400'}`}>
                                                    {user.is_active ? 'Active' : 'Inactive'}
                                                </span>
                                            )}
                                        </td>
                                        <td className="px-6 py-4 text-right space-x-2">
                                            {user.is_deleted ? (
                                                <button
                                                    onClick={() => handleRestore(user.id)}
                                                    className="text-green-400 hover:text-green-300 flex items-center gap-1 justify-end ml-auto"
                                                >
                                                    <Check className="w-4 h-4" /> Restore
                                                </button>
                                            ) : (
                                                <>
                                                    <button
                                                        onClick={() => {
                                                            setEditingUser(user);
                                                            setFormData({
                                                                email: user.email,
                                                                password: '',
                                                                role_id: user.role_model?.id?.toString() || '',
                                                                bank_id: user.bank_details?.id?.toString() || user.bank_id?.toString() || '',
                                                                is_active: user.is_active
                                                            });
                                                            setShowForm(true);
                                                        }}
                                                        className="text-blue-400 hover:text-blue-300"
                                                    >
                                                        <Edit className="w-4 h-4" />
                                                    </button>
                                                    <button
                                                        onClick={() => handleDelete(user.id)}
                                                        className="text-red-400 hover:text-red-300"
                                                    >
                                                        <Trash2 className="w-4 h-4" />
                                                    </button>
                                                </>
                                            )}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>
            </BankAdminLayout>
        </ProtectedRoute>
    );
}

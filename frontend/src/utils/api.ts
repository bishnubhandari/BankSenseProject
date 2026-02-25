import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

export const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Bank API
export const bankAPI = {
    getAll: () => api.get('/api/banks'),
    getAllAdmin: () => api.get('/api/admin/banks'),
    getBySlug: (slug: string) => api.get(`/api/banks/${slug}`),
    create: (data: any) => api.post('/api/admin/banks', data),
    update: (id: number, data: any) => api.put(`/api/admin/banks/${id}`, data),
    delete: (id: number) => api.delete(`/api/admin/banks/${id}`),
    uploadLogo: (id: number, file: File) => {
        const formData = new FormData();
        formData.append('file', file);
        return api.post(`/api/admin/banks/${id}/upload-logo`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' },
        });
    },
    getById: (id: number) => api.get(`/api/admin/banks/${id}`),
};

export const documentAPI = {
    getAll: (bankId: number) => api.get(`/api/admin/banks/${bankId}/documents`),
    upload: (bankId: number, file: File) => {
        const formData = new FormData();
        formData.append('file', file);
        return api.post(`/api/admin/banks/${bankId}/upload`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' },
        });
    },
};

// Chat API
export const chatAPI = {
    chatWithBank: (bankSlug: string, data: any) =>
        api.post(`/api/chat/bank/${bankSlug}`, data),
    compareChat: (data: any) => api.post('/api/chat/compare', data),
    clearSession: (sessionId: string) =>
        api.delete(`/api/chat/session/${sessionId}`),
};

// Scraping API
export const scrapingAPI = {
    triggerScraping: (bankId: number) =>
        api.post(`/api/scraping/admin/scrape/${bankId}`),
    getJobs: (limit = 50) => api.get(`/api/scraping/admin/jobs?limit=${limit}`),
    getJob: (jobId: number) => api.get(`/api/scraping/admin/jobs/${jobId}`),
    getContent: (bankId: number, limit = 50) =>
        api.get(`/api/scraping/admin/content/${bankId}?limit=${limit}`),
    deleteContent: (bankId: number) =>
        api.delete(`/api/scraping/admin/content/${bankId}`),
};

export default api;

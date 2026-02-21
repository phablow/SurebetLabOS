/**
 * API Client - HTTP requests com JWT
 */
class APIClient {
    constructor(baseUrl = '/api') {
        this.baseUrl = baseUrl;
    }

    /**
     * Fazer request HTTP com JWT token
     */
    async request(endpoint, options = {}) {
        const token = auth.getToken();
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };

        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const response = await fetch(`${this.baseUrl}${endpoint}`, {
            ...options,
            headers
        });

        const data = await response.json();

        // Se response não tem 'data', é um array direto
        if (Array.isArray(data)) {
            return data;
        }

        // Se response tem wrapper, extrai 'data'
        if (data.data !== undefined) {
            return data.data;
        }

        // Se response tem erro
        if (data.error) {
            throw new Error(data.error);
        }

        return data;
    }

    /**
     * GET request
     */
    async get(endpoint, params = {}) {
        const query = new URLSearchParams(params).toString();
        const url = query ? `${endpoint}?${query}` : endpoint;
        return this.request(url, { method: 'GET' });
    }

    /**
     * POST request
     */
    async post(endpoint, body = {}) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(body)
        });
    }

    /**
     * PUT request
     */
    async put(endpoint, body = {}) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(body)
        });
    }

    /**
     * DELETE request
     */
    async delete(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    }

    // ========== AUTH ==========
    async login(username, password) {
        return this.post('/auth/login', { username, password });
    }

    // ========== BETS ==========
    async listBets(params = {}) {
        return this.get('/bets', params);
    }

    async createBet(data) {
        return this.post('/bets', data);
    }

    async getBet(betId) {
        return this.get(`/bets/${betId}`);
    }

    async updateBet(betId, data) {
        return this.put(`/bets/${betId}`, data);
    }

    async deleteBet(betId) {
        return this.delete(`/bets/${betId}`);
    }

    async markBetWon(betId) {
        return this.post(`/bets/${betId}/won`);
    }

    async markBetLost(betId) {
        return this.post(`/bets/${betId}/lost`);
    }

    async markBetVoid(betId) {
        return this.post(`/bets/${betId}/void`);
    }

    async markBetMisprice(betId) {
        return this.post(`/bets/${betId}/misprice`);
    }

    // ========== MODELS ==========
    async listModels(userId, params = {}) {
        return this.get(`/models/user/${userId}`, params);
    }

    async getModel(modelId) {
        return this.get(`/models/${modelId}`);
    }

    async getBestModel(userId) {
        return this.get(`/models/user/${userId}/best`);
    }

    async getModelRanking(userId) {
        return this.get(`/models/user/${userId}/ranking`);
    }

    async compareModels(model1Id, model2Id) {
        return this.post('/models/compare', {
            model_1_id: model1Id,
            model_2_id: model2Id
        });
    }

    async getModelHistory(userId) {
        return this.get(`/models/user/${userId}/history`);
    }

    // ========== STATISTICS ==========
    async getStatistics(userId) {
        return this.get(`/users/${userId}/statistics`);
    }

    async recordBetResult(userId, result) {
        return this.post(`/users/${userId}/statistics`, result);
    }
}

// Instância global
const api = new APIClient();

/**
 * Authentication Manager - JWT tokens
 */
class AuthManager {
    constructor() {
        this.tokenKey = 'surebet_token';
        this.userIdKey = 'surebet_user_id';
        this.usernameKey = 'surebet_username';
    }

    /**
     * Fazer login
     */
    async login(username, password) {
        try {
            const response = await api.login(username, password);
            
            // Salvar token e user info
            this.setToken(response.access_token);
            this.setUserId(response.user_id);
            this.setUsername(username);
            
            return response;
        } catch (error) {
            console.error('Login error:', error);
            throw error;
        }
    }

    /**
     * Fazer logout
     */
    logout() {
        localStorage.removeItem(this.tokenKey);
        localStorage.removeItem(this.userIdKey);
        localStorage.removeItem(this.usernameKey);
        window.location.reload();
    }

    /**
     * Verificar se está autenticado
     */
    isAuthenticated() {
        return !!this.getToken();
    }

    // ========== TOKEN METHODS ==========
    setToken(token) {
        localStorage.setItem(this.tokenKey, token);
    }

    getToken() {
        return localStorage.getItem(this.tokenKey);
    }

    setUserId(userId) {
        localStorage.setItem(this.userIdKey, userId);
    }

    getUserId() {
        return localStorage.getItem(this.userIdKey);
    }

    setUsername(username) {
        localStorage.setItem(this.usernameKey, username);
    }

    getUsername() {
        return localStorage.getItem(this.usernameKey);
    }

    /**
     * Decodificar token JWT (sem verificação)
     */
    decodeToken(token) {
        const base64Url = token.split('.')[1];
        const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
        const jsonPayload = decodeURIComponent(
            atob(base64)
                .split('')
                .map(c => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
                .join('')
        );
        return JSON.parse(jsonPayload);
    }
}

// Instância global
const auth = new AuthManager();

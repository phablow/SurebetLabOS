/**
 * Main Application Logic
 */
const app = {
    currentPage: 'login',
    charts: {},

    /**
     * Inicializar app
     */
    async init() {
        console.log('🚀 Inicializando SurebetLab...');

        // Verificar autenticação
        if (!auth.isAuthenticated()) {
            this.showPage('loginPage');
            this.setupLoginForm();
            return;
        }

        // Mostrar dashboard
        this.navigate('dashboard');
        this.updateUserDisplay();
        await this.loadDashboard();
    },

    /**
     * Navegar entre páginas
     */
    navigate(page) {
        console.log('📄 Navegando para:', page);
        
        // Esconder todas as páginas
        document.querySelectorAll('.page-container').forEach(el => {
            el.classList.add('d-none');
        });

        // Mostrar página solicitada
        const pageId = page === 'dashboard' ? 'dashboardPage' : 
                      page === 'bets' ? 'betsPage' : 
                      page === 'models' ? 'modelsPage' : 
                      page === 'stats' ? 'statsPage' : 
                      page === 'profile' ? 'profilePage' : null;

        if (pageId) {
            document.getElementById(pageId).classList.remove('d-none');
            this.currentPage = page;

            // Carregar dados da página
            if (page === 'dashboard') {
                this.loadDashboard();
            } else if (page === 'bets') {
                pages.bets.loadBets();
            } else if (page === 'models') {
                pages.models.loadModels();
            } else if (page === 'stats') {
                pages.stats.loadStats();
            }
        }
    },

    /**
     * Mostrar página específica
     */
    showPage(pageId) {
        document.querySelectorAll('.page-container').forEach(el => {
            el.classList.add('d-none');
        });
        document.getElementById(pageId).classList.remove('d-none');
    },

    /**
     * Setup form de login
     */
    setupLoginForm() {
        document.getElementById('loginForm').addEventListener('submit', async (e) => {
            e.preventDefault();

            const username = document.getElementById('username').value;
            const password = document.getElementById('password').value;

            try {
                const button = e.target.querySelector('button');
                button.disabled = true;
                button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Entrando...';

                await auth.login(username, password);
                
                // Recarregar app
                window.location.reload();
            } catch (error) {
                alert('❌ Erro ao fazer login: ' + error.message);
                e.target.querySelector('button').disabled = false;
                e.target.querySelector('button').innerHTML = '<i class="fas fa-sign-in-alt"></i> Entrar';
            }
        });
    },

    /**
     * Fazer logout
     */
    logout() {
        if (confirm('Tem certeza que deseja sair?')) {
            auth.logout();
        }
    },

    /**
     * Atualizar nome do usuário na navbar
     */
    updateUserDisplay() {
        const username = auth.getUsername();
        document.getElementById('userDisplayName').textContent = username || 'Usuário';
    },

    /**
     * Carregar dashboard
     */
    async loadDashboard() {
        try {
            const userId = auth.getUserId();
            const stats = await api.getStatistics(userId);
            
            // Atualizar stats cards
            document.getElementById('totalBets').textContent = stats.total_bets || 0;
            document.getElementById('wonBets').textContent = stats.won_bets || 0;
            document.getElementById('winRate').textContent = (stats.win_rate || 0).toFixed(2) + '%';
            document.getElementById('roi').textContent = (stats.roi || 0).toFixed(2) + '%';

            // Carregar apostas recentes
            await this.loadRecentBets();
            
            // Atualizar charts
            this.updateCharts(stats);
        } catch (error) {
            console.error('❌ Erro ao carregar dashboard:', error);
        }
    },

    /**
     * Carregar apostas recentes
     */
    async loadRecentBets() {
        try {
            const bets = await api.listBets({ limit: 5 });
            
            if (!Array.isArray(bets) || bets.length === 0) {
                document.getElementById('recentBetsTable').innerHTML = 
                    '<p class="text-muted text-center py-4">Nenhuma aposta registrada</p>';
                return;
            }

            let html = `
                <table class="table table-hover mb-0">
                    <thead class="table-light">
                        <tr>
                            <th>Esporte</th>
                            <th>Stake</th>
                            <th>Odds</th>
                            <th>Status</th>
                            <th>Data</th>
                        </tr>
                    </thead>
                    <tbody>
            `;

            bets.forEach(bet => {
                const status = this.getStatusBadge(bet.status);
                const date = new Date(bet.created_at).toLocaleDateString('pt-BR');
                html += `
                    <tr>
                        <td>${bet.sport}</td>
                        <td>R$ ${(bet.stake || 0).toFixed(2)}</td>
                        <td>${(bet.odds || 0).toFixed(2)}</td>
                        <td>${status}</td>
                        <td>${date}</td>
                    </tr>
                `;
            });

            html += '</tbody></table>';
            document.getElementById('recentBetsTable').innerHTML = html;
        } catch (error) {
            console.error('❌ Erro ao carregar apostas recentes:', error);
        }
    },

    /**
     * Gerar badge de status
     */
    getStatusBadge(status) {
        const badges = {
            'pending': '<span class="badge bg-warning">Pendente</span>',
            'won': '<span class="badge bg-success">Vencida</span>',
            'lost': '<span class="badge bg-danger">Perdida</span>',
            'void': '<span class="badge bg-secondary">Anulada</span>',
            'misprice': '<span class="badge bg-info">Preço Errado</span>'
        };
        return badges[status] || '<span class="badge bg-secondary">Desconhecido</span>';
    },

    /**
     * Atualizar gráficos do dashboard
     */
    updateCharts(stats) {
        this.createPerformanceChart(stats);
        this.createStatusChart(stats);
    },

    /**
     * Criar gráfico de performance
     */
    createPerformanceChart(stats) {
        const ctx = document.getElementById('performanceChart');
        if (!ctx) return;

        // Destruir gráfico anterior se existir
        if (this.charts.performance) {
            this.charts.performance.destroy();
        }

        this.charts.performance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun'],
                datasets: [{
                    label: 'ROI (%)',
                    data: [5, 8, 12, 15, 18, 20],
                    borderColor: '#007bff',
                    backgroundColor: 'rgba(0, 123, 255, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { display: true }
                },
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });
    },

    /**
     * Criar gráfico de status
     */
    createStatusChart(stats) {
        const ctx = document.getElementById('statusChart');
        if (!ctx) return;

        if (this.charts.status) {
            this.charts.status.destroy();
        }

        const won = stats.won_bets || 0;
        const lost = (stats.total_bets || 0) - won;

        this.charts.status = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Vencidas', 'Perdidas'],
                datasets: [{
                    data: [won, lost],
                    backgroundColor: ['#28a745', '#dc3545'],
                    borderColor: '#fff',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: 'bottom' }
                }
            }
        });
    }
};

/**
 * Páginas da aplicação
 */
const pages = {};

/**
 * Inicializar quando DOM estiver pronto
 */
document.addEventListener('DOMContentLoaded', () => {
    app.init();
});

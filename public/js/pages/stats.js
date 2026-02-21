/**
 * Statistics Page Logic
 */
pages.stats = {
    currentStats: null,

    /**
     * Carregar estatísticas do usuário
     */
    async loadStats() {
        try {
            const userId = auth.getUserId();
            const stats = await api.getStatistics(userId);
            this.currentStats = stats;

            this.renderStats(stats);
            this.updateCharts(stats);
        } catch (error) {
            console.error('❌ Erro ao carregar estatísticas:', error);
        }
    },

    /**
     * Renderizar cards de estatísticas
     */
    renderStats(stats) {
        document.getElementById('statsTotalBets').textContent = stats.total_bets || 0;
        document.getElementById('statsWonBets').textContent = stats.won_bets || 0;
        document.getElementById('statsLostBets').textContent = (stats.total_bets - stats.won_bets) || 0;
        document.getElementById('statsTotalProfit').textContent = 'R$ ' + (stats.total_profit || 0).toFixed(2);
    },

    /**
     * Atualizar gráficos de estatísticas
     */
    updateCharts(stats) {
        this.createROIChart(stats);
        this.createSportsChart();
    },

    /**
     * Gráfico de ROI
     */
    createROIChart(stats) {
        const ctx = document.getElementById('roiChart');
        if (!ctx) return;

        // Destruir gráfico anterior
        if (app.charts.roi) {
            app.charts.roi.destroy();
        }

        app.charts.roi = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun'],
                datasets: [{
                    label: 'ROI (%)',
                    data: [5, 8, 12, 15, 18, (stats.roi || 0)],
                    backgroundColor: '#007bff',
                    borderColor: '#0056b3',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                indexAxis: 'x',
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });
    },

    /**
     * Gráfico de distribuição por esporte
     */
    createSportsChart() {
        const ctx = document.getElementById('sportsChart');
        if (!ctx) return;

        if (app.charts.sports) {
            app.charts.sports.destroy();
        }

        app.charts.sports = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: ['Futebol', 'Basquete', 'Tênis', 'E-Sports'],
                datasets: [{
                    data: [30, 25, 25, 20],
                    backgroundColor: [
                        '#007bff',
                        '#28a745',
                        '#ffc107',
                        '#dc3545'
                    ]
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

/**
 * Bets Page Logic
 */
pages.bets = {
    currentBets: [],

    /**
     * Carregar lista de apostas
     */
    async loadBets() {
        try {
            const sport = document.getElementById('sportFilter')?.value || '';
            const status = document.getElementById('statusFilter')?.value || '';

            const params = {};
            if (sport) params.sport = sport;
            if (status) params.status = status;

            const bets = await api.listBets(params);
            this.currentBets = Array.isArray(bets) ? bets : (bets.bets || []);
            
            this.renderBetsTable();
        } catch (error) {
            console.error('❌ Erro ao carregar apostas:', error);
            document.getElementById('betsTable').innerHTML = 
                `<div class="alert alert-danger">Erro ao carregar apostas: ${error.message}</div>`;
        }
    },

    /**
     * Renderizar tabela de apostas
     */
    renderBetsTable() {
        const container = document.getElementById('betsTable');

        if (this.currentBets.length === 0) {
            container.innerHTML = '<p class="text-muted text-center py-4">Nenhuma aposta encontrada</p>';
            return;
        }

        let html = `
            <table class="table table-hover">
                <thead class="table-light">
                    <tr>
                        <th>#</th>
                        <th>Esporte</th>
                        <th>Stake</th>
                        <th>Odds</th>
                        <th>Lucro Esperado</th>
                        <th>Status</th>
                        <th>Data</th>
                        <th>Ações</th>
                    </tr>
                </thead>
                <tbody>
        `;

        this.currentBets.forEach(bet => {
            const status = app.getStatusBadge(bet.status);
            const date = new Date(bet.created_at).toLocaleDateString('pt-BR');
            const profit = ((bet.odds - 1) * bet.stake).toFixed(2);

            html += `
                <tr>
                    <td>${bet.id}</td>
                    <td>${bet.sport}</td>
                    <td>R$ ${(bet.stake || 0).toFixed(2)}</td>
                    <td>${(bet.odds || 0).toFixed(2)}</td>
                    <td>R$ ${profit}</td>
                    <td>${status}</td>
                    <td>${date}</td>
                    <td>
                        <div class="btn-group btn-group-sm" role="group">
                            <button class="btn btn-outline-primary" onclick="pages.bets.editBet(${bet.id})">
                                <i class="fas fa-edit"></i>
                            </button>
                            <button class="btn btn-outline-success" onclick="pages.bets.markWon(${bet.id})">
                                <i class="fas fa-check"></i>
                            </button>
                            <button class="btn btn-outline-danger" onclick="pages.bets.markLost(${bet.id})">
                                <i class="fas fa-times"></i>
                            </button>
                            <button class="btn btn-outline-secondary" onclick="pages.bets.deleteBet(${bet.id})">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </td>
                </tr>
            `;
        });

        html += '</tbody></table>';
        container.innerHTML = html;
    },

    /**
     * Salvar nova aposta ou editar existente
     */
    async saveBet() {
        try {
            const form = document.getElementById('betForm');
            const data = {
                sport: form.querySelector('[name="sport"]').value,
                stake: parseFloat(form.querySelector('[name="stake"]').value),
                odds: parseFloat(form.querySelector('[name="odds"]').value),
                description: form.querySelector('[name="description"]').value
            };

            const button = event.target;
            button.disabled = true;
            button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Salvando...';

            await api.createBet(data);

            alert('✅ Aposta criada com sucesso!');
            form.reset();
            bootstrap.Modal.getInstance(document.getElementById('betModal')).hide();
            
            await this.loadBets();
        } catch (error) {
            alert('❌ Erro ao salvar aposta: ' + error.message);
            event.target.disabled = false;
            event.target.innerHTML = '<i class="fas fa-save"></i> Salvar Aposta';
        }
    },

    /**
     * Marcar aposta como vencida
     */
    async markWon(betId) {
        if (confirm('Marcar esta aposta como VENCIDA?')) {
            try {
                await api.markBetWon(betId);
                alert('✅ Aposta marcada como vencida!');
                await this.loadBets();
            } catch (error) {
                alert('❌ Erro: ' + error.message);
            }
        }
    },

    /**
     * Marcar aposta como perdida
     */
    async markLost(betId) {
        if (confirm('Marcar esta aposta como PERDIDA?')) {
            try {
                await api.markBetLost(betId);
                alert('✅ Aposta marcada como perdida!');
                await this.loadBets();
            } catch (error) {
                alert('❌ Erro: ' + error.message);
            }
        }
    },

    /**
     * Deletar aposta
     */
    async deleteBet(betId) {
        if (confirm('Tem certeza que deseja deletar esta aposta?')) {
            try {
                await api.deleteBet(betId);
                alert('✅ Aposta deletada!');
                await this.loadBets();
            } catch (error) {
                alert('❌ Erro ao deletar: ' + error.message);
            }
        }
    },

    /**
     * Editar aposta (placeholder)
     */
    editBet(betId) {
        alert('Editar aposta #' + betId);
    }
};

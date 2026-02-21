/**
 * Models Page Logic
 */
pages.models = {
    currentModels: [],

    /**
     * Carregar lista de modelos do usuário
     */
    async loadModels() {
        try {
            const userId = auth.getUserId();
            const models = await api.listModels(userId);
            this.currentModels = Array.isArray(models) ? models : (models.models || []);
            
            this.renderModelsTable();
            this.populateModelSelects();
            
            // Carregar ranking
            this.loadRanking();
        } catch (error) {
            console.error('❌ Erro ao carregar modelos:', error);
        }
    },

    /**
     * Renderizar tabela de modelos
     */
    renderModelsTable() {
        const container = document.getElementById('modelsTable');

        if (this.currentModels.length === 0) {
            container.innerHTML = '<p class="text-muted text-center py-4">Nenhum modelo registrado</p>';
            return;
        }

        let html = `
            <table class="table table-hover">
                <thead class="table-light">
                    <tr>
                        <th>Modelo</th>
                        <th>Acurácia</th>
                        <th>Precision</th>
                        <th>Recall</th>
                        <th>F1 Score</th>
                        <th>Data Criação</th>
                        <th>Ações</th>
                    </tr>
                </thead>
                <tbody>
        `;

        this.currentModels.forEach(model => {
            const date = new Date(model.created_at).toLocaleDateString('pt-BR');
            html += `
                <tr>
                    <td><strong>${model.model_id}</strong></td>
                    <td>${(model.accuracy || 0).toFixed(4)}</td>
                    <td>${(model.precision || 0).toFixed(4)}</td>
                    <td>${(model.recall || 0).toFixed(4)}</td>
                    <td>${(model.f1_score || 0).toFixed(4)}</td>
                    <td>${date}</td>
                    <td>
                        <button class="btn btn-sm btn-info" onclick="pages.models.viewDetails('${model.model_id}')">
                            <i class="fas fa-eye"></i> Detalhes
                        </button>
                    </td>
                </tr>
            `;
        });

        html += '</tbody></table>';
        container.innerHTML = html;
    },

    /**
     * Popular selects de modelos para comparação
     */
    populateModelSelects() {
        const select1 = document.getElementById('model1Select');
        const select2 = document.getElementById('model2Select');

        let html = '<option value="">Selecione um modelo...</option>';
        
        this.currentModels.forEach(model => {
            html += `<option value="${model.model_id}">${model.model_id}</option>`;
        });

        select1.innerHTML = html;
        select2.innerHTML = html;
    },

    /**
     * Comparar dois modelos
     */
    async compareModels() {
        try {
            const model1 = document.getElementById('model1Select').value;
            const model2 = document.getElementById('model2Select').value;

            if (!model1 || !model2) {
                alert('⚠️ Selecione dois modelos para comparar');
                return;
            }

            const comparison = await api.compareModels(model1, model2);

            let html = `
                <div class="row">
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header">
                                <h5>${model1}</h5>
                            </div>
                            <div class="card-body">
                                <p><strong>Acurácia:</strong> ${(comparison.model_a?.accuracy || 0).toFixed(4)}</p>
                                <p><strong>Precision:</strong> ${(comparison.model_a?.precision || 0).toFixed(4)}</p>
                                <p><strong>Recall:</strong> ${(comparison.model_a?.recall || 0).toFixed(4)}</p>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header">
                                <h5>${model2}</h5>
                            </div>
                            <div class="card-body">
                                <p><strong>Acurácia:</strong> ${(comparison.model_b?.accuracy || 0).toFixed(4)}</p>
                                <p><strong>Precision:</strong> ${(comparison.model_b?.precision || 0).toFixed(4)}</p>
                                <p><strong>Recall:</strong> ${(comparison.model_b?.recall || 0).toFixed(4)}</p>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="row mt-3">
                    <div class="col-12">
                        <div class="alert alert-info">
                            <strong>Melhor modelo:</strong> ${comparison.comparison?.better_model}
                        </div>
                    </div>
                </div>
            `;

            document.getElementById('compareResult').innerHTML = html;
        } catch (error) {
            alert('❌ Erro ao comparar modelos: ' + error.message);
        }
    },

    /**
     * Carregar ranking de modelos
     */
    async loadRanking() {
        try {
            const userId = auth.getUserId();
            const ranking = await api.getModelRanking(userId);
            const models = Array.isArray(ranking) ? ranking : (ranking.ranking || []);

            if (models.length === 0) {
                document.getElementById('rankingTable').innerHTML = 
                    '<p class="text-muted">Nenhum modelo no ranking</p>';
                return;
            }

            let html = `
                <table class="table table-hover">
                    <thead class="table-light">
                        <tr>
                            <th>#</th>
                            <th>Modelo</th>
                            <th>Acurácia</th>
                        </tr>
                    </thead>
                    <tbody>
            `;

            models.forEach((model, idx) => {
                html += `
                    <tr>
                        <td>
                            <strong>${idx + 1}</strong>
                            ${idx === 0 ? '🥇' : idx === 1 ? '🥈' : idx === 2 ? '🥉' : ''}
                        </td>
                        <td>${model.model_id}</td>
                        <td>${(model.accuracy || 0).toFixed(4)}</td>
                    </tr>
                `;
            });

            html += '</tbody></table>';
            document.getElementById('rankingTable').innerHTML = html;
        } catch (error) {
            console.error('❌ Erro ao carregar ranking:', error);
        }
    },

    /**
     * Ver detalhes do modelo
     */
    viewDetails(modelId) {
        alert('Detalhes do modelo: ' + modelId);
    }
};

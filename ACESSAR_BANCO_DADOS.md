╔════════════════════════════════════════════════════════════════════════════╗
║           📊 COMO ACESSAR O BANCO DE DADOS SQLITE                           ║
╚════════════════════════════════════════════════════════════════════════════╝

Banco de Dados: /home/carpejane/SurebetLabOS/surebetlab.db

═══════════════════════════════════════════════════════════════════════════

OPÇÃO 1: VIA LINHA DE COMANDO (SQLite3)
────────────────────────────────────────

$ cd /home/carpejane/SurebetLabOS
$ sqlite3 surebetlab.db

Você entrará no prompt interativo do SQLite:
  sqlite> 

Comandos úteis:

1. Ver todas as tabelas:
   sqlite> .tables

2. Ver schema de uma tabela:
   sqlite> .schema users
   sqlite> .schema bets
   sqlite> .schema statistics

3. Ver conteúdo de uma tabela:
   sqlite> SELECT * FROM users;
   sqlite> SELECT * FROM bets;
   sqlite> SELECT * FROM statistics;

4. Contar registros:
   sqlite> SELECT COUNT(*) FROM users;
   sqlite> SELECT COUNT(*) FROM bets;

5. Buscar usuário específico:
   sqlite> SELECT username, email, role FROM users WHERE username='testuser';

6. Ver todas as colunas com nomes:
   sqlite> .headers ON
   sqlite> .mode column
   sqlite> SELECT * FROM users;

7. Sair:
   sqlite> .quit

═══════════════════════════════════════════════════════════════════════════

OPÇÃO 2: COMANDOS SQLITE3 DIRETOS
──────────────────────────────────

Sem entrar no prompt interativo:

# Ver todas as tabelas
$ sqlite3 surebetlab.db ".tables"

# Ver schema completo
$ sqlite3 surebetlab.db ".schema"

# Contar usuários
$ sqlite3 surebetlab.db "SELECT COUNT(*) FROM users;"

# Ver todos os usuários formatado
$ sqlite3 surebetlab.db "SELECT username, email, role FROM users;"

# Ver todas as apostas
$ sqlite3 surebetlab.db "SELECT * FROM bets;"

# Ver estatísticas
$ sqlite3 surebetlab.db "SELECT * FROM statistics LIMIT 5;"

# Exportar para CSV
$ sqlite3 surebetlab.db ".mode csv" ".headers on" "SELECT * FROM users;" > users.csv

# Executar arquivo SQL
$ sqlite3 surebetlab.db < query.sql

═══════════════════════════════════════════════════════════════════════════

OPÇÃO 3: VIA PYTHON
────────────────────

$ python << 'EOF'
import sqlite3

# Conectar ao banco
conn = sqlite3.connect('/home/carpejane/SurebetLabOS/surebetlab.db')
cursor = conn.cursor()

# Ver todas as tabelas
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print("Tabelas:", [t[0] for t in tables])

# Contar usuários
cursor.execute("SELECT COUNT(*) FROM users;")
print("Total de usuários:", cursor.fetchone()[0])

# Ver todos os usuários
cursor.execute("SELECT username, email, role FROM users;")
for row in cursor.fetchall():
    print(row)

# Ver bets
cursor.execute("SELECT * FROM bets;")
for row in cursor.fetchall():
    print(row)

conn.close()
EOF

═══════════════════════════════════════════════════════════════════════════

OPÇÃO 4: DB BROWSER FOR SQLITE (GUI - Recomendado)
────────────────────────────────────────────────────

1. Instale:
   $ sudo apt-get install sqlitebrowser

2. Abra o banco:
   $ sqlitebrowser /home/carpejane/SurebetLabOS/surebetlab.db

3. Na interface gráfica:
   - Veja todas as tabelas e dados
   - Execute queries
   - Edite dados diretamente
   - Exporte dados

═══════════════════════════════════════════════════════════════════════════

OPÇÃO 5: VIA VS CODE (Se usar extensão SQLite)
────────────────────────────────────────────────

1. Instale a extensão "SQLite" no VS Code
2. Abra a Command Palette (Ctrl+Shift+P)
3. Digite "SQLite: Open Database"
4. Selecione /home/carpejane/SurebetLabOS/surebetlab.db
5. Navegue e explore as tabelas graficamente

═══════════════════════════════════════════════════════════════════════════

ESTRUTURA DAS TABELAS
─────────────────────

1. USERS:
   - id: ID único (Integer)
   - username: Nome de usuário (String)
   - email: Email (String)
   - password_hash: Senha hasheada (String)
   - is_active: Ativo? (Boolean)
   - role: Papel (user/admin)
   - last_login: Último acesso
   - is_locked: Bloqueado?
   - created_at: Data criação
   - updated_at: Data atualização

2. BETS:
   - id: ID da aposta
   - user_id: ID do usuário
   - sport: Esporte
   - match: Descrição do jogo
   - stake: Valor apostado
   - odds: Odds
   - expected_value: Valor esperado
   - status: Status (won/lost/pending/void)
   - bookmaker: Casa de apostas
   - created_at: Data criação
   - updated_at: Data atualização
   - notes: Observações
   - edge_percentage: Margem de lucro

3. STATISTICS:
   - id: ID
   - user_id: ID do usuário
   - total_bets: Total de apostas
   - won_bets: Apostas vencidas
   - lost_bets: Apostas perdidas
   - win_rate: Taxa de vitória
   - roi: Retorno sobre investimento
   - average_odds: Odds média
   - total_stake: Total apostado
   - total_winnings: Total ganho
   - profit: Lucro
   - updated_at: Última atualização

4. MODEL_METRICS:
   - id: ID
   - name: Nome do modelo
   - user_id: ID do usuário
   - accuracy: Acurácia
   - precision: Precisão
   - recall: Recall
   - f1_score: F1 Score
   - created_at: Data criação

5. AUDIT_LOGS:
   - id: ID
   - user_id: ID do usuário
   - action: Ação realizada
   - entity: Entidade afetada
   - changes: Mudanças em JSON
   - created_at: Data/hora

═══════════════════════════════════════════════════════════════════════════

EXEMPLOS DE QUERIES ÚTEIS
─────────────────────────

# Todas as apostas de um usuário
SELECT * FROM bets WHERE user_id = 1;

# Apostas vencidas
SELECT * FROM bets WHERE status = 'won';

# Vence de um usuário específico
SELECT * FROM bets WHERE user_id = 1 AND status = 'won';

# ROI por usuário
SELECT user_id, SUM(profit) as total_profit, SUM(stake) as total_stake,
       ROUND(100.0 * SUM(profit) / SUM(stake), 2) as roi_percent
FROM bets
WHERE status = 'won'
GROUP BY user_id;

# Estatísticas completas
SELECT * FROM statistics;

# Logs de auditoria
SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 10;

# Criar backup
$ sqlite3 surebetlab.db ".dump" > backup.sql

═══════════════════════════════════════════════════════════════════════════

COMANDOS RÁPIDOS
────────────────

# Contar tudo
$ sqlite3 surebetlab.db << 'EOF'
SELECT 'Users' as table_name, COUNT(*) as count FROM users
UNION ALL
SELECT 'Bets', COUNT(*) FROM bets
UNION ALL
SELECT 'Statistics', COUNT(*) FROM statistics
UNION ALL
SELECT 'Model Metrics', COUNT(*) FROM model_metrics
UNION ALL
SELECT 'Audit Logs', COUNT(*) FROM audit_logs;
EOF

# Ver último acesso
$ sqlite3 surebetlab.db "SELECT username, last_login FROM users;"

# Ver maiores apostas
$ sqlite3 surebetlab.db "SELECT * FROM bets ORDER BY stake DESC LIMIT 5;"

═══════════════════════════════════════════════════════════════════════════

⚠️ DICAS IMPORTANTES
────────────────────

1. Não modifique dados pelo CLI se o app estiver rodando
2. Sempre faça backup antes de fazer alterações
3. Use transações para múltiplas alterações:
   BEGIN;
   UPDATE ...
   COMMIT;

4. Para deletar dados:
   DELETE FROM bets WHERE id = 1;
   VACUUM; -- Limpar espaço

5. Adicionar novo usuário:
   INSERT INTO users (username, email, password_hash, is_active, role, created_at, updated_at)
   VALUES ('newuser', 'new@example.com', 'hash', 1, 'user', datetime('now'), datetime('now'));

═══════════════════════════════════════════════════════════════════════════

RECOMENDAÇÃO 🎯

Para explorar visualmente, use:
$ sqlitebrowser surebetlab.db

Isso abre uma interface gráfica bonita onde você pode:
- ✓ Ver todas as tabelas
- ✓ Fazer queries SQL
- ✓ Editar dados
- ✓ Ver relações
- ✓ Exportar dados

═══════════════════════════════════════════════════════════════════════════

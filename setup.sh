#!/bin/bash

###############################################################################
# 🚀 SETUP COMPLETO SUREBET LAB - COM TESTE DE LOGIN
# 
# Este script automatiza todo o processo de setup do banco de dados
# e inicia o servidor Flask pronto para testes
###############################################################################

set -e  # Exit on error

# Cores para output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}"
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║  🚀 SUREBET LAB - SETUP COMPLETO DO BANCO DE DADOS             ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# 1. Resetar banco de dados
echo -e "${YELLOW}[1/4] 🔄 Resetando banco de dados...${NC}"
rm -f surebetlab.db
echo -e "${GREEN}✓ Banco deletado${NC}"

# 2. Aplicar migrations
echo -e "${YELLOW}[2/4] 📦 Aplicando migrations...${NC}"
alembic upgrade head > /dev/null 2>&1
echo -e "${GREEN}✓ Migrations aplicadas com sucesso${NC}"

# Verificar se as tabelas foram criadas
USERS_COUNT=$(sqlite3 surebetlab.db "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='users';" 2>/dev/null || echo "0")
if [ "$USERS_COUNT" -eq 0 ]; then
    echo -e "${RED}✗ Erro: Tabela 'users' não foi criada${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Tabelas criadas ($(sqlite3 surebetlab.db '.tables' | wc -w) tabelas)${NC}"

# 3. Criar usuário de teste
echo -e "${YELLOW}[3/4] 👤 Criando usuário de teste...${NC}"
python << 'PYTHON_EOF'
from app import create_app, db
from app.models import User
import sys

try:
    app = create_app('development')
    with app.app_context():
        # Checar se usuário já existe
        existing = User.query.filter_by(username='testuser').first()
        if existing:
            print("ℹ️  User 'testuser' already exists")
        else:
            user = User(
                username='testuser',
                email='test@example.com',
                password='password123'
            )
            user.is_active = True
            user.role = 'user'
            db.session.add(user)
            db.session.commit()
            print("✓ User 'testuser' created with password 'password123'")
        
        # Verificar
        user = User.query.filter_by(username='testuser').first()
        if user:
            print(f"✓ Verified: User ID={user.id}")
except Exception as e:
    print(f"✗ Error creating user: {e}", file=sys.stderr)
    sys.exit(1)
PYTHON_EOF

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Usuário de teste criado${NC}"
else
    echo -e "${RED}✗ Erro ao criar usuário${NC}"
    exit 1
fi

# 4. Resumo do setup
echo -e "${YELLOW}[4/4] 📊 Resumo do Setup${NC}"
echo ""
echo -e "${BLUE}Banco de Dados:${NC}"
sqlite3 surebetlab.db "SELECT COUNT(*) as 'Usuários' FROM users;  SELECT COUNT(*) as 'Apostas' FROM bets; SELECT COUNT(*) as 'Modelos' FROM model_metrics;" | paste - - - | sed 's/^/  /' || true
echo ""
echo -e "${BLUE}Tabelas criadas:${NC}"
echo "  $(sqlite3 surebetlab.db '.tables')" | sed 's/  /  · /g'
echo ""

echo -e "${GREEN}"
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║  ✅ SETUP COMPLETO!                                            ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

echo ""
echo -e "${BLUE}📝 Credenciais de Teste:${NC}"
echo "  Usuário: ${GREEN}testuser${NC}"
echo "  Senha:   ${GREEN}password123${NC}"
echo ""

echo -e "${BLUE}🚀 Para iniciar o servidor:${NC}"
echo "  ${GREEN}python wsgi.py${NC}"
echo ""

echo -e "${BLUE}🌐 Acessar em:${NC}"
echo "  ${GREEN}http://localhost:5000${NC}"
echo ""

echo -e "${BLUE}🧪 Testar login via API:${NC}"
echo -e "  ${GREEN}curl -X POST http://localhost:5000/api/auth/login \\${NC}"
echo -e "    ${GREEN}-H 'Content-Type: application/json' \\${NC}"
echo -e "    ${GREEN}-d '{\"username\":\"testuser\",\"password\":\"password123\"}'${NC}"
echo ""

echo -e "${YELLOW}💡 Dica: Execute este script com './setup.sh' para automatizar tudo${NC}"

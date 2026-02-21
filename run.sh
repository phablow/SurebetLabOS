#!/bin/bash

# SurebetLab - Quick Start Guide
# ================================

echo "🚀 SurebetLab - Sistema de Análise de Apostas"
echo "================================================"
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Python
echo -e "${BLUE}📋 Verificando ambiente...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 não encontrado!${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Python 3 disponível${NC}"

# Check if running from correct directory
if [ ! -f "main.py" ]; then
    echo -e "${YELLOW}⚠️  Por favor, execute a partir do diretório raiz do projeto${NC}"
    exit 1
fi

# Activate virtual environment if exists
if [ -d "venv" ]; then
    echo -e "${BLUE}🔧 Ativando virtual environment...${NC}"
    source venv/bin/activate
fi

# Run Flask app
echo ""
echo -e "${BLUE}🚀 Iniciando servidor Flask...${NC}"
echo -e "${YELLOW}Aguarde alguns segundos...${NC}"
echo ""
echo -e "${GREEN}✨ Servidor iniciado!${NC}"
echo ""
echo -e "${BLUE}📱 Interface disponível em:${NC}"
echo -e "${GREEN}   http://localhost:5000${NC}"
echo ""
echo -e "${BLUE}🔐 Credenciais de teste:${NC}"
echo -e "${YELLOW}   Usuário: testuser${NC}"
echo -e "${YELLOW}   Senha:   password123${NC}"
echo ""
echo -e "${BLUE}📚 Funcionalidades disponíveis:${NC}"
echo -e "   • Dashboard com estatísticas em tempo real"
echo -e "   • Gerenciamento de apostas (CRUD)"
echo -e "   • Gerenciamento de modelos"
echo -e "   • Análise de estatísticas com gráficos"
echo -e "   • Comparação de modelos ML"
echo ""
echo -e "${BLUE}🛑 Para parar o servidor:${NC}"
echo -e "   Pressione CTRL+C"
echo ""
echo -e "${BLUE}====================================${NC}"

# Start the app
python main.py

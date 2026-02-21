import asyncio
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient

load_dotenv()

# ===== MODELOS COM PRIORIDADE (ORDEM DE FALLBACK) =====
MODELOS = {
    "1": {
        "nome": "Llama 3.2 3B (Meta) - RÁPIDO",
        "id": "meta-llama/llama-3.2-3b-instruct:free",
        "velocidade": "⚡⚡⚡⚡",
        "qualidade": "⭐⭐⭐⭐",
        "prioridade": 1,
        "api": "openrouter"
    },
    "2": {
        "nome": "Mistral Small 24B (Mistral)",
        "id": "mistralai/mistral-small-3.1-24b-instruct:free",
        "velocidade": "⚡⚡⚡",
        "qualidade": "⭐⭐⭐⭐",
        "prioridade": 2,
        "api": "openrouter"
    },
    "3": {
        "nome": "Llama 3.3 70B (Meta) - PODEROSO",
        "id": "meta-llama/llama-3.3-70b-instruct:free",
        "velocidade": "⚡⚡",
        "qualidade": "⭐⭐⭐⭐⭐",
        "prioridade": 3,
        "api": "openrouter"
    },
    "4": {
        "nome": "DeepSeek R1 (DeepSeek) - RACIOCÍNIO",
        "id": "deepseek/deepseek-r1-0528:free",
        "velocidade": "⚡⚡",
        "qualidade": "⭐⭐⭐⭐⭐",
        "prioridade": 4,
        "api": "openrouter"
    },
    "5": {
        "nome": "Qwen3 Coder (Alibaba) - CÓDIGO",
        "id": "qwen/qwen3-coder:free",
        "velocidade": "⚡⚡⚡",
        "qualidade": "⭐⭐⭐⭐⭐",
        "prioridade": 5,
        "api": "openrouter"
    },
    "6": {
        "nome": "Hermes 3 Llama 405B (Nous) - MÁXIMA",
        "id": "nousresearch/hermes-3-llama-3.1-405b:free",
        "velocidade": "⚡",
        "qualidade": "⭐⭐⭐⭐⭐",
        "prioridade": 6,
        "api": "openrouter"
    },
    "7": {
        "nome": "🏠 Mistral 7B (Local Ollama) - SEMPRE FUNCIONA",
        "id": "mistral:7b",
        "velocidade": "🐢",
        "qualidade": "⭐⭐⭐⭐",
        "prioridade": 99,
        "api": "ollama"
    }
}

DATA_FILE = "surebetlab_data.json"

def carregar_dados():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return criar_dados_vazios()
    return criar_dados_vazios()

def criar_dados_vazios():
    return {
        "historico": [],
        "estatisticas": {"total_operacoes": 0, "lucro_total": 0.0, "roi_medio": 0.0},
        "modelo_atual": "1",
        "modelos_bloqueados": []
    }

def salvar_dados(dados):
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(dados, f, indent=2, ensure_ascii=False)
    except:
        pass

def criar_model_client(modelo_id, api_type):
    if api_type == "openrouter":
        return OpenAIChatCompletionClient(
            model=modelo_id,
            api_key=os.getenv("OPENROUTER_API_KEY"),
            base_url="https://openrouter.ai/api/v1",
            model_info={"vision": False, "function_calling": True, "json_output": True, "family": "unknown"}
        )
    else:
        return OpenAIChatCompletionClient(
            model=modelo_id,
            api_key="ollama",
            base_url="http://localhost:11434/v1",
            model_info={"vision": False, "function_calling": True, "json_output": True, "family": "unknown"}
        )

def obter_modelos_ordenados(modelo_preferido_id):
    """Retorna lista de modelos ordenados por prioridade, começando pelo preferido"""
    modelos_lista = []
    
    # Adicionar modelo preferido primeiro
    for key, modelo in MODELOS.items():
        if key == modelo_preferido_id:
            modelos_lista.append((key, modelo))
            break
    
    # Adicionar outros modelos por prioridade
    outros = sorted(
        [(k, m) for k, m in MODELOS.items() if k != modelo_preferido_id],
        key=lambda x: x[1]['prioridade']
    )
    
    modelos_lista.extend(outros)
    return modelos_lista

def mostrar_menu_modelos():
    print("\n" + "="*80)
    print("🤖 MODELOS DISPONÍVEIS (COM FALLBACK AUTOMÁTICO)")
    print("="*80)
    
    for key, modelo in sorted(MODELOS.items(), key=lambda x: x[1]['prioridade']):
        print(f"{key}. {modelo['nome']}")
        print(f"   {modelo['velocidade']} | {modelo['qualidade']} | API: {modelo['api']}")
    
    print("\n💡 SISTEMA INTELIGENTE:")
    print("   • Se o modelo escolhido der rate limit, tenta automaticamente outros")
    print("   • Ordem de fallback: modelos mais rápidos primeiro")
    print("   • Ollama local é o último recurso (sempre funciona)")
    print("="*80)

def selecionar_modelo(dados):
    mostrar_menu_modelos()
    
    modelo_atual = dados.get('modelo_atual', '1')
    escolha = input(f"\nEscolha (1-7) [atual: {modelo_atual}]: ").strip()
    
    if escolha in MODELOS:
        dados['modelo_atual'] = escolha
        dados['modelos_bloqueados'] = []  # Limpar bloqueios ao mudar manualmente
        salvar_dados(dados)
        return escolha
    else:
        return modelo_atual

async def executar_com_retry(user_input, modelo_preferido_id, dados):
    """Executa com retry automático em caso de erro"""
    
    modelos_tentar = obter_modelos_ordenados(modelo_preferido_id)
    modelos_bloqueados = dados.get('modelos_bloqueados', [])
    
    # Filtrar modelos já bloqueados
    modelos_tentar = [(k, m) for k, m in modelos_tentar if k not in modelos_bloqueados]
    
    if not modelos_tentar:
        print("\n❌ Todos os modelos estão com rate limit!")
        print("💡 Aguarde 1-2 minutos e tente novamente")
        dados['modelos_bloqueados'] = []  # Reset
        salvar_dados(dados)
        return None
    
    ultima_exception = None
    
    for idx, (key, modelo) in enumerate(modelos_tentar):
        try:
            if idx > 0:
                print(f"\n🔄 Tentando modelo alternativo: {modelo['nome']}")
            
            model_client = criar_model_client(modelo['id'], modelo['api'])
            
            # Criar agentes
            lab_director = AssistantAgent(
                name="LabDirector",
                model_client=model_client,
                system_message="Você é o LabDirector. Coordene e forneça orientações sobre arbitragem esportiva. Seja conciso."
            )
            
            data_capture = AssistantAgent(
                name="DataCapture",
                model_client=model_client,
                system_message="Você é o DataCapture. Estruture dados em JSON. Seja breve."
            )
            
            pattern_hunter = AssistantAgent(
                name="PatternHunter",
                model_client=model_client,
                system_message="Você é o PatternHunter. Identifique padrões. Seja objetivo."
            )
            
            team = RoundRobinGroupChat(
                participants=[lab_director, data_capture, pattern_hunter],
                max_turns=3
            )
            
            print(f"{'─'*80}")
            print(f"🤖 {modelo['nome']}")
            print(f"{'─'*80}\n")
            
            inicio = datetime.now()
            
            # Tentar executar
            resultado = await team.run(task=user_input)
            tempo = (datetime.now() - inicio).total_seconds()
            
            # Sucesso!
            print("\n📝 RESPOSTAS:\n")
            
            if hasattr(resultado, 'messages'):
                for msg in resultado.messages:
                    if hasattr(msg, 'source') and msg.source != 'user':
                        print(f"{'═'*80}")
                        print(f"🤖 {msg.source}")
                        print(f"{'═'*80}")
                        print(f"{msg.content}\n")
            
            print(f"{'─'*80}")
            print(f"⏱️  {tempo:.1f}s | ✅ Sucesso com {modelo['nome']}")
            print(f"{'─'*80}\n")
            
            # Salvar histórico
            dados['historico'].append({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "input": user_input,
                "modelo": modelo['nome'],
                "tempo": tempo
            })
            
            # Atualizar modelo atual para o que funcionou
            dados['modelo_atual'] = key
            salvar_dados(dados)
            
            return True
            
        except Exception as e:
            ultima_exception = e
            erro_str = str(e).lower()
            
            # Verificar tipo de erro
            if "429" in erro_str or "rate" in erro_str:
                print(f"⚠️  Rate limit em {modelo['nome']} - tentando próximo...")
                # Bloquear este modelo temporariamente
                if key not in modelos_bloqueados:
                    modelos_bloqueados.append(key)
                    dados['modelos_bloqueados'] = modelos_bloqueados
                    salvar_dados(dados)
            elif "404" in erro_str or "not found" in erro_str:
                print(f"⚠️  Modelo {modelo['nome']} não encontrado - tentando próximo...")
                modelos_bloqueados.append(key)
                dados['modelos_bloqueados'] = modelos_bloqueados
                salvar_dados(dados)
            else:
                print(f"⚠️  Erro em {modelo['nome']}: {str(e)[:100]}")
            
            # Se for o último modelo, mostrar erro
            if idx == len(modelos_tentar) - 1:
                print(f"\n❌ ERRO FINAL: {ultima_exception}\n")
                print("💡 SOLUÇÕES:")
                print("   1. Aguarde 1-2 minutos (rate limit temporário)")
                print("   2. Use 'trocar' e escolha opção 7 (Ollama local)")
                print("   3. Configure sua própria chave OpenRouter\n")
                return False
    
    return False

async def main():
    print("\n" + "="*80)
    print("🚀 SUREBETLAB OS - COM RETRY AUTOMÁTICO")
    print("   🔄 Fallback inteligente em caso de rate limit")
    print("="*80)
    
    dados = carregar_dados()
    modelo_preferido_id = dados.get('modelo_atual', '1')
    
    print(f"\n✅ Modelo preferido: {MODELOS[modelo_preferido_id]['nome']}")
    print("💡 Sistema tentará automaticamente outros modelos se houver erro")
    
    print("\n📋 Agentes: @LabDirector | @DataCapture | @PatternHunter")
    print("💬 Comandos: 'sair' | 'stats' | 'trocar' | 'reset' (limpar bloqueios)")
    print("="*80 + "\n")
    
    while True:
        user_input = input("Você: ").strip()
        
        if user_input.lower() in ['sair', 'exit']:
            salvar_dados(dados)
            print("\n👋 Até logo!")
            break
        
        if user_input.lower() in ['trocar', 'modelo']:
            modelo_preferido_id = selecionar_modelo(dados)
            print(f"\n✅ Modelo alterado para: {MODELOS[modelo_preferido_id]['nome']}\n")
            continue
        
        if user_input.lower() == 'reset':
            dados['modelos_bloqueados'] = []
            salvar_dados(dados)
            print("\n✅ Bloqueios de rate limit limpos! Todos os modelos disponíveis novamente.\n")
            continue
        
        if user_input.lower() == 'stats':
            stats = dados['estatisticas']
            print(f"\n📊 Ops: {stats['total_operacoes']} | Lucro: R$ {stats['lucro_total']:.2f}\n")
            bloqueados = dados.get('modelos_bloqueados', [])
            if bloqueados:
                print(f"⚠️  Modelos com rate limit: {len(bloqueados)}")
                print("   Digite 'reset' para limpar bloqueios\n")
            continue
        
        if not user_input:
            continue
        
        # Executar com retry automático
        await executar_com_retry(user_input, modelo_preferido_id, dados)

if __name__ == "__main__":
    asyncio.run(main())

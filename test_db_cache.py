"""
Teste de SQLite3 e Redis
"""
import sqlite3
import redis
import os
from datetime import datetime

print("\n" + "="*60)
print("🧪 TESTANDO SQLITE3 E REDIS")
print("="*60)

# ===== TESTE SQLITE3 =====
print("\n📦 TESTE SQLITE3:")

# Criar diretório de dados
os.makedirs('data', exist_ok=True)

# Conectar ao banco
conn = sqlite3.connect('data/test.db')
cursor = conn.cursor()

# Criar tabela
cursor.execute('''
    CREATE TABLE IF NOT EXISTS operacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT,
        casa TEXT,
        lucro REAL,
        roi REAL
    )
''')

# Inserir dados
cursor.execute('''
    INSERT INTO operacoes (data, casa, lucro, roi)
    VALUES (?, ?, ?, ?)
''', (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 'Betfair', 50.0, 2.5))

conn.commit()

# Consultar
cursor.execute('SELECT * FROM operacoes')
resultado = cursor.fetchall()

print(f"✅ SQLite funcionando!")
print(f"   Registros encontrados: {len(resultado)}")
print(f"   Dados: {resultado}")

conn.close()

# ===== TESTE REDIS =====
print("\n🔴 TESTE REDIS:")

try:
    # Conectar ao Redis
    r = redis.Redis(
        host='localhost',
        port=6379,
        db=0,
        decode_responses=True
    )
    
    # Testar conexão
    r.ping()
    print("✅ Redis conectado!")
    
    # Testar operações
    r.set('teste_cache', 'funcionando')
    valor = r.get('teste_cache')
    print(f"   Set/Get: {valor}")
    
    # Testar TTL (expiração)
    r.setex('cache_temporario', 60, 'expira em 60s')
    ttl = r.ttl('cache_temporario')
    print(f"   TTL: {ttl} segundos")
    
    # Testar hash (ideal para cache de objetos)
    r.hset('operacao:1', mapping={
        'casa': 'Betfair',
        'lucro': '50.0',
        'roi': '2.5'
    })
    operacao = r.hgetall('operacao:1')
    print(f"   Hash: {operacao}")
    
    # Estatísticas
    info = r.info('stats')
    print(f"   Comandos processados: {info.get('total_commands_processed', 'N/A')}")
    
except redis.ConnectionError as e:
    print(f"❌ Erro ao conectar Redis: {e}")
    print("   Verifique se Redis está rodando: sudo systemctl status redis-server")
except Exception as e:
    print(f"❌ Erro: {e}")

print("\n" + "="*60)
print("✅ TESTES CONCLUÍDOS!")
print("="*60 + "\n")

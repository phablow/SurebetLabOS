"""
Redis Cache Manager para SurebetLabOS
"""
import redis
import json
import os
from dotenv import load_dotenv
from datetime import timedelta

load_dotenv()

class RedisCache:
    def __init__(self):
        self.client = redis.Redis(
            host=os.getenv('REDIS_HOST', 'localhost'),
            port=int(os.getenv('REDIS_PORT', 6379)),
            db=int(os.getenv('REDIS_DB', 0)),
            password=os.getenv('REDIS_PASSWORD', None),
            decode_responses=True
        )
        self.default_ttl = int(os.getenv('CACHE_TTL', 3600))
    
    def set(self, key, value, ttl=None):
        """Armazena valor no cache"""
        ttl = ttl or self.default_ttl
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            self.client.setex(key, ttl, value)
            return True
        except Exception as e:
            print(f"Erro ao salvar cache: {e}")
            return False
    
    def get(self, key):
        """Recupera valor do cache"""
        try:
            value = self.client.get(key)
            if value:
                try:
                    return json.loads(value)
                except:
                    return value
            return None
        except Exception as e:
            print(f"Erro ao ler cache: {e}")
            return None
    
    def delete(self, key):
        """Remove item do cache"""
        return self.client.delete(key)
    
    def exists(self, key):
        """Verifica se chave existe"""
        return self.client.exists(key)
    
    def clear_all(self):
        """Limpa todo o cache"""
        return self.client.flushdb()
    
    def get_stats(self):
        """Retorna estatísticas do Redis"""
        info = self.client.info()
        return {
            "used_memory": info.get('used_memory_human'),
            "total_commands": info.get('total_commands_processed'),
            "connected_clients": info.get('connected_clients'),
            "keys": self.client.dbsize()
        }
    
    def ping(self):
        """Testa conexão"""
        try:
            return self.client.ping()
        except:
            return False

# Instância global
cache = RedisCache()

# Teste
if __name__ == "__main__":
    print("\n🔴 Teste Redis Cache Manager\n")
    
    # Testar conexão
    if cache.ping():
        print("✅ Redis conectado!")
    else:
        print("❌ Redis não conectado!")
        exit(1)
    
    # Testar operações
    cache.set('teste', {'mensagem': 'funcionando'})
    resultado = cache.get('teste')
    print(f"✅ Cache funcionando: {resultado}")
    
    # Estatísticas
    stats = cache.get_stats()
    print(f"\n📊 Estatísticas:")
    for key, value in stats.items():
        print(f"   {key}: {value}")

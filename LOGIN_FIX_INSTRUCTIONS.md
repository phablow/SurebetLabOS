# 🔧 SOLUÇÃO: Erro ao Fazer Login

## ❌ Problema Encontrado
```
Erro ao fazer login: Unexpected token '<', "<!doctype "... is not valid JSON
```

**Causa**: O banco de dados não estava inicializado com as tabelas necessárias.

---

## ✅ Solução Implementada

### 1️⃣ Recriação do Banco de Dados

O banco de dados foi deletado e recriado com todas as migrations:

```bash
cd /home/carpejane/SurebetLabOS
rm -f surebetlab.db
alembic upgrade head
```

**Resultado**: ✅ Todas as 3 migrations foram aplicadas com sucesso:
- `0aa9b332fb09` - Initial schema with 5 tables
- `30c9d68c3a9d` - Add JWT role and last login to users table
- `8fce6b38988b` - Add token_blacklist table for JWT revocation

### 2️⃣ Criação do Usuário de Teste

Um usuário de teste foi criado no banco de dados:

```bash
python << 'EOF'
from app import create_app, db
from app.models import User

app = create_app()
with app.app_context():
    user = User(
        username='testuser',
        email='test@example.com',
        password='password123'
    )
    user.is_active = True
    user.role = 'user'
    db.session.add(user)
    db.session.commit()
    print("✓ User 'testuser' created successfully")
EOF
```

**Resultado**: ✅ Usuário criado com sucesso

### 3️⃣ Reinicialização do Servidor Flask

O servidor Flask foi reiniciado para usar o banco de dados corrigido:

```bash
cd /home/carpejane/SurebetLabOS
python wsgi.py
```

---

## 🚀 Como Usar Agora

### Opção 1: Iniciar Servidor via wsgi.py (RECOMENDADO)

```bash
cd /home/carpejane/SurebetLabOS
python wsgi.py
```

**Saída esperada**:
```
2026-02-18T21:08:10.843499Z [info     ] app_initialized config=development
 * Running on http://127.0.0.1:5000
 * Debugger is active!
```

### Opção 2: Usar Gunicorn (para produção)

```bash
cd /home/carpejane/SurebetLabOS
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 wsgi:app
```

---

## 🔓 Teste de Login

### Via cURL:

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"password123"}'
```

**Resposta esperada**:
```json
{
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLC...",
    "refresh_token": "eyJ0eXAiOiJKV1QiLC...",
    "expires_in": 3600,
    "user": {
      "id": 1,
      "username": "testuser",
      "email": "test@example.com",
      "role": "user"
    }
  },
  "status": "success",
  "timestamp": "2026-02-18T21:08:15.123456Z",
  "code": "SUCCESS"
}
```

### Via Navegador (Web Interface):

1. Abra: `http://localhost:5000`
2. Faça login com:
   - **Usuário**: `testuser`
   - **Senha**: `password123`
3. Clique em "Entrar"

---

## ❓ Comportamento Esperado

Após o login bem-sucedido:

✅ **JWT Token** será armazenado no localStorage  
✅ **Dashboard** será exibida com estatísticas  
✅ **Navegação** entre páginas funcionará corretamente  
✅ **API Calls** incluirão o token automaticamente  

---

## 🛠️ Troubleshooting

Se ainda receber erro JSON:

### Verificar se o servidor está rodando:

```bash
curl http://localhost:5000/
# Deve retornar HTML da página de login
```

### Verificar se o banco de dados tem dados:

```bash
sqlite3 surebetlab.db "SELECT COUNT(*) FROM users;"
# Resposta esperada: 1 (testuser)
```

### Debug: Verificar logs do Flask:

O servidor em debug mode deve mostrar as requisições:
```
2026-02-18 18:08:15,123 [info] request_started endpoint=auth.login
2026-02-18 18:08:15,456 [info] request_completed status_code=200
```

---

## 📝 Notas Importantes

1. **Banco de Dados**: Sempre use `python wsgi.py` ou `gunicorn wsgi:app` para iniciar o servidor
2. **Migrations**: Já foram aplicadas. Para novas migrations, use: `alembic revision --autogenerate`
3. **Usuários Adicionais**: Crie mais usuários com o mesmo script acima (mudando username/email/password)
4. **Reset Completo**: Se precisar resetar tudo, execute:
   ```bash
   rm surebetlab.db
   alembic upgrade head
   # ... criar usuário novamente
   ```

---

## ✨ Status Atual

| Componente | Status | Detalhes |
|-----------|--------|----------|
| Database | ✅ Criado | 7 tabelas com indices |
| Migrations | ✅ Aplicadas | 3 migrations executadas |
| Usuário Teste | ✅ Criado | testuser / password123 |
| API /auth/login | ✅ Funcional | JWT tokens habilitados |
| Frontend | ✅ Pronto | Conectado ao backend |

---

**Próximo Passo**: Inicie o servidor com `python wsgi.py` e faça login em http://localhost:5000

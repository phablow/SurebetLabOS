# Story DB-003: JWT Authentication & Authorization

**Status:** Planning 📋  
**Sprint:** Wave 2 — API & Authentication  
**Story Points:** 13  
**Owner:** @dev  
**Created:** February 18, 2026  
**Depends On:** DB-002 (REST API) ✅

---

## 📋 Description

Implement JWT (JSON Web Token) authentication for the REST API, enabling secure user login, protected endpoints, and role-based access control (RBAC). All API endpoints from DB-002 will be protected with authentication decorators.

## 🎯 Acceptance Criteria

- [ ] JWT token generation on user login
- [ ] JWT token validation on protected endpoints
- [ ] `@login_required` decorator for authentication
- [ ] `@role_required` decorator for RBAC
- [ ] Token refresh mechanism (60-minute expiry)
- [ ] User roles (admin, user, analyst)
- [ ] Login endpoint: POST /api/auth/login
- [ ] Logout endpoint: POST /api/auth/logout
- [ ] Token revocation/blacklist support
- [ ] 401 responses for missing/invalid tokens
- [ ] 403 responses for insufficient permissions
- [ ] All endpoints secured (except /api/auth/login, /api/users POST)
- [ ] Authentication tests (20+ tests)
- [ ] Authentication documented

## 📊 Test Coverage Goals

- [ ] JWT generation/validation: 5 tests
- [ ] Login endpoint: 5 tests
- [ ] Protected endpoints: 8 tests
- [ ] RBAC/permissions: 4 tests
- [ ] Token refresh: 3 tests
- [ ] Error handling: 5 tests
- **Total:** 30+ tests

## 🏗️ Architecture

### New Database Fields

**Users Table (additions):**
```sql
ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'user';  -- admin, user, analyst
ALTER TABLE users ADD COLUMN last_login DATETIME;
ALTER TABLE users ADD COLUMN is_locked BOOLEAN DEFAULT FALSE;
```

### New Models/Files

```
app/
├── auth/                          # NEW: Authentication module
│   ├── __init__.py
│   ├── jwt_handler.py            # JWT generation,validation, refresh
│   ├── decorators.py             # @login_required, @role_required
│   └── routes.py                 # /api/auth/* endpoints
├── models/
│   └── token_blacklist.py        # NEW: Token revocation tracking
└── errors.py                      # Add UnauthorizedError (401), ForbiddenError (403)
```

### JWT Token Structure

```json
{
  "sub": 1,           # user_id (subject)
  "username": "john_doe",
  "role": "user",
  "iat": 1708254000,  # issued at
  "exp": 1708257600,  # expires in 1 hour
  "type": "access"    # access or refresh
}
```

### API Flow

```
POST /api/auth/login {username, password}
↓
Validate credentials
↓
Generate JWT token (60 min expiry)
↓
Return {token, refresh_token, user}
↓
Client stores token in Authorization header
↓
GET /api/users (with Authorization: Bearer <token>)
↓
@login_required validates token
↓
Request continues with user context
```

## 🔐 Security Considerations

- ✅ Tokens signed with SECRET_KEY (from .env)
- ✅ Token expiry enforced (60 minutes)
- ✅ Refresh token for renewal (7 days)
- ✅ Token blacklist for logout
- ✅ Rate limiting on login (prevent brute force)
- ✅ Password hashing (already implemented)
- ✅ CORS headers for frontend integration
- ✅ HttpOnly cookies option for tokens

## 📝 Implementation Checklist

### Phase 1: JWT Infrastructure
- [ ] Install PyJWT library (`pip install PyJWT`)
- [ ] Create `app/auth/jwt_handler.py`:
  - `generate_tokens(user_id, username, role)` → {access_token, refresh_token}
  - `validate_token(token)` → user_id or raises InvalidTokenError
  - `refresh_access_token(refresh_token)` → new_access_token
  - `revoke_token(token)` → add to blacklist

### Phase 2: Authentication Decorators
- [ ] Create `app/auth/decorators.py`:
  - `@login_required` — Validates Authorization header
  - `@role_required('admin')` — Checks user role
  - Error handling (401, 403)

### Phase 3: Auth Routes
- [ ] Create `app/auth/routes.py`:
  - `POST /api/auth/login` — Login with username/password
  - `POST /api/auth/refresh` — Refresh access token
  - `POST /api/auth/logout` — Revoke token

### Phase 4: User Roles
- [ ] Add role column to users table
- [ ] Create migration for role field
- [ ] Seed default admin user
- [ ] RBAC decorators working

### Phase 5: Secure Endpoints
- [ ] Apply `@login_required` to all protected endpoints:
  - Users: GET/PUT/DELETE (keep POST public for registration)
  - Bets: All endpoints
  - Statistics: All endpoints
- [ ] Test 401 responses

### Phase 6: Testing
- [ ] JWT generation/validation tests
- [ ] Login endpoint tests (success, invalid credentials)
- [ ] Protected endpoint tests (with/without token)
- [ ] RBAC tests (different roles)
- [ ] Token refresh tests
- [ ] Error handling tests (401, 403)

### Phase 7: Documentation
- [ ] Update README with auth section
- [ ] Document token structure
- [ ] Add curl examples with Authorization header
- [ ] Update API docs

## 🔄 Workflow

### Development Order
1. Implement JWT handler
2. Create auth decorators
3. Implement login/logout endpoints
4. Add role column to users
5. Apply decorators to existing endpoints
6. Write comprehensive tests
7. Update documentation

### Testing Strategy
- Unit tests for JWT functions
- Integration tests for login flow
- Endpoint tests with/without tokens
- RBAC validation tests
- Error scenario tests

## 📊 Key Features

**JWT Tokens:**
- Access token: 1 hour expiry
- Refresh token: 7 days expiry
- Signed with HS256 algorithm
- Contains user_id, username, role

**Decorators:**
- `@login_required` — Any authenticated user
- `@role_required('admin', 'analyst')` — Specific roles
- Automatic error responses

**Endpoints:**
- POST /api/auth/login — Public
- POST /api/auth/refresh — Public (with refresh token)
- POST /api/auth/logout — Protected
- GET /api/auth/me — Protected (get current user)

**Error Responses:**
- 401 Unauthorized — Missing or invalid token
- 403 Forbidden — Insufficient permissions
- 400 Bad Request — Missing credentials

## 🚀 Success Criteria

- ✅ All endpoints protected (except login, registration)
- ✅ JWT tokens working (generation, validation, refresh)
- ✅ RBAC implemented and tested
- ✅ 30+ authentication tests passing
- ✅ Authentication fully documented
- ✅ Error handling comprehensive (401, 403)
- ✅ Ready for DB-004 (API Gateway/Rate Limiting)

## 📖 References

- [PyJWT Documentation](https://pyjwt.readthedocs.io/)
- [JWT Best Practices](https://tools.ietf.org/html/rfc8949)
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
- [Flask JWT Tutorial](https://blog.miguelgrinberg.com/post/the-new-and-improved-flask-mega-tutorial)

---

## File Changes

### New Files
```
app/auth/__init__.py
app/auth/jwt_handler.py
app/auth/decorators.py
app/auth/routes.py
app/models/token_blacklist.py
tests/test_auth_jwt.py
tests/test_auth_login.py
tests/test_auth_protected.py
tests/test_auth_rbac.py
tests/test_auth_errors.py
```

### Modified Files
```
app/__init__.py                  # Register auth blueprint
app/models/user.py               # Add role field
app/routes/users.py              # Add @login_required
app/routes/bets.py               # Add @login_required
app/routes/statistics.py         # Add @login_required
requirements.txt                 # Add PyJWT
migrations/versions/              # New migration for role column
README.md                        # Authentication documentation
```

---

**Story Status:** Planning → Implementation → Testing → Code Review → Done

**Estimate:** 13 points (~8-10 hours development + testing)

---

*Story created: 2026-02-18*  
*Next: Approve requirements and begin Phase 1*

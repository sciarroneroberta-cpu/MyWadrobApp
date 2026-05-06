import os
from fastapi import FastAPI, HTTPException, Request, Cookie
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from supabase import create_client
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Optional
import httpx
import json as _json

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
app = FastAPI(title="Wadrob App")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_path):
    app.mount("/app", StaticFiles(directory=frontend_path, html=True), name="frontend")

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase = create_client(url, key) if url and key else None


def get_supabase():
    if supabase is None:
        raise HTTPException(status_code=503, detail="Database non configurato.")
    return supabase


# ─── MODELLI ──────────────────────────────────────────────────────────────────

class AuthPayload(BaseModel):
    email: str
    password: str

class ItemCreate(BaseModel):
    wardrobe_id: int
    nome: str
    marca: Optional[str] = None
    categoria: str
    colore: str
    prezzo: float = 0.0
    foto_url: Optional[str] = None

class ItemUpdate(BaseModel):
    wardrobe_id: Optional[int] = None
    nome: Optional[str] = None
    marca: Optional[str] = None
    categoria: Optional[str] = None
    colore: Optional[str] = None
    prezzo: Optional[float] = None
    foto_url: Optional[str] = None

class OutfitSave(BaseModel):
    id_top: Optional[int] = None
    id_bottom: Optional[int] = None
    id_shoes: Optional[int] = None
    id_extra: Optional[int] = None

class IncrementUsagePayload(BaseModel):
    item_ids: list[int]

class UserProfile(BaseModel):
    colore_capelli: Optional[str] = None
    colore_occhi: Optional[str] = None
    carnagione: Optional[str] = None
    stile_preferito: Optional[str] = None


# ─── HELPER: verifica sessione dal cookie ─────────────────────────────────────

def get_current_user(access_token: Optional[str] = None):
    """Ritorna l'utente Supabase dal token, o None se non valido."""
    if not access_token:
        return None
    db = get_supabase()
    try:
        user = db.auth.get_user(access_token)
        return user.user if user else None
    except Exception:
        return None


# ─── PAGINA LOGIN / REGISTRAZIONE ─────────────────────────────────────────────

LOGIN_HTML = """<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.1">
    <title>MyWardrobe – Accedi</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/font/bootstrap-icons.css">
    <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-cream: #FFF8F0;
            --soft-pink: #FADADD;
            --soft-pink-dark: #f0c0c6;
            --lavender: #E6E6FA;
            --lavender-dark: #d0d0f0;
            --text-dark: #2d2d2d;
            --purple: #4a2c5a;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            min-height: 100vh;
            background: var(--bg-cream);
            font-family: 'DM Sans', sans-serif;
            display: flex;
            flex-direction: column;
            align-items: center;
        }

        /* Hero header */
        .hero {
            width: 100%;
            background: linear-gradient(145deg, var(--soft-pink) 0%, var(--lavender) 100%);
            border-bottom-left-radius: 36px;
            border-bottom-right-radius: 36px;
            padding: 2.5rem 1.5rem 2.5rem;
            text-align: center;
            box-shadow: 0 8px 28px rgba(180,140,180,0.18);
            margin-bottom: -32px;
        }
        .hero-logo {
            font-size: 3.5rem;
            margin-bottom: 0.4rem;
        }
        .hero h1 {
            font-family: 'Playfair Display', serif;
            font-size: 3.5rem;
            color: var(--purple);
            font-weight: 700;
        }
        .hero p {
            font-size: 1.1rem;
            color: #8b6a8b;
            margin-top: 0.5rem;
        }

        /* Card contenitore form */
        .auth-card {
            width: 100%;
            max-width: 520px;
            display: flex;
            flex-direction: column;
            background: white;
            border-radius: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.12);
            padding: 2.2rem 2.8rem;
            margin: 0 1rem;
            position: relative;
            z-index: 1;
        }

        /* Tabs */
        .tab-bar {
            display: flex;
            background: var(--bg-cream);
            border-radius: 18px;
            padding: 6px;
            margin-bottom: 1.2rem;
        }
        .tab-btn {
            flex: 1;
            border: none;
            background: transparent;
            border-radius: 10px;
            padding: 16px 0;
            font-size: 1.3rem;
            font-weight: 700;
            color: #aaa;
            cursor: pointer;
            transition: all 0.2s;
        }
        .tab-btn.active {
            background: white;
            color: var(--purple);
            box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        }

        /* Form */
        .form-panel { display: none; }
        .form-panel.active { display: block; }

        .form-label {
            font-size: 1.1rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #999;
            margin-bottom: 6px;
            display: block;
        }
        .form-control {
            border: 1.5px solid #eee;
            border-radius: 18px;
            padding: 18px 24px;
            font-size: 1.25rem;
            width: 100%;
            transition: border-color 0.15s, box-shadow 0.15s;
            margin-bottom: 1.2rem;
            font-family: inherit;
        }
        .form-control:focus {
            outline: none;
            border-color: var(--soft-pink-dark);
            box-shadow: 0 0 0 3px rgba(250,180,190,0.25);
        }

        /* Checkbox ricordami */
        .remember-row {
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 0.8rem;
            font-size: 1.1rem;
            color: #888;
        }
        .remember-row input[type=checkbox] {
            width: 22px;
            height: 22px;
            accent-color: var(--soft-pink-dark);
            cursor: pointer;
        }

        /* Bottone submit */
        .btn-auth {
            width: 100%;
            border: none;
            border-radius: 20px;
            padding: 22px;
            font-size: 1.4rem;
            font-weight: 700;
            cursor: pointer;
            transition: transform 0.15s, box-shadow 0.15s;
            font-family: inherit;
            margin-top: 1rem;
        }
        .btn-auth:hover:not(:disabled) { transform: translateY(-2px); }
        .btn-auth:disabled { opacity: 0.65; cursor: not-allowed; }
        .btn-login {
            background: linear-gradient(135deg, var(--soft-pink), #f0c0c8);
            color: var(--purple);
            box-shadow: 0 4px 16px rgba(240,160,180,0.35);
        }
        .btn-signup {
            background: linear-gradient(135deg, var(--lavender), var(--lavender-dark));
            color: var(--purple);
            box-shadow: 0 4px 16px rgba(200,190,240,0.35);
        }

        /* Messaggio errore/successo */
        .msg-box {
            border-radius: 12px;
            padding: 10px 14px;
            font-size: 0.85rem;
            font-weight: 500;
            margin-bottom: 1rem;
            display: none;
        }
        .msg-box.error { background: #fff0f3; color: #c0304a; border: 1px solid #fbb; }
        .msg-box.success { background: #f0fff4; color: #276749; border: 1px solid #9f9; }

        /* Footer */
        .auth-footer {
            font-size: 0.78rem;
            color: #bbb;
            text-align: center;
            margin-top: 1.4rem;
        }

        /* Input password wrapper */
        .pw-wrap { position: relative; }
        .pw-wrap .form-control { padding-right: 42px; }
        .pw-toggle {
            position: absolute;
            right: 12px;
            top: 50%;
            transform: translateY(-62%);
            background: none;
            border: none;
            cursor: pointer;
            color: #bbb;
            font-size: 1rem;
            padding: 0;
        }
    </style>
</head>
<body>

    <div class="hero">
        <div class="hero-logo">👗</div>
        <h1>MyWardrobe</h1>
        <p>Il tuo guardaroba digitale aesthetic ✨</p>
    </div>

    <div style="height: 24px;"></div>

    <div class="auth-card">

        <!-- Tab bar -->
        <div class="tab-bar">
            <button class="tab-btn active" onclick="switchTab('login')">Accedi</button>
            <button class="tab-btn" onclick="switchTab('signup')">Unisciti ✨</button>
        </div>

        <!-- Messaggio feedback -->
        <div class="msg-box" id="msg-box"></div>

        <!-- ── FORM LOGIN ── -->
        <div class="form-panel active" id="panel-login">
            <label class="form-label">Email</label>
            <input class="form-control" type="email" id="login-email" placeholder="la-tua@email.it" autocomplete="email">

            <label class="form-label">Password</label>
            <div class="pw-wrap">
                <input class="form-control" type="password" id="login-pw" placeholder="••••••••" autocomplete="current-password">
                <button class="pw-toggle" onclick="togglePw('login-pw', this)" tabindex="-1">
                    <i class="bi bi-eye"></i>
                </button>
            </div>

            <div class="remember-row">
                <input type="checkbox" id="remember-me">
                <label for="remember-me">Ricordami</label>
            </div>

            <button class="btn-auth btn-login" id="btn-login" onclick="doLogin()">
                Accedi al Guardaroba
            </button>
        </div>

        <!-- ── FORM SIGNUP ── -->
        <div class="form-panel" id="panel-signup">
            <label class="form-label">Email</label>
            <input class="form-control" type="email" id="signup-email" placeholder="la-tua@email.it" autocomplete="email">

            <label class="form-label">Password</label>
            <div class="pw-wrap">
                <input class="form-control" type="password" id="signup-pw" placeholder="min. 6 caratteri" autocomplete="new-password">
                <button class="pw-toggle" onclick="togglePw('signup-pw', this)" tabindex="-1">
                    <i class="bi bi-eye"></i>
                </button>
            </div>

            <label class="form-label">Conferma password</label>
            <div class="pw-wrap">
                <input class="form-control" type="password" id="signup-pw2" placeholder="ripeti la password" autocomplete="new-password">
                <button class="pw-toggle" onclick="togglePw('signup-pw2', this)" tabindex="-1">
                    <i class="bi bi-eye"></i>
                </button>
            </div>

            <button class="btn-auth btn-signup" id="btn-signup" onclick="doSignup()">
                Crea il tuo Guardaroba
            </button>
        </div>

        <p class="auth-footer">MyWardrobe &copy; 2025 &mdash; i tuoi capi, la tua storia 🌸</p>
    </div>

    <script>
        // ── Tab switch ──
        function switchTab(tab) {
            document.querySelectorAll('.tab-btn').forEach((b, i) => {
                b.classList.toggle('active', (i === 0) === (tab === 'login'));
            });
            document.getElementById('panel-login').classList.toggle('active', tab === 'login');
            document.getElementById('panel-signup').classList.toggle('active', tab === 'signup');
            hideMsg();
        }

        // ── Mostra/nascondi password ──
        function togglePw(inputId, btn) {
            const inp = document.getElementById(inputId);
            const isText = inp.type === 'text';
            inp.type = isText ? 'password' : 'text';
            btn.innerHTML = isText ? '<i class="bi bi-eye"></i>' : '<i class="bi bi-eye-slash"></i>';
        }

        // ── Messaggi ──
        function showMsg(text, type = 'error') {
            const el = document.getElementById('msg-box');
            el.textContent = text;
            el.className = 'msg-box ' + type;
            el.style.display = 'block';
        }
        function hideMsg() {
            document.getElementById('msg-box').style.display = 'none';
        }
        function setLoading(btnId, loading, defaultText) {
            const btn = document.getElementById(btnId);
            btn.disabled = loading;
            btn.innerHTML = loading
                ? '<span class="spinner-border spinner-border-sm me-2"></span>Attendi…'
                : defaultText;
        }

        // ── LOGIN ──
        async function doLogin() {
            const email = document.getElementById('login-email').value.trim();
            const password = document.getElementById('login-pw').value;
            const remember = document.getElementById('remember-me').checked;
            hideMsg();

            if (!email || !password) { showMsg('Inserisci email e password.'); return; }

            setLoading('btn-login', true, 'Accedi al Guardaroba');
            try {
                const res = await fetch('/auth/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email, password, remember })
                });
                const data = await res.json();
                if (!res.ok) { showMsg(data.detail || 'Credenziali non valide.'); return; }
                window.location.href = '/dashboard';
            } catch (e) {
                showMsg('Errore di connessione. Riprova.');
            } finally {
                setLoading('btn-login', false, 'Accedi al Guardaroba');
            }
        }

        // ── SIGNUP ──
        async function doSignup() {
            const email = document.getElementById('signup-email').value.trim();
            const password = document.getElementById('signup-pw').value;
            const password2 = document.getElementById('signup-pw2').value;
            hideMsg();

            if (!email || !password) { showMsg('Inserisci email e password.'); return; }
            if (password !== password2) { showMsg('Le password non coincidono.'); return; }
            if (password.length < 6) { showMsg('La password deve avere almeno 6 caratteri.'); return; }

            setLoading('btn-signup', true, 'Crea il tuo Guardaroba');
            try {
                const res = await fetch('/auth/signup', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email, password })
                });
                const data = await res.json();
                if (!res.ok) { showMsg(data.detail || 'Errore durante la registrazione.'); return; }
                showMsg('✅ Account creato! Controlla la tua email per confermare.', 'success');
                setTimeout(() => switchTab('login'), 2500);
            } catch (e) {
                showMsg('Errore di connessione. Riprova.');
            } finally {
                setLoading('btn-signup', false, 'Crea il tuo Guardaroba');
            }
        }

        // Enter key support
        document.addEventListener('keydown', e => {
            if (e.key !== 'Enter') return;
            const loginActive = document.getElementById('panel-login').classList.contains('active');
            if (loginActive) doLogin(); else doSignup();
        });
    </script>
</body>
</html>"""


# ─── ROTTE AUTH ───────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def login_page(access_token: Optional[str] = Cookie(default=None)):
    # Se già loggato, manda alla dashboard
    user = get_current_user(access_token)
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    return HTMLResponse(content=LOGIN_HTML)


@app.post("/auth/login")
async def auth_login(payload: AuthPayload, request: Request):
    db = get_supabase()
    try:
        body = await request.json()
        remember = body.get("remember", False)

        result = db.auth.sign_in_with_password({
            "email": payload.email,
            "password": payload.password
        })
        if not result.session:
            raise HTTPException(status_code=401, detail="Credenziali non valide.")

        token = result.session.access_token
        max_age = 60 * 60 * 24 * 30 if remember else 60 * 60 * 8  # 30gg o 8h

        response = JSONResponse(content={"status": "ok"})
        response.set_cookie(
            key="access_token",
            value=token,
            max_age=max_age,
            httponly=True,
            samesite="lax"
        )
        return response
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail="Credenziali non valide.")


@app.post("/auth/signup")
def auth_signup(payload: AuthPayload):
    db = get_supabase()
    try:
        result = db.auth.sign_up({
            "email": payload.email,
            "password": payload.password
        })
        if not result.user:
            raise HTTPException(status_code=400, detail="Registrazione fallita.")
        return {"status": "ok", "message": "Controlla la tua email per confermare l'account."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/auth/logout")
def auth_logout():
    response = RedirectResponse(url="/", status_code=302)
    response.delete_cookie("access_token")
    return response


# ─── DASHBOARD (protetta) ─────────────────────────────────────────────────────

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(access_token: Optional[str] = Cookie(default=None)):
    # Protezione: se non loggato → login
    user = get_current_user(access_token)
    if not user:
        return RedirectResponse(url="/", status_code=302)

    db = get_supabase()
    try:
        response = db.table("items").select("*").order("created_at", desc=True).execute()
        items = response.data
    except Exception:
        try:
            items = db.table("items").select("*").execute().data
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    total_value = sum(item.get("prezzo", 0) or 0 for item in items)
    total_formatted = f"{total_value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " €"
    total_items = len(items)
    # Capo usato più spesso
    ultimo_capo = max(items, key=lambda x: x.get("volte_indossato", 0) or 0) if items else None
    user_email = user.email or ""

    if ultimo_capo:
        img_url = ultimo_capo.get("foto_url") or "https://via.placeholder.com/400x300.png?text=No+Image"
        nome = ultimo_capo.get("nome", "")
        marca = ultimo_capo.get("marca", "Senza marca")
        volte = ultimo_capo.get("volte_indossato", 0) or 0
        categoria = ultimo_capo.get("categoria", "")
        prezzo = ultimo_capo.get("prezzo", 0) or 0
        prezzo_str = f"{prezzo:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " €"
        
        ultimo_capo_html = f"""
        <div class="row g-4 mb-4">
            <!-- Colonna Sinistra: Card Capo -->
            <div class="col-12 col-md-6">
                <div class="card custom-card h-100" style="border-radius: 20px;">
                    <img src="{img_url}" class="card-img-top" style="height: 280px; object-fit: cover;" alt="{nome}">
                    <div class="card-body p-4">
                        <h4 class="fw-bold mb-1">{nome}</h4>
                        <p class="text-muted mb-0">{marca}</p>
                    </div>
                </div>
            </div>
            
            <!-- Colonna Destra: Stats -->
            <div class="col-12 col-md-6">
                <div class="p-4 h-100 d-flex flex-column justify-content-start" 
                     style="background: white; border-radius: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.05); border: 1px solid #f8f9fa;">
                    <h5 class="fw-bold mb-4" style="font-family: 'Playfair Display', serif; color: var(--purple); border-bottom: 2px solid var(--soft-pink); padding-bottom: 10px; display: inline-block; width: fit-content; margin-top: 0.5rem;">
                        Dettagli Capo
                    </h5>
                    
                    <!-- Frequenza -->
                    <div class="d-flex align-items-center mb-4">
                        <div class="me-3" style="width: 62px; height: 62px; background: var(--lavender); border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 1.8rem;">
                            ✨
                        </div>
                        <div>
                            <p class="mb-0" style="font-family: 'Montserrat', sans-serif; text-transform: uppercase; font-size: 0.7rem; letter-spacing: 1.5px; color: #A0A0A0; font-weight: 600;">Volte Indossato</p>
                            <p class="fw-bold mb-0" style="font-size: 1.3rem; color: var(--purple); font-family: 'Playfair Display', serif;">Indossato: {volte} {'volta' if volte == 1 else 'volte'}</p>
                        </div>
                    </div>

                    <!-- Categoria -->
                    <div class="d-flex align-items-center mb-4">
                        <div class="me-3" style="width: 62px; height: 62px; background: #e8f4e8; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 1.8rem;">
                            🏷️
                        </div>
                        <div>
                            <p class="mb-0" style="font-family: 'Montserrat', sans-serif; text-transform: uppercase; font-size: 0.7rem; letter-spacing: 1.5px; color: #A0A0A0; font-weight: 600;">Categoria</p>
                            <p class="fw-bold mb-0" style="font-size: 1.3rem; color: var(--purple); font-family: 'Playfair Display', serif;">{categoria}</p>
                        </div>
                    </div>

                    <!-- Prezzo -->
                    <div class="d-flex align-items-center">
                        <div class="me-3" style="width: 62px; height: 62px; background: #fff0e8; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 1.8rem;">
                            💰
                        </div>
                        <div>
                            <p class="mb-0" style="font-family: 'Montserrat', sans-serif; text-transform: uppercase; font-size: 0.7rem; letter-spacing: 1.5px; color: #A0A0A0; font-weight: 600;">Valore</p>
                            <p class="fw-bold mb-0" style="font-size: 1.3rem; color: var(--purple); font-family: 'Playfair Display', serif;">{prezzo_str}</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>"""
    else:
        ultimo_capo_html = '<p class="text-muted">Nessun capo nel guardaroba.</p>'

    vetrina_cards = ""
    for item in items:
        img_url = item.get("foto_url") or "https://via.placeholder.com/300x300.png?text=No+Image"
        nome = item.get("nome", "")
        marca = item.get("marca", "Senza marca")
        categoria = item.get("categoria", "")
        prezzo = item.get("prezzo", 0) or 0
        prezzo_str = f"{prezzo:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " €"
        vetrina_cards += f"""
        <div class="col-6 col-md-4 mb-3">
            <div class="card custom-card h-100">
                <img src="{img_url}" class="card-img-top card-img-custom" alt="{nome}">
                <div class="card-body p-2">
                    <h6 class="card-title text-truncate mb-1 fw-bold">{nome}</h6>
                    <p class="card-text small text-muted mb-1">{marca}</p>
                    <span class="badge bg-lavender-badge text-dark">{categoria}</span>
                    <p class="card-text small fw-bold mt-1 mb-0 price-tag">{prezzo_str}</p>
                </div>
            </div>
        </div>"""

    if not vetrina_cards:
        vetrina_cards = '<div class="col-12"><p class="text-muted">Il guardaroba è vuoto.</p></div>'

    html = f"""<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.1">
    <title>MyWardrobe – Home</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/font/bootstrap-icons.css">
    <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=Montserrat:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-cream: #FFF8F0; --soft-pink: #FADADD;
            --lavender: #E6E6FA; --text-dark: #2d2d2d; --purple: #4a2c5a;
        }}
        * {{ box-sizing: border-box; }}
        body {{ background: var(--bg-cream); font-family: 'Montserrat', sans-serif; color: var(--text-dark); padding-bottom: 130px; }}
        .header-aesthetic {{
            background: linear-gradient(135deg, var(--soft-pink) 0%, var(--lavender) 100%);
            border-bottom-left-radius: 28px; border-bottom-right-radius: 28px;
            padding: 3rem 1.2rem 2.5rem; box-shadow: 0 6px 20px rgba(180,140,160,0.15);
            margin-bottom: 1.6rem; text-align: center; position: relative;
        }}
        .header-aesthetic h1 {{ font-family: 'Playfair Display', serif; font-size: 3.5rem; font-weight: 700; }}
        .header-subtitle {{ font-size: 1.1rem; color: #8b6a8b; margin-top: 0.4rem; }}
        .btn-logout {{
            position: absolute; top: 1.8rem; right: 1.5rem;
            background: rgba(255,255,255,0.85); border: none; border-radius: 50px;
            padding: 14px 28px; font-size: 1.15rem; font-weight: 700;
            color: var(--purple); cursor: pointer; text-decoration: none;
            box-shadow: 0 4px 10px rgba(0,0,0,0.1);
        }}
        .custom-card {{ border: none; border-radius: 20px; box-shadow: 0 4px 14px rgba(0,0,0,0.07); overflow: hidden; transition: transform 0.18s, box-shadow 0.18s; }}
        .custom-card:hover {{ transform: translateY(-3px); box-shadow: 0 8px 22px rgba(0,0,0,0.11); }}
        .bg-soft-pink {{ background-color: var(--soft-pink) !important; }}
        .bg-lavender-badge {{ background-color: var(--lavender) !important; }}
        .card-img-custom {{ height: 220px; object-fit: cover; }}
        .valore-card {{
            background: linear-gradient(135deg, var(--lavender) 0%, var(--soft-pink) 100%);
            border-radius: 28px; padding: 2.8rem 2rem;
            box-shadow: 0 8px 25px rgba(180,140,200,0.2); text-align: center; margin-bottom: 2.2rem;
            position: relative; overflow: hidden;
        }}
        .valore-card::before {{ 
            content: '✨'; position: absolute; font-size: 6rem; 
            opacity: 0.18; top: -15px; right: -10px; 
            transform: rotate(15deg); filter: drop-shadow(0 0 10px rgba(255,255,255,0.5));
        }}
        .valore-label {{ font-size: 0.95rem; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: #7a5c7a; margin-bottom: 0.8rem; }}
        .valore-amount {{ font-family: 'Playfair Display', serif; font-size: 3.2rem; font-weight: 700; color: var(--purple); line-height: 1.1; }}
        .valore-sub {{ font-size: 1.2rem; color: #8b6a8b; margin-top: 0.6rem; }}
        .section-title {{ 
            font-family: 'Playfair Display', serif; 
            font-size: 2rem; 
            font-weight: 700; 
            color: #5D5D5D; 
            letter-spacing: -0.5px; 
            margin-bottom: 1.2rem; 
            margin-top: 1.5rem;
        }}
        .card-title {{ font-family: 'Montserrat', sans-serif; font-size: 1.25rem; font-weight: 700; color: #444; }}
        .card-text {{ font-family: 'Montserrat', sans-serif; }}
        .price-tag {{ color: #7a4a7a; font-size: 0.8rem; }}
        .bottom-nav {{ background: white; box-shadow: 0 -4px 20px rgba(0,0,0,0.08); border-top-left-radius: 24px; border-top-right-radius: 24px; padding: 1rem 0; }}
        .bottom-nav .nav-link {{ color: #adb5bd; text-align: center; padding: 0.3rem 0; }}
        .bottom-nav .nav-link i {{ font-size: 2.2rem; display: block; margin-bottom: 4px; color: #c9b5d0; }}
        .bottom-nav .nav-link.active {{ color: #333; }}
        .bottom-nav .nav-link.active i {{ color: #7a4a7a; }}
        .bottom-nav .nav-link span {{ font-size: 0.95rem; font-weight: 700; }}
    </style>
</head>
<body>
    <div class="header-aesthetic">
        <h1>MyWardrobe ✨</h1>
        <p class="header-subtitle">Ciao, {user_email.split('@')[0]}! Pronta a splendere? 💫</p>
        <a href="/auth/logout" class="btn-logout"><i class="bi bi-box-arrow-right me-1"></i>Esci</a>
    </div>

    <div class="container px-3">
        <div class="valore-card">
            <p class="valore-label">🌸 Valore del tuo splendore</p>
            <div class="valore-amount">{total_formatted}</div>
            <p class="valore-sub">{total_items} cap{'o' if total_items == 1 else 'i'} nel tuo guardaroba</p>
        </div>

        <h2 class="section-title">Il tuo Capo del Momento 👑</h2>
        {ultimo_capo_html}

        <h2 class="section-title mt-2">La tua Vetrina Aesthetic 🛍️</h2>
        <div class="row">{vetrina_cards}</div>
    </div>

    <nav class="navbar fixed-bottom bottom-nav">
        <div class="container-fluid justify-content-around">
            <a href="/dashboard" class="nav-link active">
                <i class="bi bi-house-door-fill"></i><span class="small fw-bold">Home</span>
            </a>
            <a href="/app/vetrina.html" class="nav-link"><i class="bi bi-grid-fill"></i><span class="small fw-bold">Vetrina</span>
            </a>
            <a href="/app/outfit.html" class="nav-link">
                <i class="bi bi-magic"></i><span class="small fw-bold">Outfit</span>
            </a>
        </div>
    </nav>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>"""

    return HTMLResponse(content=html)


# ─── ITEMS API ────────────────────────────────────────────────────────────────

@app.get("/items/search")
def search_items(colore: Optional[str] = None, categoria: Optional[str] = None,
                 access_token: Optional[str] = Cookie(default=None)):
    if not get_current_user(access_token):
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        query = db.table("items").select("*")
        if colore: query = query.eq("colore", colore)
        if categoria: query = query.eq("categoria", categoria)
        return query.execute().data
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/items", status_code=201)
def add_item(item: ItemCreate, access_token: Optional[str] = Cookie(default=None)):
    if not get_current_user(access_token):
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        data = {k: v for k, v in item.model_dump().items() if v is not None}
        response = db.table("items").insert(data).execute()
        return response.data[0] if response.data else {}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/items/{item_id}")
def get_item(item_id: int, access_token: Optional[str] = Cookie(default=None)):
    if not get_current_user(access_token):
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        response = db.table("items").select("*").eq("id", item_id).execute()
        if not response.data:
            raise HTTPException(status_code=404, detail=f"Capo con id={item_id} non trovato.")
        return response.data[0]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.put("/items/{item_id}")
def update_item(item_id: int, item: ItemUpdate,
                access_token: Optional[str] = Cookie(default=None)):
    if not get_current_user(access_token):
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        update_data = item.model_dump(exclude_unset=True)
        if not update_data:
            raise HTTPException(status_code=400, detail="Nessun dato fornito.")
        response = db.table("items").update(update_data).eq("id", item_id).execute()
        return response.data[0] if response.data else {}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/items/{item_id}")
def delete_item(item_id: int, access_token: Optional[str] = Cookie(default=None)):
    if not get_current_user(access_token):
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        check = db.table("items").select("id").eq("id", item_id).execute()
        if not check.data:
            raise HTTPException(status_code=404, detail=f"Capo con id={item_id} non trovato.")
        # Elimina outfit che contengono questo capo
        db.table("outfits").delete().or_(
            f"id_top.eq.{item_id},id_bottom.eq.{item_id},id_shoes.eq.{item_id},id_extra.eq.{item_id}"
        ).execute()
        db.table("items").delete().eq("id", item_id).execute()
        return {"deleted": True, "id": item_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/items")
def get_all_items(access_token: Optional[str] = Cookie(default=None)):
    if not get_current_user(access_token):
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        return db.table("items").select("*").order("created_at", desc=True).execute().data
    except Exception:
        try:
            return db.table("items").select("*").execute().data
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

@app.post("/save-outfit", status_code=201)
def save_outfit(outfit: OutfitSave, access_token: Optional[str] = Cookie(default=None)):
    user = get_current_user(access_token)
    if not user:
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        data = {
            "user_id": str(user.id),
            "id_top": outfit.id_top,
            "id_bottom": outfit.id_bottom,
            "id_shoes": outfit.id_shoes,
            "id_extra": outfit.id_extra,
        }
        # Rimuove i None per non sovrascrivere valori opzionali
        data = {k: v for k, v in data.items() if v is not None}
        response = db.table("outfits").insert(data).execute()
        return response.data[0] if response.data else {}
    except Exception as e:
        print(f"ERRORE SALVATAGGIO OUTFIT: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/outfits")
def get_all_outfits(access_token: Optional[str] = Cookie(default=None)):
    if not get_current_user(access_token):
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        # Recupera gli outfit con i dettagli dei capi collegati.
        # Usiamo 'id' per l'ordinamento dato che 'created_at' non esiste.
        res = db.table("outfits").select("*, items_top:id_top(*), items_bottom:id_bottom(*), items_shoes:id_shoes(*), items_extra:id_extra(*)").order("id", desc=True).execute()
        return res.data
    except Exception as e:
        print(f"ERRORE FETCH OUTFITS (JOIN): {e}")
        try:
            # Fallback: carica solo gli outfit senza join se le FK non sono configurate correttamente
            res = db.table("outfits").select("*").order("id", desc=True).execute()
            return res.data
        except:
            raise HTTPException(status_code=400, detail=str(e))

@app.delete("/api/outfits/{outfit_id}")
def delete_outfit(outfit_id: int, access_token: Optional[str] = Cookie(default=None)):
    if not get_current_user(access_token):
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        db.table("outfits").delete().eq("id", outfit_id).execute()
        return {"deleted": True, "id": outfit_id}
    except Exception as e:
        print(f"ERRORE DELETE OUTFIT: {e}")
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/items/wear-outfit")
def increment_usage(payload: IncrementUsagePayload, access_token: Optional[str] = Cookie(default=None)):
    user = get_current_user(access_token)
    if not user:
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        # Per ogni capo nell'outfit, leggiamo il valore attuale e incrementiamo
        # (Idealmente si userebbe una RPC, ma via REST API facciamo update sequenziali o batch)
        results = []
        for item_id in payload.item_ids:
            # 1. Recupera valore attuale
            item_res = db.table("items").select("volte_indossato").eq("id", item_id).execute()
            if item_res.data:
                current_volte = item_res.data[0].get("volte_indossato", 0) or 0
                # 2. Update incrementato
                upd_res = db.table("items").update({"volte_indossato": current_volte + 1}).eq("id", item_id).execute()
                results.append(upd_res.data)
        return {"status": "ok", "updated": len(results)}
    except Exception as e:
        print(f"ERRORE INCREMENTO UTILIZZO: {e}")
        raise HTTPException(status_code=400, detail=str(e))

# ─── PROFILO UTENTE ──────────────────────────────────────────────────────────

@app.get("/api/user/profile")
def get_user_profile(access_token: Optional[str] = Cookie(default=None)):
    user = get_current_user(access_token)
    if not user:
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        res = db.table("profiles").select("*").eq("id", str(user.id)).execute()
        return res.data[0] if res.data else {}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/user/profile")
def save_user_profile(profile: UserProfile, access_token: Optional[str] = Cookie(default=None)):
    user = get_current_user(access_token)
    if not user:
        raise HTTPException(status_code=401, detail="Non autenticato.")
    db = get_supabase()
    try:
        data = {k: v for k, v in profile.model_dump().items() if v is not None}
        data["id"] = str(user.id)
        # Upsert: inserisce se non esiste, aggiorna se esiste
        res = db.table("profiles").upsert(data).execute()
        return res.data[0] if res.data else {}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ─── AI STYLIST CON MISTRAL (GENERATIVO) ─────────────────────────────────────

MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY", "")
MISTRAL_MODEL   = "mistral-small-latest"
MISTRAL_URL     = "https://api.mistral.ai/v1/chat/completions"


def _build_prompt(
    occasione: str,
    items: list,
    profilo: dict,
    usa_armo: bool,
    ids_da_escludere: set = None,
) -> str:
    ids_da_escludere = ids_da_escludere or set()

    capi_txt = "\n".join(
        f"  id={i['id']} | {i.get('nome','')} | {i.get('categoria','')} "
        f"| colore: {i.get('colore','')} | marca: {i.get('marca','')}"
        for i in items
    )

    escludi_txt = ""
    if ids_da_escludere:
        escludi_txt = (
            f"\n--- VINCOLO DI VARIETÀ ---\n"
            f"L'utente ha già rifiutato i capi con ID: {sorted(ids_da_escludere)}. "
            f"È ASSOLUTAMENTE VIETATO riproporre questi stessi capi in questa risposta. "
            f"Cerca una combinazione di ID completamente nuova per garantire varietà.\n"
        )

    if usa_armo and profilo:
        occhi   = profilo.get("colore_occhi", "non specificato")
        carnag  = profilo.get("carnagione", "non specificata")
        capelli = profilo.get("colore_capelli", "non specificato")
        stile   = profilo.get("stile_preferito", "mix")
        stile_lbl = (
            "monocromatico (stessa famiglia cromatica)"
            if stile == "mono"
            else "mix coordinato (colori complementari o neutri eleganti)"
        )
        armo_txt = f"""
PROFILO ARMOCROMIA:
- Occhi: {occhi}
- Carnagione: {carnag}
- Capelli: {capelli}
- Stile preferito: {stile_lbl}

FASE 1 - RAGIONAMENTO CREATIVO LIBERO:
Prima di guardare il guardaroba, pensa come esperta di armocromia:
* Quali colori esaltano questa combinazione di occhi/carnagione/capelli?
* Che palette e silhouette si adattano all'occasione?
* Immagina l'outfit ideale senza vincoli.

FASE 2 - SELEZIONE DAL GUARDAROBA:
Ora mappa la tua visione creativa ai capi reali disponibili.
Scegli quelli che si avvicinano di piu' alla palette ideale.

VINCOLI DI STILE OBBLIGATORI (NON DEROGABILI):
- ⚠️ DIVIETO ASSOLUTO: Se scegli un "Vestito" (id_top), è STRETTAMENTE PROIBITO usare una "Felpa" come Extra. L'Extra deve essere solo un Blazer, una Giacca elegante o un Cappotto. La felpa è un errore di stile imperdonabile in questo caso.
- ⚠️ COERENZA FORMALE: In occasioni "Formale" o "Lavoro", le scarpe sportive sono vietate (a meno di Business Casual).
- ⚠️ STRATIFICAZIONE: La felpa va solo sopra T-shirt/Camicie. Mai sopra Blazer o Vestiti.
- ⚠️ PROPORZIONI: Bottom largo -> Top aderente; Bottom stretto -> Top over/morbido.

Il messaggio deve spiegare come hai evitato abbinamenti errati (tipo vestito+felpa) e come hai valorizzato l'utente.
"""
    else:
        armo_txt = """
FASE 1 - RAGIONAMENTO CREATIVO LIBERO:
Pensa come stylist creativa: qual e' il look piu' interessante
e originale per questa occasione? Considera palette, contrasti, stile.

FASE 2 - SELEZIONE DAL GUARDAROBA:
Mappa la tua visione creativa ai capi disponibili.

VINCOLI DI STILE OBBLIGATORI (NON DEROGABILI):
- ⚠️ DIVIETO ASSOLUTO: Se scegli un "Vestito" (id_top), è STRETTAMENTE PROIBITO usare una "Felpa" come Extra. L'Extra deve essere solo un Blazer, una Giacca elegante o un Cappotto.
- ⚠️ COERENZA FORMALE: In occasioni "Formale" o "Lavoro", le scarpe sportive sono vietate.
- ⚠️ STRATIFICAZIONE: La felpa va solo sopra T-shirt/Camicie. Mai sopra Blazer o Vestiti.
- ⚠️ PROPORZIONI: Bilancia i volumi (es. pantalone largo con top stretto).

Il messaggio deve essere ispirazionale e deve spiegare come hai rispettato i vincoli di stile.
"""

    prompt = f"""Sei un'Esperta Senior di Armocromia e Fashion Stylist con 20 anni di esperienza.
Il tuo approccio e' creativo, generativo e mai banale. Ogni outfit e' unico.

OCCASIONE: "{occasione}"
{escludi_txt}{armo_txt}
GUARDAROBA DISPONIBILE:
{capi_txt}

REGOLE DI SELEZIONE:
1. Se c'e' un Vestito usalo come pezzo principale (id_top), metti id_bottom a null e non abbinarci mai e poi mai una felpa come extra
2. Occasioni eleganti/romantiche/cerimonie -> preferisci Vestito o look ricercato
3. Occasioni casual/sport -> Maglia + Pantaloni
4. id_extra = Giacca o Accessorio che completa il look (null se non aggiunge valore)
5. Ogni risposta deve essere DIVERSA rispetto alle precedenti e non solo per le scare ma per tutti i capi

Rispondi ESCLUSIVAMENTE con JSON valido (nessun testo prima o dopo, nessun markdown):
{{
  "ragionamento": "<2-3 frasi sul tuo processo creativo e la palette scelta>",
  "id_top": <intero o null>,
  "id_bottom": <intero o null>,
  "id_shoes": <intero o null>,
  "id_extra": <intero o null>,
  "messaggio": "<spiegazione elegante e persuasiva in italiano, max 3 frasi, cita colori specifici>"
}}"""
    return prompt


@app.get("/api/stylist/suggest")
async def stylist_suggest(
    occasione: Optional[str] = None,
    use_armocromia: str = "1",
    exclude_ids: Optional[str] = None,
    access_token: Optional[str] = Cookie(default=None),
):
    user = get_current_user(access_token)
    if not user:
        raise HTTPException(status_code=401, detail="Non autenticato.")

    if not MISTRAL_API_KEY:
        raise HTTPException(status_code=503, detail="MISTRAL_API_KEY non configurata nel .env")

    db = get_supabase()
    usa_armo = (use_armocromia == "1")

    try:
        # 1. Profilo utente
        prof_res = db.table("profiles").select("*").eq("id", str(user.id)).execute()
        profilo  = prof_res.data[0] if prof_res.data else {}
        if usa_armo and not profilo.get("colore_occhi"):
            usa_armo = False

        # 2. Capi disponibili
        items = db.table("items").select("*").execute().data or []
        if not items:
            raise HTTPException(status_code=404, detail="Nessun capo nel guardaroba.")
        items_by_id = {i["id"]: i for i in items}

        # 3. ID da escludere (per rigenerazione)
        ids_da_escludere = set()
        if exclude_ids:
            try:
                ids_da_escludere = {int(x) for x in exclude_ids.split(",") if x.strip()}
            except ValueError:
                pass

        # 4. Prompt e chiamata Mistral
        prompt = _build_prompt(
            occasione=occasione or "uso quotidiano",
            items=items,
            profilo=profilo,
            usa_armo=usa_armo,
            ids_da_escludere=ids_da_escludere,
        )

        # Temperature alta per creatività, ancora più alta per rigenerazione
        temperature = 0.85 if ids_da_escludere else 0.65

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                MISTRAL_URL,
                headers={
                    "Authorization": f"Bearer {MISTRAL_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": MISTRAL_MODEL,
                    "temperature": temperature,
                    "top_p": 0.95,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "Sei una stylist creativa ed esperta. "
                                "Rispondi SEMPRE e SOLO con JSON valido, "
                                "senza markdown, senza testo extra."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                },
            )

        if resp.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=f"Errore Mistral: {resp.status_code} - {resp.text[:200]}",
            )

        raw = resp.json()["choices"][0]["message"]["content"].strip()

        # Rimuovi eventuali blocchi markdown
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])
        raw = raw.strip()

        try:
            ai_out = _json.loads(raw)
        except _json.JSONDecodeError:
            raise HTTPException(
                status_code=502,
                detail=f"JSON non valido da Mistral: {raw[:300]}"
            )

        # Log ragionamento (debug)
        print(f"[Mistral] Ragionamento: {ai_out.get('ragionamento', '')}")

        # 5. Risolvi ID → oggetti capo
        def resolve(val):
            if val is None:
                return None
            try:
                return items_by_id.get(int(val))
            except (TypeError, ValueError):
                return None

        top    = resolve(ai_out.get("id_top"))
        bottom = resolve(ai_out.get("id_bottom"))
        shoes  = resolve(ai_out.get("id_shoes"))
        extra  = resolve(ai_out.get("id_extra"))

        # Fallback scarpe
        if not shoes:
            scarpe = [i for i in items if i.get("categoria") == "Scarpe"]
            if scarpe:
                shoes = scarpe[0]

        return {
            "top":               top,
            "bottom":            bottom,
            "shoes":             shoes,
            "extra":             extra,
            "messaggio":         ai_out.get("messaggio", "Ecco il tuo look! ✨"),
            "stile":             profilo.get("stile_preferito", "mix"),
            "occasione_rilevata": occasione or "generale",
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3000)
const API_BASE = window.location.protocol === 'file:' ? 'http://localhost:3000' : '';

let allItems = [];
const byId = {};
const selected = { top: null, bottom: null, footwear: null, extra: null };
let extraVisible = false;
let lastSelectedIds = [];
let userProfile = {};

const categoryEmoji = {
    'Maglia': '👕', 'Pantaloni': '👖', 'Vestito': '👗',
    'Scarpe': '👟', 'Accessori': '👜', 'Giacca': '🧥'
};

// ── INIT ──────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
    await Promise.all([fetchItems(), loadUserProfile()]);
});

// ── FETCH ITEMS ───────────────────────────────────────────────────────────────
async function fetchItems() {
    try {
        const res = await fetch(`${API_BASE}/api/items`);
        if (res.status === 401) { window.location.href = '/'; return; }
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        allItems = await res.json();
        allItems.forEach(i => byId[i.id] = i);
        init();
    } catch (err) {
        console.error('Errore fetch:', err);
        showToast('Errore nel caricamento dei capi', true);
    } finally {
        document.getElementById('loading').style.display = 'none';
    }
}

// ── LOAD USER PROFILE ─────────────────────────────────────────────────────────
async function loadUserProfile() {
    try {
        const res = await fetch(`${API_BASE}/api/user/profile`);
        if (!res.ok) return;
        userProfile = await res.json();

        // Pre-popola il form profilo se i dati esistono
        if (userProfile.colore_capelli) document.getElementById('prof-capelli').value = userProfile.colore_capelli;
        if (userProfile.colore_occhi) document.getElementById('prof-occhi').value = userProfile.colore_occhi;
        if (userProfile.carnagione) document.getElementById('prof-carnagione').value = userProfile.carnagione;
        if (userProfile.stile_preferito) document.getElementById('prof-stile').value = userProfile.stile_preferito;

        // Se il profilo è incompleto, mostra il form
        const mancante = !userProfile.colore_occhi || !userProfile.carnagione;
        if (mancante) openProfileModal();
    } catch (e) {
        console.error('Profilo non caricato:', e);
    }
}

// ── INIT UI ───────────────────────────────────────────────────────────────────
function init() {
    if (!allItems || allItems.length === 0) {
        document.getElementById('empty-state').style.display = 'block';
        return;
    }
    document.getElementById('main-content').style.display = 'block';

    const tops = allItems.filter(i => ['Maglia', 'Vestito'].includes(i.categoria));
    const bottoms = allItems.filter(i => i.categoria === 'Pantaloni');
    const footwear = allItems.filter(i => i.categoria === 'Scarpe');
    const knownCats = ['Maglia', 'Vestito', 'Pantaloni', 'Scarpe'];
    const extras = allItems.filter(i => !knownCats.includes(i.categoria));

    populateSelect('sel-top', tops);
    populateSelect('sel-bottom', bottoms);
    populateSelect('sel-footwear', footwear);
    populateSelect('sel-extra', extras);
}

function populateSelect(selectId, items) {
    const sel = document.getElementById(selectId);
    if (!sel) return;
    items.forEach(item => {
        const opt = document.createElement('option');
        opt.value = item.id;
        opt.textContent = item.nome + (item.marca ? ` – ${item.marca}` : '');
        sel.appendChild(opt);
    });
}

// ── SELEZIONE MANUALE ─────────────────────────────────────────────────────────
function onSelect(slot, selectEl) {
    const id = selectEl.value ? parseInt(selectEl.value) : null;
    selected[slot] = id;
    const thumb = document.getElementById(`thumb-${slot}`);
    const item = id ? byId[id] : null;
    if (item && item.foto_url) { thumb.src = item.foto_url; thumb.style.display = 'block'; }
    else { thumb.style.display = 'none'; }

    updateCanvas();
}

// ── CANVAS COLLAGE ────────────────────────────────────────────────────────────
function updateCanvas() {
    const canvas = document.getElementById('outfit-canvas');
    const empty = document.getElementById('canvas-empty');
    const activeItems = ['top', 'bottom', 'footwear', 'extra']
        .map(s => selected[s] ? byId[selected[s]] : null).filter(Boolean);

    if (activeItems.length === 0) {
        empty.style.display = 'flex';
        const old = canvas.querySelector('.collage-wrap');
        if (old) old.remove();
        return;
    }
    empty.style.display = 'none';
    let wrap = canvas.querySelector('.collage-wrap');
    if (!wrap) { wrap = document.createElement('div'); canvas.appendChild(wrap); }
    const n = activeItems.length;
    wrap.className = `collage-wrap n${n}`;
    wrap.innerHTML = activeItems.map(item => {
        const emoji = categoryEmoji[item.categoria] || '🛍️';
        return item.foto_url
            ? `<div class="collage-cell"><img src="${escHtml(item.foto_url)}" alt="${escHtml(item.nome)}"></div>`
            : `<div class="collage-cell"><span class="emoji">${emoji}</span></div>`;
    }).join('');
}

// ── AI STYLIST ────────────────────────────────────────────────────────────────
async function runStylist() {
    // Controlla che il profilo sia compilato
    if (!userProfile.colore_occhi || !userProfile.carnagione) {
        openProfileModal();
        showToast('Completa prima il tuo profilo! ✨', true);
        return;
    }

    const btn = document.getElementById('btn-stylist');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>L\'AI sta scegliendo…';

    try {
        const res = await fetch(`${API_BASE}/api/stylist/suggest`);
        if (res.status === 401) { window.location.href = '/'; return; }
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const suggestion = await res.json();

        // Applica la selezione dell'AI ai selettori
        applyAiSuggestion(suggestion);

        // Mostra il messaggio personalizzato
        showStylistResult(suggestion);

    } catch (err) {
        console.error(err);
        showToast('Errore AI Stylist. Riprova!', true);
    } finally {
        btn.disabled = false;
        btn.innerHTML = '✨ AI Stylist';
    }
}

function applyAiSuggestion(s) {
    // Mappa slot → item suggerito
    const mapping = [
        { slot: 'top', item: s.top, sel: 'sel-top' },
        { slot: 'bottom', item: s.bottom, sel: 'sel-bottom' },
        { slot: 'footwear', item: s.shoes, sel: 'sel-footwear' },
        { slot: 'extra', item: s.extra, sel: 'sel-extra' },
    ];

    mapping.forEach(({ slot, item, sel }) => {
        if (!item) return;
        selected[slot] = item.id;
        byId[item.id] = item;  // assicurati che esista in byId

        const selectEl = document.getElementById(sel);
        if (selectEl) selectEl.value = item.id;

        const thumb = document.getElementById(`thumb-${slot}`);
        if (thumb && item.foto_url) { thumb.src = item.foto_url; thumb.style.display = 'block'; }

        // Mostra extra row se c'è un extra suggerito
        if (slot === 'extra' && item) {
            extraVisible = true;
            document.getElementById('extra-row').style.display = 'flex';
            const btn = document.getElementById('btn-extra');
            btn.classList.add('active');
            btn.innerHTML = '<i class="bi bi-dash-circle"></i> Rimuovi dettaglio extra';
        }
    });

    // Se l'AI ha scelto un Vestito, nascondi il bottom
    const bottomRow = document.getElementById('bottom-row');
    if (s.top && s.top.categoria === 'Vestito') {
        bottomRow.style.display = 'none';
        document.getElementById('sel-bottom').value = '';
        selected['bottom'] = null;
        const thumbBottom = document.getElementById('thumb-bottom');
        if (thumbBottom) thumbBottom.style.display = 'none';
    } else {
        bottomRow.style.display = 'flex';
    }

    updateCanvas();
}

function showStylistResult(s) {
    const body = document.getElementById('stylist-result-body');

    const renderCapo = (item, label) => {
        if (!item) return '';
        const emoji = categoryEmoji[item.categoria] || '🛍️';
        const img = item.foto_url
            ? `<img src="${escHtml(item.foto_url)}" style="width:52px;height:52px;object-fit:cover;border-radius:10px;">`
            : `<div style="width:52px;height:52px;border-radius:10px;background:var(--lavender);display:flex;align-items:center;justify-content:center;font-size:1.5rem;">${emoji}</div>`;
        return `
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px;">
                ${img}
                <div>
                    <div style="font-size:0.68rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:var(--muted);">${label}</div>
                    <div style="font-weight:600;font-size:0.88rem;">${escHtml(item.nome)}</div>
                    <div style="font-size:0.75rem;color:var(--muted);">${escHtml(item.colore || '')}</div>
                </div>
            </div>`;
    };

    body.innerHTML = `
        <div style="background:linear-gradient(135deg,var(--lavender),var(--soft-pink));border-radius:16px;padding:14px;margin-bottom:16px;">
            <p style="font-size:0.88rem;font-weight:500;color:#4a2c5a;margin:0;line-height:1.5;">
                💬 ${escHtml(s.messaggio)}
            </p>
        </div>
        <div style="padding:0 4px;">
            ${renderCapo(s.top, 'Top')}
            ${renderCapo(s.bottom, 'Bottom')}
            ${renderCapo(s.shoes, 'Footwear')}
            ${renderCapo(s.extra, 'Accent Piece')}
        </div>
    `;

    const modal = new bootstrap.Modal(document.getElementById('stylistResultModal'));
    modal.show();
}

// ── PROFILO UTENTE ────────────────────────────────────────────────────────────
function openProfileModal() {
    const modal = new bootstrap.Modal(document.getElementById('profileModal'));
    modal.show();
}

async function saveProfile() {
    const payload = {
        colore_capelli: document.getElementById('prof-capelli').value,
        colore_occhi: document.getElementById('prof-occhi').value,
        carnagione: document.getElementById('prof-carnagione').value,
        stile_preferito: document.getElementById('prof-stile').value,
    };

    if (!payload.colore_occhi || !payload.carnagione) {
        showToast('Compila almeno occhi e carnagione ✨', true);
        return;
    }

    const btn = document.getElementById('btn-save-profile');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Salvataggio…';

    try {
        const res = await fetch(`${API_BASE}/api/user/profile`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error();
        userProfile = payload;
        bootstrap.Modal.getInstance(document.getElementById('profileModal')).hide();
        showToast('Profilo salvato! ✨');
    } catch {
        showToast('Errore nel salvataggio del profilo', true);
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Salva il mio stile ✨';
    }
}

// ── TOGGLE EXTRA ──────────────────────────────────────────────────────────────
function toggleExtra() {
    extraVisible = !extraVisible;
    document.getElementById('extra-row').style.display = extraVisible ? 'flex' : 'none';
    const btn = document.getElementById('btn-extra');
    if (extraVisible) {
        btn.classList.add('active');
        btn.innerHTML = '<i class="bi bi-dash-circle"></i> Rimuovi dettaglio extra';
    } else {
        btn.classList.remove('active');
        btn.innerHTML = '<i class="bi bi-plus-circle"></i> Aggiungi un dettaglio extra';
        document.getElementById('sel-extra').value = '';
        selected.extra = null;
        document.getElementById('thumb-extra').style.display = 'none';
        updateCanvas();
    }
}

// ── SALVA OUTFIT ──────────────────────────────────────────────────────────────
async function saveOutfit() {
    if (!selected.top && !selected.bottom && !selected.footwear) {
        showToast('Seleziona almeno un capo', true);
        return;
    }
    lastSelectedIds = ['top', 'bottom', 'footwear', 'extra']
        .map(s => selected[s]).filter(id => id !== null);

    const payload = {
        id_top: selected.top,
        id_bottom: selected.bottom,
        id_shoes: selected.footwear,
        id_extra: selected.extra
    };

    const btn = document.getElementById('btn-save');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Salvataggio…';

    try {
        const res = await fetch(`${API_BASE}/save-outfit`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (res.status === 401) { window.location.href = '/'; return; }
        if (!res.ok) throw new Error();
        const modal = new bootstrap.Modal(document.getElementById('wearModal'));
        modal.show();
    } catch {
        showToast('Errore durante il salvataggio', true);
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Salva il Look 🌸';
    }
}

async function wearNow() {
    const btn = document.querySelector('#wearModal .btn[onclick="wearNow()"]');
    btn.disabled = true;
    btn.innerHTML = '✨ Aggiornamento…';
    try {
        const res = await fetch(`${API_BASE}/api/items/wear-outfit`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ item_ids: lastSelectedIds })
        });
        if (!res.ok) throw new Error();
        document.querySelector('#wearModal .modal-body').innerHTML = `
            <div class="text-center p-3">
                <h4 style="font-family:'Playfair Display',serif;color:#4a2c5a;">Ottima scelta! 💖</h4>
                <p>I tuoi capi sono stati aggiornati. ✨</p>
            </div>`;
        document.querySelector('#wearModal .modal-footer').style.display = 'none';
        setTimeout(() => { window.location.href = '/dashboard'; }, 2000);
    } catch {
        showToast("Errore durante l'aggiornamento", true);
        btn.disabled = false;
        btn.innerHTML = 'Sì, lo indosso ora! 💖';
    }
}

// ── GALLERY ───────────────────────────────────────────────────────────────────
async function openGallery() {
    const modal = new bootstrap.Modal(document.getElementById('outfitGalleryModal'));
    modal.show();

    const container = document.getElementById('outfit-gallery-container');
    const loader = document.getElementById('gallery-loader');
    const empty = document.getElementById('gallery-empty');
    container.innerHTML = '';
    loader.style.display = 'block';
    empty.style.display = 'none';

    try {
        const res = await fetch(`${API_BASE}/api/outfits`);
        if (!res.ok) throw new Error();
        const outfits = await res.json();
        loader.style.display = 'none';

        if (!outfits || outfits.length === 0) { empty.style.display = 'block'; return; }

        container.innerHTML = outfits.map(o => {
            const date = o.usato_il
                ? new Date(o.usato_il).toLocaleDateString('it-IT', { day: 'numeric', month: 'long' })
                : '—';
            const slots = ['items_top', 'items_bottom', 'items_shoes', 'items_extra'];
            const items = slots.map(s => o[s]).filter(it => it && it.nome);
            const collageHtml = items.map(it => {
                const emoji = categoryEmoji[it.categoria] || '🛍️';
                return it.foto_url
                    ? `<img src="${escHtml(it.foto_url)}" class="mini-img">`
                    : `<div class="mini-img" style="display:flex;align-items:center;justify-content:center;font-size:1.4rem;">${emoji}</div>`;
            }).join('');
            const names = items.map(it => it.nome).join(' + ') || 'Outfit';

            return `
                <div class="outfit-item-card" id="outfit-card-${o.id}">
                    <button class="btn-delete-outfit" onclick="deleteOutfit(${o.id})" title="Elimina">
                        <i class="bi bi-trash3-fill"></i>
                    </button>
                    <div class="outfit-date">${date}</div>
                    <div class="outfit-mini-collage">${collageHtml}</div>
                    <div class="outfit-names">${escHtml(names)}</div>
                </div>`;
        }).join('');
    } catch {
        loader.style.display = 'none';
        showToast('Impossibile caricare la galleria', true);
    }
}

async function deleteOutfit(id) {
    if (!confirm('Eliminare questo look?')) return;
    try {
        const res = await fetch(`${API_BASE}/api/outfits/${id}`, { method: 'DELETE' });
        if (!res.ok) throw new Error();
        showToast('Look eliminato 🌸');
        const card = document.getElementById(`outfit-card-${id}`);
        if (card) {
            card.style.opacity = '0'; card.style.transform = 'scale(0.9)';
            setTimeout(() => {
                card.remove();
                if (!document.getElementById('outfit-gallery-container').children.length)
                    document.getElementById('gallery-empty').style.display = 'block';
            }, 300);
        }
    } catch { showToast("Errore durante l'eliminazione", true); }
}

// ── HELPERS ───────────────────────────────────────────────────────────────────
function showToast(msg, isError = false) {
    const el = document.getElementById('toast');
    el.textContent = msg;
    el.style.background = isError ? '#c0304a' : '#2d2d2d';
    el.classList.add('show');
    setTimeout(() => el.classList.remove('show'), 2800);
}

function escHtml(str) {
    return String(str || '')
        .replace(/&/g, '&amp;').replace(/</g, '&lt;')
        .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}


// ── AI CHAT OUTFIT ────────────────────────────────────────────────────────────
let aiSuggestion = null;
let lastOccasione = '';
let useArmocromia = false;
let chatStep = 'armo_question';
let tempProfile = {};

function openAiChat() {
    try {
        // Reset stato
        aiSuggestion = null;
        lastOccasione = '';
        useArmocromia = false;
        chatStep = 'armo_question';
        tempProfile = {};

        const wrap = document.getElementById('ai-chat-wrap');
        if (!wrap) { console.error('ai-chat-wrap non trovato!'); return; }
        wrap.innerHTML = '';

        const actionsEl = document.getElementById('ai-actions');
        const inputEl = document.getElementById('ai-input-row');
        const chatInput = document.getElementById('ai-chat-input');
        if (!actionsEl || !inputEl || !chatInput) {
            console.error('Elementi modale mancanti:', { actionsEl, inputEl, chatInput });
            return;
        }

        actionsEl.style.display = 'none';
        inputEl.style.display = 'none';
        chatInput.value = '';

        // Prima domanda: vuoi armocromia?
        addBubble('Ciao! ✨ Sono la tua AI Stylist.<br>Vuoi che tenga conto della tua <strong>armocromia</strong> per scegliere i colori più adatti a te?', 'ai', true);
        showChoiceButtons([
            { label: '✨ Sì, look su misura!', value: 'si' },
            { label: '👗 No, procedi senza', value: 'no' },
        ], handleArmoChoice);

        const modalEl = document.getElementById('aiChatModal');
        if (!modalEl) { console.error('aiChatModal non trovato!'); return; }

        // Distruggi eventuale istanza precedente per evitare conflitti
        const existing = bootstrap.Modal.getInstance(modalEl);
        if (existing) existing.dispose();

        const modal = new bootstrap.Modal(modalEl, { backdrop: true, keyboard: true });
        modal.show();
    } catch (err) {
        console.error('Errore openAiChat:', err);
    }
}

async function handleArmoChoice(val) {
    removeChoiceButtons();
    if (val === 'no') {
        useArmocromia = false;
        addBubble('Perfetto! 👗', 'ai');
        goToOccasione();
        return;
    }
    useArmocromia = true;
    addBubble('Ottima scelta! ✨', 'ai');

    if (userProfile && userProfile.colore_occhi && userProfile.carnagione) {
        addBubble(
            `Ho trovato il tuo profilo: occhi <strong>${userProfile.colore_occhi}</strong>, carnagione <strong>${userProfile.carnagione}</strong>.<br>Vuoi usare questi dati o aggiornarli?`,
            'ai', true
        );
        showChoiceButtons([
            { label: '✅ Usa questi dati', value: 'usa' },
            { label: '✏️ Aggiorna', value: 'aggiorna' },
        ], async (v) => {
            removeChoiceButtons();
            if (v === 'usa') goToOccasione();
            else await startProfileCollection();
        });
    } else {
        addBubble('Prima volta con l\'armocromia! Ti faccio qualche domanda veloce 🌸', 'ai');
        await startProfileCollection();
    }
}

async function startProfileCollection() {
    tempProfile = {};
    addBubble('Di che colore sono i tuoi <strong>occhi</strong>? 👁️', 'ai', true);
    showChoiceButtons([
        { label: '💙 Azzurri', value: 'azzurri' },
        { label: '🔵 Blu', value: 'blu' },
        { label: '💚 Verdi', value: 'verdi' },
        { label: '🌰 Nocciola', value: 'nocciola' },
        { label: '☕ Marroni', value: 'marroni' },
        { label: '⚫ Neri', value: 'neri' },
        { label: '🩶 Grigi', value: 'grigi' },
    ], (v) => {
        removeChoiceButtons();
        tempProfile.colore_occhi = v;
        addBubble(v.charAt(0).toUpperCase() + v.slice(1), 'user');
        askCarnagione();
    });
}

function askCarnagione() {
    addBubble('E la tua <strong>carnagione</strong>? 🌸', 'ai', true);
    showChoiceButtons([
        { label: '🤍 Chiarissima', value: 'chiarissima' },
        { label: '🌸 Chiara', value: 'chiara' },
        { label: '🫒 Media/Olivastra', value: 'media' },
        { label: '🌻 Dorata', value: 'dorata' },
        { label: '🌑 Scura', value: 'scura' },
    ], (v) => {
        removeChoiceButtons();
        tempProfile.carnagione = v;
        addBubble(v.charAt(0).toUpperCase() + v.slice(1), 'user');
        askStile();
    });
}

function askStile() {
    addBubble('Preferisci un look <strong>monocromatico</strong> o <strong>mix coordinato</strong>? 🎨', 'ai', true);
    showChoiceButtons([
        { label: '☁️ Monocromatico', value: 'mono' },
        { label: '🎨 Mix Coordinato', value: 'mix' },
    ], async (v) => {
        removeChoiceButtons();
        tempProfile.stile_preferito = v;
        addBubble(v === 'mono' ? 'Monocromatico ☁️' : 'Mix Coordinato 🎨', 'user');
        await saveProfileFromChat(tempProfile);
        goToOccasione();
    });
}

async function saveProfileFromChat(data) {
    try {
        const res = await fetch(`${API_BASE}/api/user/profile`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (res.ok) {
            userProfile = { ...userProfile, ...data };
            addBubble('Profilo salvato! 🌸', 'ai');
        }
    } catch { }
}

function goToOccasione() {
    chatStep = 'occasione';
    const armoTxt = useArmocromia ? ' tenendo conto della tua armocromia' : '';
    addBubble(`Per quale occasione ti serve l'outfit${armoTxt}? 👗<br><small style="color:var(--muted);">es. Cena romantica, Ufficio, Weekend casual…</small>`, 'ai', true);
    document.getElementById('ai-input-row').style.display = 'flex';
    setTimeout(() => document.getElementById('ai-chat-input').focus(), 100);
}

function showChoiceButtons(options, callback) {
    const wrap = document.getElementById('ai-chat-wrap');
    const div = document.createElement('div');
    div.id = 'choice-buttons';
    div.style.cssText = 'display:flex;flex-wrap:wrap;gap:8px;padding:4px 0 8px;';
    options.forEach(opt => {
        const btn = document.createElement('button');
        btn.innerHTML = opt.label;
        btn.style.cssText = 'border:1.5px solid #d0c8f8;border-radius:50px;background:white;padding:8px 14px;font-size:0.82rem;font-weight:600;color:#2d1a5a;cursor:pointer;font-family:inherit;transition:all 0.15s;';
        btn.onmouseover = () => { btn.style.background = '#d0c8f8'; };
        btn.onmouseout = () => { btn.style.background = 'white'; };
        btn.onclick = () => callback(opt.value);
        div.appendChild(btn);
    });
    wrap.appendChild(div);
    scrollChat();
}

function removeChoiceButtons() {
    const el = document.getElementById('choice-buttons');
    if (el) el.remove();
}

async function sendAiMessage() {
    const input = document.getElementById('ai-chat-input');
    const occasione = input.value.trim();
    if (!occasione) return;

    lastOccasione = occasione;
    input.value = '';

    // Mostra messaggio utente
    addBubble(occasione, 'user');

    // Mostra typing indicator
    const typingId = addTyping();

    // Blocca input durante elaborazione
    document.getElementById('btn-send-ai').disabled = true;
    input.disabled = true;

    try {
        // Chiama l'API con l'occasione
        const res = await fetch(`${API_BASE}/api/stylist/suggest?occasione=${encodeURIComponent(occasione)}`);
        if (res.status === 401) { window.location.href = '/'; return; }
        if (!res.ok) throw new Error();
        const suggestion = await res.json();
        aiSuggestion = suggestion;

        removeTyping(typingId);
        showAiResult(suggestion, occasione);

    } catch {
        removeTyping(typingId);
        addBubble('Ops! Non riesco a generare l\'outfit al momento. Riprova! 🌸', 'ai');
    } finally {
        document.getElementById('btn-send-ai').disabled = false;
        input.disabled = false;
    }
}

function showAiResult(s, occasione) {
    const capi = [
        { label: 'Top', item: s.top },
        { label: 'Bottom', item: s.bottom },
        { label: 'Footwear', item: s.shoes },
        { label: 'Accent Piece', item: s.extra },
    ].filter(c => c.item);

    const capiHtml = capi.map(c => {
        const emoji = { Maglia: '👕', Pantaloni: '👖', Giacca: '🧥', Scarpe: '👟', Accessori: '👜', Vestito: '👗' }[c.item.categoria] || '🛍️';
        const thumb = c.item.foto_url
            ? `<div class="capo-thumb"><img src="${escHtml(c.item.foto_url)}" alt=""></div>`
            : `<div class="capo-thumb">${emoji}</div>`;
        return `
            <div class="capo-row">
                ${thumb}
                <div class="capo-detail">
                    <div class="capo-label">${c.label}</div>
                    <div class="capo-nome">${escHtml(c.item.nome)}</div>
                    <div class="capo-colore">${escHtml(c.item.colore || '')}</div>
                </div>
            </div>`;
    }).join('');

    const msgHtml = `
        <div style="margin-bottom:8px;">💬 <em>${escHtml(s.messaggio)}</em></div>
        ${capiHtml}`;

    addBubble(msgHtml, 'ai', true);

    // Nascondi input, mostra azioni
    document.getElementById('ai-input-row').style.display = 'none';
    document.getElementById('ai-actions').style.display = 'flex';

    scrollChat();
}

async function acceptAiOutfit() {
    if (!aiSuggestion) return;

    // Applica la selezione ai selettori
    applyAiSuggestion(aiSuggestion);

    // Chiudi modale chat
    bootstrap.Modal.getInstance(document.getElementById('aiChatModal')).hide();

    // Salva direttamente
    await saveOutfit();
}

async function regenAiOutfit() {
    if (!lastOccasione) return;

    // Raccogli gli ID dell'ultimo suggerimento per chiederne di diversi
    let excludeParam = "";
    if (aiSuggestion) {
        const ids = [
            aiSuggestion.top?.id,
            aiSuggestion.bottom?.id,
            aiSuggestion.shoes?.id,
            aiSuggestion.extra?.id
        ].filter(Boolean);
        if (ids.length > 0) excludeParam = `&exclude_ids=${ids.join(',')}`;
    }

    // Reset azioni, mostra typing
    document.getElementById('ai-actions').style.display = 'none';
    const typingId = addTyping();

    try {
        const res = await fetch(`${API_BASE}/api/stylist/suggest?occasione=${encodeURIComponent(lastOccasione)}${excludeParam}`);
        if (!res.ok) throw new Error();
        const suggestion = await res.json();
        aiSuggestion = suggestion;
        removeTyping(typingId);
        addBubble('Eccone un altro! 🔄', 'ai');
        showAiResult(suggestion, lastOccasione);
    } catch {
        removeTyping(typingId);
        addBubble('Errore nella rigenerazione. Riprova! 🌸', 'ai');
        document.getElementById('ai-actions').style.display = 'flex';
    }
}

// ── Chat helpers ──────────────────────────────────────────────────────────────
function addBubble(html, type, isHtml = false) {
    const wrap = document.getElementById('ai-chat-wrap');
    const div = document.createElement('div');
    div.className = `bubble ${type}`;
    if (isHtml) div.innerHTML = html;
    else div.textContent = html;
    wrap.appendChild(div);
    scrollChat();
    return div;
}

let typingCounter = 0;
function addTyping() {
    const wrap = document.getElementById('ai-chat-wrap');
    const id = `typing-${++typingCounter}`;
    const div = document.createElement('div');
    div.className = 'bubble ai';
    div.id = id;
    div.innerHTML = '<div class="typing-indicator"><span></span><span></span><span></span></div>';
    wrap.appendChild(div);
    scrollChat();
    return id;
}
function removeTyping(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}
function scrollChat() {
    const wrap = document.getElementById('ai-chat-wrap');
    setTimeout(() => { wrap.scrollTop = wrap.scrollHeight; }, 50);
}
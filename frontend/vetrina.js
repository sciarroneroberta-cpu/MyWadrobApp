let allItems = [];
let activeFilter = 'tutti';

// Rileva automaticamente se stiamo girando su file:// o tramite server
// Se file://, punta al server locale; se http://, usa percorsi relativi
const API_BASE = window.location.protocol === 'file:' ? 'http://localhost:3000' : '';

document.addEventListener('DOMContentLoaded', () => {
    fetchItems();
    setupFilters();

    // Reset form quando la modale si chiude
    document.getElementById('addItemModal').addEventListener('hidden.bs.modal', () => {
        ['nome', 'marca', 'colore', 'prezzo', 'immagine_url', 'categoria'].forEach(id => {
            document.getElementById(id).value = '';
        });
        deselectAllPills();
    });
});

// ── FETCH ──────────────────────────────────────────────
async function fetchItems() {
    showSkeleton(true);
    try {
        const response = await fetch(`${API_BASE}/api/items`);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        allItems = await response.json();
        renderFilters();
        renderVetrina(filterItems());
    } catch (err) {
        console.error('Errore fetch:', err);
        showSkeleton(false);
        document.getElementById('vetrina-container').innerHTML =
            `<div style="grid-column:1/-1;text-align:center;padding:2rem;color:#e05070;">
                <i class="bi bi-wifi-off" style="font-size:2rem;"></i>
                <p class="mt-2 mb-0">Errore nel caricamento. Riprova più tardi.</p>
             </div>`;
    }
}

// ── FILTER ─────────────────────────────────────────────
function renderFilters() {
    const wrap = document.getElementById('filter-wrap');
    const categories = [...new Set(allItems.map(i => i.categoria).filter(Boolean))];

    let html = `<button class="filter-pill ${activeFilter === 'tutti' ? 'active' : ''}" data-filter="tutti">Tutti</button>`;

    // Mostriamo le categorie base per default, più eventuali nuove
    const baseCategories = ['Maglia', 'Pantaloni', 'Vestito', 'Giacca', 'Scarpe', 'Accessori'];
    const allToDisplay = [...new Set([...baseCategories, ...categories])];

    allToDisplay.sort().forEach(cat => {
        const isActive = activeFilter === cat ? 'active' : '';
        html += `<button class="filter-pill ${isActive}" data-filter="${escHtml(cat)}">${escHtml(cat)}</button>`;
    });

    wrap.innerHTML = html;
    setupFilters();
}

function setupFilters() {
    document.querySelectorAll('.filter-pill').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.filter-pill').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            activeFilter = btn.dataset.filter;
            renderVetrina(filterItems());
        });
    });
}

function filterItems() {
    if (activeFilter === 'tutti') return allItems;
    return allItems.filter(i => i.categoria === activeFilter);
}

// ── RENDER ─────────────────────────────────────────────
function renderVetrina(items) {
    showSkeleton(false);
    const container = document.getElementById('vetrina-container');
    const emptyState = document.getElementById('empty-state');
    const countEl = document.getElementById('items-count');
    const subtitle = document.getElementById('header-subtitle');

    // aggiorna subtitle header
    subtitle.textContent = allItems.length === 0
        ? 'nessun capo ancora'
        : `${allItems.length} ${allItems.length === 1 ? 'capo' : 'capi'} nel guardaroba`;

    if (!items || items.length === 0) {
        container.innerHTML = '';
        emptyState.style.display = 'block';
        countEl.textContent = activeFilter !== 'tutti'
            ? `Nessun capo in questa categoria`
            : '';
        return;
    }

    emptyState.style.display = 'none';
    countEl.textContent = `${items.length} ${items.length === 1 ? 'capo' : 'capi'}${activeFilter !== 'tutti' ? ` · ${activeFilter}` : ''}`;

    const categoryEmoji = {
        'Maglia': '👕', 'Pantaloni': '👖', 'Giacca': '🧥',
        'Scarpe': '👟', 'Accessori': '👜', 'Vestito': '👗'
    };

    container.innerHTML = items.map(item => {
        const imgUrl = item.foto_url || '';
        const marca = item.marca || 'Senza marca';
        const emoji = categoryEmoji[item.categoria] || '🛍️';

        const imgHtml = imgUrl
            ? `<img class="card-img" src="${escHtml(imgUrl)}" alt="${escHtml(item.nome)}" onerror="this.style.display='none';this.nextElementSibling.style.display='flex';">
               <div class="img-placeholder" style="display:none;">${emoji}</div>`
            : `<div class="img-placeholder">${emoji}</div>`;

        return `
            <div class="item-card" data-id="${item.id}">
                ${imgHtml}
                <button class="btn-delete" onclick="deleteItem(${item.id}, event)" title="Elimina">
                    <i class="bi bi-trash3"></i>
                </button>
                <div class="card-info">
                    <div class="nome">${escHtml(item.nome)}</div>
                    <div class="marca">${escHtml(marca)}</div>
                    <span class="badge-categoria">${escHtml(item.categoria || '')}</span>
                </div>
            </div>
        `;
    }).join('');

    // Staggered entrance animation
    requestAnimationFrame(() => {
        container.querySelectorAll('.item-card').forEach((card, i) => {
            setTimeout(() => card.classList.add('visible'), i * 55);
        });
    });
}

// ── ADD ────────────────────────────────────────────────


async function addItem() {
    const nome = document.getElementById('nome').value.trim();
    let categoria = document.getElementById('categoria').value.trim();
    const colore = document.getElementById('colore').value.trim();

    if (categoria) {
        categoria = categoria.charAt(0).toUpperCase() + categoria.slice(1);
    }

    if (!nome || !categoria || !colore) {
        showToast('Compila i campi obbligatori (*)', true);
        return;
    }

    const payload = {
        wardrobe_id: 4,  // ID del guardaroba su Supabase
        nome,
        marca: document.getElementById('marca').value.trim() || null,
        categoria,
        colore,
        prezzo: parseFloat(document.getElementById('prezzo').value) || 0.0,
        foto_url: document.getElementById('immagine_url').value.trim() || null
    };

    const btn = document.getElementById('submitBtn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Salvataggio…';

    try {
        const res = await fetch(`${API_BASE}/items`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        bootstrap.Modal.getInstance(document.getElementById('addItemModal')).hide();
        showToast('Capo aggiunto ✨');
        await fetchItems();
    } catch (err) {
        console.error(err);
        showToast('Errore durante il salvataggio', true);
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Salva nel Guardaroba';
    }
}

let itemToDelete = null;

// ── DELETE ─────────────────────────────────────────────
function deleteItem(itemId, event) {
    event.stopPropagation();
    itemToDelete = itemId;
    const modal = new bootstrap.Modal(document.getElementById('deleteConfirmModal'));
    modal.show();

    // Gestione click sul tasto conferma della modale (una sola volta)
    const confirmBtn = document.getElementById('confirmDeleteBtn');
    confirmBtn.onclick = async () => {
        try {
            const res = await fetch(`${API_BASE}/items/${itemToDelete}`, { method: 'DELETE' });
            if (!res.ok) throw new Error(`HTTP ${res.status}`);

            // Rimuovi dalla lista locale
            allItems = allItems.filter(i => i.id !== itemToDelete);
            renderVetrina(filterItems());
            showToast('Capo e outfit rimossi');
            modal.hide();
        } catch (err) {
            console.error(err);
            showToast('Errore durante la rimozione', true);
        }
    };
}

// ── HELPERS ────────────────────────────────────────────
function showSkeleton(show) {
    document.getElementById('skeleton').style.display = show ? 'grid' : 'none';
}

function showToast(msg, isError = false) {
    const el = document.getElementById('toast');
    el.textContent = msg;
    el.style.background = isError ? '#c0304a' : '#2d2d2d';
    el.classList.add('show');
    setTimeout(() => el.classList.remove('show'), 2800);
}

function escHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

// ── CATEGORY PILLS ─────────────────────────────────────────────────────────────
function selectCat(nome, btn) {
    // Deseleziona tutte le pill e seleziona quella cliccata
    deselectAllPills();
    btn.classList.add('selected');
    // Metti il valore nell'input testo
    document.getElementById('categoria').value = nome;
}

function deselectAllPills() {
    document.querySelectorAll('.cat-pill').forEach(p => p.classList.remove('selected'));
}
// Rileva automaticamente se stiamo girando su file:// o tramite server
const API_BASE = window.location.protocol === 'file:' ? 'http://localhost:3000' : '';

document.addEventListener('DOMContentLoaded', () => {
    fetchItems();
});

async function fetchItems() {
    try {
        const response = await fetch(`${API_BASE}/api/items`);
        if (!response.ok) {
            throw new Error(`Errore HTTP: ${response.status}`);
        }
        const items = await response.json();

        renderValoreGuardaroba(items);
        renderUltimoCapo(items);
        renderVetrina(items);
    } catch (error) {
        console.error("Errore nel recupero dei capi:", error);
        const valoreEl = document.getElementById('valore-guardaroba-container');
        if (valoreEl) valoreEl.innerHTML = `<p class="text-danger small">Errore nel caricamento del valore.</p>`;
        document.getElementById('ultimo-capo-container').innerHTML =
            `<p class="text-danger">Errore nel caricamento dell'ultimo capo.</p>`;
        document.getElementById('vetrina-container').innerHTML =
            `<div class="col-12"><p class="text-danger">Errore nel caricamento della vetrina.</p></div>`;
    }
}

/**
 * Formatta un numero in stile italiano: 1.250,00 €
 */
function formatEuro(value) {
    return new Intl.NumberFormat('it-IT', {
        style: 'currency',
        currency: 'EUR',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(value);
}

/**
 * Calcola il valore totale e renderizza la card "Valore Guardaroba"
 */
function renderValoreGuardaroba(items) {
    const container = document.getElementById('valore-guardaroba-container');
    if (!container) return;

    const totalValue = items.reduce((sum, item) => sum + (item.prezzo || 0), 0);
    const totalFormatted = formatEuro(totalValue);
    const totalItems = items.length;

    container.innerHTML = `
        <div class="valore-card">
            <p class="valore-label">🌸 Valore del tuo splendore</p>
            <div class="valore-amount">${totalFormatted}</div>
            <p class="valore-sub">${totalItems} cap${totalItems === 1 ? 'o' : 'i'} nel tuo guardaroba</p>
        </div>
    `;
}

/**
 * Mostra l'ultimo capo inserito (primo della lista, già ordinata per created_at desc)
 */
function renderUltimoCapo(items) {
    const container = document.getElementById('ultimo-capo-container');

    if (!items || items.length === 0) {
        container.innerHTML = `<p class='text-muted'>Nessun capo presente nel guardaroba.</p>`;
        return;
    }

    // Capo usato più spesso
    const ultimoCapo = items.reduce((best, item) =>
        (item.volte_indossato || 0) > (best.volte_indossato || 0) ? item : best
        , items[0]);
    const imgUrl = ultimoCapo.foto_url || 'https://via.placeholder.com/300x300.png?text=No+Image';
    const marca = ultimoCapo.marca || 'Senza marca';
    const nome = ultimoCapo.nome || '';
    const categoria = ultimoCapo.categoria || '';

    const volte = ultimoCapo.volte_indossato || 0;
    container.innerHTML = `
        <div class="card custom-card bg-soft-pink mb-4">
            <img src="${imgUrl}" class="card-img-top card-img-custom" alt="Capo del Momento">
            <div class="card-body">
                <h5 class="card-title fw-bold">${nome}</h5>
                <p class="card-text text-dark">${marca} &mdash; ${categoria}</p>
                <p class="card-text small text-muted mt-1">Indossato ${volte} ${volte === 1 ? 'volta' : 'volte'} 👑</p>
            </div>
        </div>
    `;
}

/**
 * Mostra tutti i capi nella vetrina a griglia
 */
function renderVetrina(items) {
    const container = document.getElementById('vetrina-container');

    if (!items || items.length === 0) {
        container.innerHTML = `<div class="col-12"><p class='text-muted'>Il guardaroba è vuoto.</p></div>`;
        return;
    }

    let html = "";
    items.forEach(item => {
        const imgUrl = item.foto_url || 'https://via.placeholder.com/300x300.png?text=No+Image';
        const nome = item.nome || '';
        const marca = item.marca || 'Senza marca';
        const categoria = item.categoria || '';
        const prezzoStr = formatEuro(item.prezzo || 0);

        html += `
            <div class="col-6 col-md-4 mb-3">
                <div class="card custom-card h-100">
                    <img src="${imgUrl}" class="card-img-top card-img-custom" alt="${nome}">
                    <div class="card-body p-2">
                        <h6 class="card-title text-truncate mb-1 fw-bold">${nome}</h6>
                        <p class="card-text small text-muted mb-1">${marca}</p>
                        <span class="badge bg-lavender text-dark">${categoria}</span>
                        <p class="card-text small fw-bold mt-1 mb-0 price-tag">${prezzoStr}</p>
                    </div>
                </div>
            </div>
        `;
    });

    container.innerHTML = html;
}
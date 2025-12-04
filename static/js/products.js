// Configuration
const ITEMS_PER_PAGE = 10;
let currentPage = 1;
let products = [];
let filteredProducts = [];
let categories = new Set();
let charts = {}; // Pour stocker les instances de graphiques

// Éléments du DOM
const productsTableBody = document.getElementById('productsTableBody');
const pagination = document.getElementById('pagination');
const searchInput = document.getElementById('searchInput');
const categoryFilter = document.getElementById('categoryFilter');
const sortBy = document.getElementById('sortBy');

// Initialisation
document.addEventListener('DOMContentLoaded', async () => {
    try {
        await loadProducts();
        updateCategoryFilter();
        setupEventListeners();
    } catch (error) {
        console.error('Erreur lors de l\'initialisation:', error);
        showAlert('Une erreur est survenue lors du chargement des données', 'danger');
    }
});

// Mise à jour du filtre des catégories
function updateCategoryFilter() {
    if (!categoryFilter) return;
    
    // Sauvegarder la sélection actuelle
    const currentCategory = categoryFilter.value;
    
    // Vider et recréer les options
    categoryFilter.innerHTML = '<option value="">Toutes les catégories</option>';
    
    // Trier les catégories par ordre alphabétique
    const sortedCategories = Array.from(categories).sort();
    
    // Ajouter chaque catégorie comme une option
    sortedCategories.forEach(category => {
        const option = document.createElement('option');
        option.value = category;
        option.textContent = category;
        categoryFilter.appendChild(option);
    });
    
    // Restaurer la sélection si elle existe toujours
    if (currentCategory && categories.has(currentCategory)) {
        categoryFilter.value = currentCategory;
    }
}

// Mise à jour des statistiques
function updateAnalytics(analyticsData) {
    // Mettre à jour les cartes de statistiques si elles existent
    const statsContainer = document.getElementById('productStats');
    if (!statsContainer) return;
    
    statsContainer.innerHTML = `
        <div class="col-md-4 mb-4">
            <div class="card">
                <div class="card-body">
                    <h5 class="card-title">Produits</h5>
                    <h2 class="mb-0">${analyticsData.total_products || 0}</h2>
                </div>
            </div>
        </div>
        <div class="col-md-4 mb-4">
            <div class="card">
                <div class="card-body">
                    <h5 class="card-title">En rupture</h5>
                    <h2 class="text-danger mb-0">${analyticsData.out_of_stock || 0}</h2>
                </div>
            </div>
        </div>
        <div class="col-md-4 mb-4">
            <div class="card">
                <div class="card-body">
                    <h5 class="card-title">Stock faible</h5>
                    <h2 class="text-warning mb-0">${analyticsData.low_stock || 0}</h2>
                </div>
            </div>
        </div>
    `;
}

// Configuration des écouteurs d'événements
function setupEventListeners() {
    if (searchInput) {
        searchInput.addEventListener('input', debounce(handleSearch, 300));
    }
    if (categoryFilter) {
        categoryFilter.addEventListener('change', filterProducts);
    }
    if (sortBy) {
        sortBy.addEventListener('change', () => {
            currentPage = 1; // Réinitialiser à la première page lors du tri
            filterProducts();
        });
    }
}

// Gestion de la recherche avec debounce
function handleSearch() {
    currentPage = 1;
    filterProducts();
    
    // Mettre à jour l'URL avec les paramètres de recherche
    updateURL();
}

async function loadProducts() {
    try {
        showLoading(true);
        const [productsResponse, analyticsResponse] = await Promise.all([
            fetch('/api/products'),
            fetch('/api/products/analytics')
        ]);
        
        if (!productsResponse.ok) {
            throw new Error(`Erreur HTTP: ${productsResponse.status}`);
        }
        
        const productsResult = await productsResponse.json();
        
        if (productsResult.status === 'success') {
            // S'assurer que les prix sont des nombres
            products = productsResult.data.map(product => {
                // Extraire les catégories pour le filtre
                if (product.category) {
                    categories.add(product.category);
                }
                
                return {
                    ...product,
                    price: parseFloat(product.price) || 0,
                    stock: parseInt(product.stock) || 0
                };
            });
            
            // Mettre à jour les KPI et graphiques
            updateKPIs(products);
            createCategoryChart(products);
            createStockLevelsChart(products);
            
            // Mettre à jour les statistiques si disponibles
            if (analyticsResponse.ok) {
                const analyticsResult = await analyticsResponse.json();
                if (analyticsResult.status === 'success') {
                    updateAnalytics(analyticsResult.data);
                }
            }
            
            filterProducts();
        } else {
            throw new Error(productsResult.message || 'Erreur lors du chargement des produits');
        }
    } catch (error) {
        console.error('Erreur:', error);
        showAlert(`Erreur lors du chargement des produits: ${error.message}`, 'danger');
    } finally {
        showLoading(false);
    }
}

// Filtrage et tri des produits
function filterProducts() {
    const searchTerm = searchInput ? searchInput.value.toLowerCase() : '';
    const category = categoryFilter ? categoryFilter.value : '';
    const [sortField, sortOrder] = sortBy ? sortBy.value.split(':') : ['name', 'asc'];
    
    filteredProducts = products.filter(product => {
        // Vérifier si le produit correspond à la recherche
        const matchesSearch = !searchTerm || 
            (product.name && product.name.toLowerCase().includes(searchTerm)) ||
            (product.description && product.description.toLowerCase().includes(searchTerm));
        
        // Vérifier si le produit correspond à la catégorie sélectionnée
        const matchesCategory = !category || 
            (product.category && product.category === category);
        
        // Vérifier si le produit est en stock (si le filtre est activé)
        const inStockOnly = document.getElementById('inStockOnly') ? 
            document.getElementById('inStockOnly').checked : false;
        const matchesStock = !inStockOnly || (product.stock > 0);
            
        return matchesSearch && matchesCategory && matchesStock;
    });
    
    // Mettre à jour les KPI avec les produits filtrés
    updateKPIs(filteredProducts);
    
    // Tri
    filteredProducts.sort((a, b) => {
        let valA, valB;
        
        if (sortField === 'name') {
            valA = a.name ? a.name.toLowerCase() : '';
            valB = b.name ? b.name.toLowerCase() : '';
            return sortOrder === 'asc' ? 
                valA.localeCompare(valB) : 
                valB.localeCompare(valA);
        } else if (sortField === 'price') {
            valA = parseFloat(a.price) || 0;
            valB = parseFloat(b.price) || 0;
        } else if (sortField === 'stock') {
            valA = parseInt(a.stock) || 0;
            valB = parseInt(b.stock) || 0;
        } else {
            return 0;
        }
        
        return sortOrder === 'asc' ? valA - valB : valB - valA;
    });
    
    // Réinitialiser à la première page après filtrage
    currentPage = 1;
    renderProducts();
    renderPagination();
}

// Affichage des produits
function renderProducts() {
    if (!productsTableBody) return;
    
    const start = (currentPage - 1) * ITEMS_PER_PAGE;
    const paginatedProducts = filteredProducts.slice(start, start + ITEMS_PER_PAGE);
    
    if (filteredProducts.length === 0) {
        const noResultsMessage = searchInput && searchInput.value ? 
            'Aucun produit ne correspond à votre recherche' : 
            'Aucun produit trouvé';
            
        productsTableBody.innerHTML = `
            <tr>
                <td colspan="7" class="text-center py-4">
                    <i class="fas fa-search mb-2" style="font-size: 2rem; opacity: 0.5;"></i>
                    <p class="mb-0">${noResultsMessage}</p>
                    ${searchInput && searchInput.value ? 
                        '<button class="btn btn-link p-0 mt-2" onclick="document.getElementById(\'searchInput\').value=\'\'; filterProducts();">Réinitialiser la recherche</button>' : 
                        ''}
                </td>
            </tr>
        `;
        
        // Masquer la pagination s'il n'y a pas de résultats
        if (pagination) {
            pagination.style.display = 'none';
        }
        
        return;
    }
    
    // Afficher les produits
    productsTableBody.innerHTML = paginatedProducts.map(product => {
        const isLowStock = (product.stock || 0) > 0 && (product.stock || 0) < 10;
        const isOutOfStock = (product.stock || 0) <= 0;
        
        return `
            <tr class="${isOutOfStock ? 'table-danger' : isLowStock ? 'table-warning' : ''}">
                <td>
                    <div class="d-flex align-items-center">
                        ${product.imageUrl ? 
                            `<img src="${product.imageUrl}" alt="${product.name || ''}" class="me-2" style="width: 40px; height: 40px; object-fit: cover; border-radius: 4px;">` : 
                            '<div class="me-2 d-inline-flex align-items-center justify-content-center bg-light" style="width: 40px; height: 40px; border-radius: 4px;">' +
                            '<i class="fas fa-box text-muted"></i></div>'
                        }
                        <div>
                            <div class="fw-medium">${product.name || 'N/A'}</div>
                            ${product.sku ? `<small class="text-muted">${product.sku}</small>` : ''}
                        </div>
                    </div>
                </td>
                <td>${product.category || 'Non catégorisé'}</td>
                <td class="text-nowrap">${formatCurrency(parseFloat(product.price) || 0)}</td>
                <td>${parseInt(product.stock) || 0}</td>
                <td>${getStockStatusBadge(product.stock)}</td>
                <td class="text-nowrap">
                    <button class="btn btn-sm btn-outline-primary me-1" onclick="editProduct('${product._id}')" title="Modifier">
                        <i class="fas fa-edit"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('${product._id}')" title="Supprimer">
                        <i class="fas fa-trash"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-secondary ms-1" onclick="viewProductDetails('${product._id}')" title="Détails">
                        <i class="fas fa-eye"></i>
                    </button>
                </td>
            </tr>
        `;
    }).join('');
    
    // Afficher la pagination
    if (pagination) {
        pagination.style.display = 'flex';
    }
    
    // Mettre à jour le compteur de résultats
    updateResultsCounter();
    
    // Mettre à jour la pagination
    renderPagination();
}

// Mise à jour du compteur de résultats
function updateResultsCounter() {
    const resultsCounter = document.getElementById('resultsCounter');
    if (!resultsCounter) return;
    
    const total = filteredProducts.length;
    const start = total === 0 ? 0 : (currentPage - 1) * ITEMS_PER_PAGE + 1;
    const end = Math.min(currentPage * ITEMS_PER_PAGE, total);
    
    resultsCounter.textContent = `Affichage de ${start} à ${end} sur ${total} produit${total > 1 ? 's' : ''}`;
}

// Gestion de la pagination
function renderPagination() {
    if (!pagination) return;
    
    const totalPages = Math.ceil(filteredProducts.length / ITEMS_PER_PAGE);
    
    if (totalPages <= 1) {
        pagination.innerHTML = '';
        return;
    }
    
    let paginationHTML = `
        <li class="page-item ${currentPage === 1 ? 'disabled' : ''}">
            <a class="page-link" href="#" data-page="${currentPage - 1}" aria-label="Précédent">
                <i class="fas fa-chevron-left"></i>
            </a>
        </li>
    `;
    
    // Afficher la première page
    if (currentPage > 3) {
        paginationHTML += `
            <li class="page-item">
                <a class="page-link" href="#" data-page="1">1</a>
            </li>
        `;
        if (currentPage > 4) {
            paginationHTML += '<li class="page-item disabled"><span class="page-link">...</span></li>';
        }
    }
    
    // Afficher les pages autour de la page courante
    for (let i = Math.max(1, currentPage - 2); i <= Math.min(totalPages, currentPage + 2); i++) {
        paginationHTML += `
            <li class="page-item ${i === currentPage ? 'active' : ''}">
                <a class="page-link" href="#" data-page="${i}">${i}</a>
            </li>
        `;
    }
    
    // Afficher la dernière page
    if (currentPage < totalPages - 2) {
        if (currentPage < totalPages - 3) {
            paginationHTML += '<li class="page-item disabled"><span class="page-link">...</span></li>';
        }
        paginationHTML += `
            <li class="page-item">
                <a class="page-link" href="#" data-page="${totalPages}">${totalPages}</a>
            </li>
        `;
    }
    
    paginationHTML += `
        <li class="page-item ${currentPage === totalPages ? 'disabled' : ''}">
            <a class="page-link" href="#" data-page="${currentPage + 1}" aria-label="Suivant">
                <i class="fas fa-chevron-right"></i>
            </a>
        </li>
        <li class="page-item">
            <select class="form-select form-select-sm ms-2" id="itemsPerPage" style="width: auto; display: inline-block;">
                <option value="10" ${ITEMS_PER_PAGE === 10 ? 'selected' : ''}>10 par page</option>
                <option value="25" ${ITEMS_PER_PAGE === 25 ? 'selected' : ''}>25 par page</option>
                <option value="50" ${ITEMS_PER_PAGE === 50 ? 'selected' : ''}>50 par page</option>
                <option value="100" ${ITEMS_PER_PAGE === 100 ? 'selected' : ''}>100 par page</option>
            </select>
        </li>
    `;
    
    pagination.innerHTML = paginationHTML;
    
    // Ajouter les écouteurs d'événements pour la pagination
    pagination.querySelectorAll('.page-link').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const page = parseInt(e.target.closest('a').dataset.page);
            if (page >= 1 && page <= totalPages) {
                currentPage = page;
                updateURL();
                renderProducts();
                window.scrollTo({ top: 0, behavior: 'smooth' });
            }
        });
    });
    
    // Gérer le changement du nombre d'éléments par page
    const itemsPerPageSelect = document.getElementById('itemsPerPage');
    if (itemsPerPageSelect) {
        itemsPerPageSelect.addEventListener('change', (e) => {
            ITEMS_PER_PAGE = parseInt(e.target.value);
            currentPage = 1;
            localStorage.setItem('itemsPerPage', ITEMS_PER_PAGE);
            renderProducts();
        });
    }
}

// Mise à jour de l'URL avec les paramètres actuels
function updateURL() {
    const params = new URLSearchParams();
    
    if (searchInput && searchInput.value) {
        params.set('q', searchInput.value);
    }
    
    if (categoryFilter && categoryFilter.value) {
        params.set('category', categoryFilter.value);
    }
    
    if (sortBy && sortBy.value) {
        params.set('sort', sortBy.value);
    }
    
    if (currentPage > 1) {
        params.set('page', currentPage);
    }
    
    const newUrl = `${window.location.pathname}?${params.toString()}`;
    window.history.pushState({}, '', newUrl);
}

// Chargement des paramètres depuis l'URL
function loadFromURL() {
    const params = new URLSearchParams(window.location.search);
    
    if (params.has('q') && searchInput) {
        searchInput.value = params.get('q');
    }
    
    if (params.has('category') && categoryFilter) {
        categoryFilter.value = params.get('category');
    }
    
    if (params.has('sort') && sortBy) {
        sortBy.value = params.get('sort');
    }
    
    if (params.has('page')) {
        const page = parseInt(params.get('page'));
        if (!isNaN(page) && page > 0) {
            currentPage = page;
        }
    }
}

// Fonction utilitaire pour obtenir le badge d'état du stock
function getStockStatusBadge(stock) {
    // Vérifier si le montant est un nombre valide
    const stockNum = parseInt(stock);
    if (isNaN(stockNum)) {
        return '<span class="badge bg-secondary"><i class="fas fa-question-circle me-1"></i> Inconnu</span>';
    }
    
    if (stockNum === 0) {
        return '<span class="badge bg-danger"><i class="fas fa-times-circle me-1"></i> Rupture</span>';
    } else if (stockNum < 5) {
        return `<span class="badge bg-warning text-dark"><i class="fas fa-exclamation-triangle me-1"></i> Très bas (${stockNum})</span>`;
    } else if (stockNum < 10) {
        return `<span class="badge bg-warning text-dark"><i class="fas fa-exclamation-circle me-1"></i> Bas (${stockNum})</span>`;
    } else {
        return `<span class="badge bg-success"><i class="fas fa-check-circle me-1"></i> En stock (${stockNum})</span>`;
    }
}

// Formatage des devises
function formatCurrency(amount) {
    // Vérifier si le montant est un nombre valide
    const num = parseFloat(amount);
    if (isNaN(num)) {
        return '0,00 €';
    }
    
    // Arrondir à 2 décimales
    const rounded = Math.round(num * 100) / 100;
    
    // Formater avec séparateur de milliers et symbole euro
    return new Intl.NumberFormat('fr-FR', {
        style: 'currency',
        currency: 'EUR',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(rounded);
}

// Fonction pour afficher les détails d'un produit
function viewProductDetails(productId) {
    const product = products.find(p => p._id === productId);
    if (!product) return;
    
    // Créer le contenu du modal
    const modalContent = `
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">Détails du produit</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Fermer"></button>
                </div>
                <div class="modal-body">
                    <div class="row">
                        <div class="col-md-4">
                            ${product.imageUrl ? 
                                `<img src="${product.imageUrl}" alt="${product.name || ''}" class="img-fluid rounded">` : 
                                '<div class="text-center py-5 bg-light rounded">' +
                                '<i class="fas fa-box fa-4x text-muted mb-3"></i>' +
                                '<p class="mb-0">Aucune image</p></div>'
                            }
                        </div>
                        <div class="col-md-8">
                            <h4>${product.name || 'Sans nom'}</h4>
                            
                            <div class="mb-3">
                                <span class="badge bg-primary">${product.category || 'Non catégorisé'}</span>
                                ${getStockStatusBadge(product.stock)}
                            </div>
                            
                            <div class="mb-3">
                                <h5 class="text-primary">${formatCurrency(product.price || 0)}</h5>
                                <div class="text-muted">Prix unitaire TTC</div>
                            </div>
                            
                            <div class="mb-3">
                                <h6>Description</h6>
                                <p>${product.description || 'Aucune description disponible.'}</p>
                            </div>
                            
                            <div class="row">
                                <div class="col-md-6">
                                    <div class="card mb-3">
                                        <div class="card-body">
                                            <h6 class="card-subtitle mb-2 text-muted">Détails du stock</h6>
                                            <div>Quantité en stock: <strong>${product.stock || 0} unité(s)</strong></div>
                                            <div>Seuil d'alerte: <strong>10 unités</strong></div>
                                        </div>
                                    </div>
                                </div>
                                <div class="col-md-6">
                                    <div class="card">
                                        <div class="card-body">
                                            <h6 class="card-subtitle mb-2 text-muted">Informations</h6>
                                            <div>Référence: <strong>${product.sku || 'N/A'}</strong></div>
                                            <div>Ajouté le: <strong>${new Date(product.createdAt).toLocaleDateString('fr-FR')}</strong></div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Fermer</button>
                    <button type="button" class="btn btn-primary" onclick="editProduct('${product._id}');">
                        <i class="fas fa-edit me-1"></i> Modifier
                    </button>
                </div>
            </div>
        </div>
    `;
    
    // Créer ou mettre à jour le modal
    let modal = document.getElementById('productDetailsModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.className = 'modal fade';
        modal.id = 'productDetailsModal';
        modal.tabIndex = -1;
        modal.setAttribute('aria-hidden', 'true');
        document.body.appendChild(modal);
    }
    
    modal.innerHTML = modalContent;
    
    // Afficher le modal
    const modalInstance = new bootstrap.Modal(modal);
    modalInstance.show();
}

// Initialiser les tooltips Bootstrap
document.addEventListener('DOMContentLoaded', () => {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
});

// Mise à jour des KPI
function updateKPIs(products) {
    const totalProducts = products.length;
    const outOfStock = products.filter(p => p.stock <= 0).length;
    const lowStock = products.filter(p => p.stock > 0 && p.stock < 10).length;
    const stockValue = products.reduce((sum, p) => sum + (p.price * p.stock), 0);

    // Mettre à jour les éléments du DOM
    const updateElement = (id, value) => {
        const el = document.getElementById(id);
        if (el) el.textContent = value;
    };

    updateElement('total-products', totalProducts.toLocaleString());
    updateElement('out-of-stock', outOfStock.toLocaleString());
    updateElement('low-stock', lowStock.toLocaleString());
    updateElement('stock-value', formatCurrency(stockValue));
}

// Créer le graphique des catégories
function createCategoryChart(products) {
    const ctx = document.getElementById('category-chart');
    if (!ctx) return;

    // Compter les produits par catégorie
    const categories = {};
    products.forEach(product => {
        const category = product.category || 'Non catégorisé';
        categories[category] = (categories[category] || 0) + 1;
    });

    // Préparer les données pour le graphique
    const labels = Object.keys(categories);
    const data = Object.values(categories);

    // Couleurs pour les catégories
    const backgroundColors = [
        'rgba(78, 115, 223, 0.8)',
        'rgba(28, 200, 138, 0.8)',
        'rgba(54, 185, 204, 0.8)',
        'rgba(246, 194, 62, 0.8)',
        'rgba(231, 74, 59, 0.8)',
        'rgba(90, 92, 105, 0.8)'
    ];

    // Détruire le graphique existant s'il existe
    if (charts.categoryChart) {
        charts.categoryChart.destroy();
    }

    // Créer le nouveau graphique
    charts.categoryChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: backgroundColors,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.raw || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = Math.round((value / total) * 100);
                            return `${label}: ${value} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}

// Créer le graphique des niveaux de stock
function createStockLevelsChart(products) {
    const ctx = document.getElementById('stock-levels-chart');
    if (!ctx) return;

    // Compter les produits par niveau de stock
    const stockLevels = [
        { label: 'Rupture', min: -Infinity, max: 0, color: 'rgba(231, 74, 59, 0.8)' },
        { label: 'Très bas (1-5)', min: 1, max: 5, color: 'rgba(246, 194, 62, 0.8)' },
        { label: 'Bas (6-20)', min: 6, max: 20, color: 'rgba(54, 185, 204, 0.8)' },
        { label: 'Moyen (21-100)', min: 21, max: 100, color: 'rgba(28, 200, 138, 0.8)' },
        { label: 'Bon (>100)', min: 101, max: Infinity, color: 'rgba(78, 115, 223, 0.8)' }
    ];

    const data = stockLevels.map(level => 
        products.filter(p => p.stock > level.min && p.stock <= level.max).length
    );
    const labels = stockLevels.map(level => level.label);
    const backgroundColors = stockLevels.map(level => level.color);

    // Détruire le graphique existant s'il existe
    if (charts.stockLevelsChart) {
        charts.stockLevelsChart.destroy();
    }

    // Créer le nouveau graphique
    charts.stockLevelsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Nombre de produits',
                data: data,
                backgroundColor: backgroundColors,
                borderColor: backgroundColors.map(c => c.replace('0.8', '1')),
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    }
                }
            },
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.parsed.y} produits`;
                        }
                    }
                }
            }
        }
    });
}

// Exporter les données en CSV
function exportToCSV() {
    if (filteredProducts.length === 0) {
        showAlert('Aucune donnée à exporter', 'warning');
        return;
    }

    // Préparer les en-têtes
    const headers = ['ID', 'Nom', 'Catégorie', 'Prix', 'Stock', 'Statut'];
    
    // Préparer les lignes de données
    const rows = filteredProducts.map(product => [
        product._id || '',
        `"${(product.name || '').replace(/"/g, '""')}"`,
        `"${(product.category || '').replace(/"/g, '""')}"`,
        (product.price || 0).toFixed(2).replace('.', ','),
        product.stock || 0,
        product.stock <= 0 ? 'Rupture' : (product.stock < 10 ? 'Stock bas' : 'En stock')
    ]);

    // Créer le contenu CSV
    const csvContent = [
        headers.join(';'),
        ...rows.map(row => row.join(';'))
    ].join('\n');

    // Créer un objet Blob avec le contenu CSV
    const blob = new Blob(["\uFEFF" + csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);

    // Créer un lien de téléchargement
    const link = document.createElement('a');
    link.href = url;
    link.download = `produits_${new Date().toISOString().split('T')[0]}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// Exposer les fonctions au scope global pour le débogage
window.productsManager = {
    loadProducts,
    filterProducts,
    renderProducts,
    renderPagination,
    viewProductDetails,
    updateKPIs,
    createCategoryChart,
    createStockLevelsChart,
    exportToCSV
};

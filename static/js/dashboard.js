// Configuration globale pour les graphiques
Chart.defaults.font.family = "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif";
Chart.defaults.color = '#6c757d';

document.addEventListener('DOMContentLoaded', function() {
    // Initialisation du tableau de bord
    initDashboard();
    
    // Actualisation automatique toutes les 5 minutes
    setInterval(initDashboard, 300000);
});

async function initDashboard() {
    try {
        // Mettre à jour l'heure de dernière actualisation
        updateLastUpdateTime();
        
        // Charger les données
        await Promise.all([
            loadSalesData(),
            loadEmployeesData()
        ]);
        
    } catch (error) {
        console.error('Erreur lors du chargement du tableau de bord:', error);
        showAlert('Une erreur est survenue lors du chargement des données', 'danger');
    }
}

async function loadSalesData() {
    try {
        const response = await fetch('/api/sales/summary');
        if (!response.ok) {
            throw new Error('Erreur lors du chargement des données de vente');
        }
        
        const result = await response.json();
        if (result.status !== 'success') {
            throw new Error(result.message || 'Erreur inconnue');
        }
        
        const data = result.data;
        
        // Mettre à jour les KPI
        updateKPIs(data);
        
        // Mettre à jour les graphiques
        updateSalesTrendChart(data.sales_trend);
        updateTopProductsChart(data.top_products);
        updateCouponUsageChart(data.coupon_usage);
        updateStoreStatsChart(data.store_stats);
        
    } catch (error) {
        console.error('Erreur lors du chargement des données de vente:', error);
        throw error;
    }
}

async function loadEmployeesData() {
    try {
        const response = await fetch('/api/employees');
        if (!response.ok) {
            throw new Error('Erreur lors du chargement des employés');
        }
        
        const result = await response.json();
        if (result.status !== 'success') {
            throw new Error(result.message || 'Erreur inconnue');
        }
        
        updateEmployeesTable(result.data);
        
    } catch (error) {
        console.error('Erreur lors du chargement des employés:', error);
        throw error;
    }
}

function updateKPIs(data) {
    // Mise à jour des cartes KPI
    document.getElementById('total-sales').textContent = data.total_sales.toLocaleString();
    document.getElementById('total-revenue').textContent = formatCurrency(data.total_revenue);
    document.getElementById('unique-customers').textContent = data.unique_customers.toLocaleString();
    
    // Calcul du panier moyen
    const avgOrderValue = data.total_sales > 0 ? data.total_revenue / data.total_sales : 0;
    document.getElementById('avg-order-value').textContent = formatCurrency(avgOrderValue);
    
    // Mise à jour de la date de dernière actualisation
    updateLastUpdateTime();
}

function updateSalesTrendChart(salesTrend) {
    const ctx = document.getElementById('sales-trend-chart').getContext('2d');
    
    // Détruire le graphique existant s'il existe
    if (window.salesTrendChart) {
        window.salesTrendChart.destroy();
    }
    
    const labels = salesTrend.map(item => item.date);
    const salesData = salesTrend.map(item => item.total_sales);
    const revenueData = salesTrend.map(item => item.total_revenue);
    
    window.salesTrendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Nombre de ventes',
                    data: salesData,
                    borderColor: 'rgba(54, 162, 235, 1)',
                    backgroundColor: 'rgba(54, 162, 235, 0.1)',
                    borderWidth: 2,
                    tension: 0.3,
                    yAxisID: 'y',
                    fill: true
                },
                {
                    label: 'Chiffre d\'affaires (€)',
                    data: revenueData,
                    borderColor: 'rgba(75, 192, 192, 1)',
                    backgroundColor: 'rgba(75, 192, 192, 0.1)',
                    borderWidth: 2,
                    tension: 0.3,
                    yAxisID: 'y1',
                    fill: true
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Évolution des ventes',
                    font: {
                        size: 16
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            let label = context.dataset.label || '';
                            if (label) {
                                label += ': ';
                            }
                            if (context.parsed.y !== null) {
                                if (context.dataset.yAxisID === 'y1') {
                                    label += formatCurrency(context.parsed.y);
                                } else {
                                    label += context.parsed.y.toLocaleString();
                                }
                            }
                            return label;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        display: false
                    }
                },
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    title: {
                        display: true,
                        text: 'Nombre de ventes'
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    title: {
                        display: true,
                        text: 'Chiffre d\'affaires (€)'
                    },
                    grid: {
                        drawOnChartArea: false
                    }
                }
            }
        }
    });
}

function updateTopProductsChart(products) {
    const ctx = document.getElementById('top-products-chart').getContext('2d');
    
    // Détruire le graphique existant s'il existe
    if (window.topProductsChart) {
        window.topProductsChart.destroy();
    }
    
    // Trier les produits par chiffre d'affaires décroissant
    const sortedProducts = [...products].sort((a, b) => b.revenue - a.revenue);
    
    window.topProductsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: sortedProducts.map(p => p.name),
            datasets: [{
                label: 'Chiffre d\'affaires (€)',
                data: sortedProducts.map(p => p.revenue),
                backgroundColor: 'rgba(54, 162, 235, 0.7)',
                borderColor: 'rgba(54, 162, 235, 1)',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: 'Top 5 des produits par CA',
                    font: {
                        size: 16
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const product = sortedProducts[context.dataIndex];
                            return [
                                `Produit: ${product.name}`,
                                `Quantité vendue: ${product.quantity.toLocaleString()}`,
                                `CA: ${formatCurrency(product.revenue)}`
                            ];
                        }
                    }
                },
                legend: {
                    display: false
                }
            },
            scales: {
                x: {
                    grid: {
                        display: false
                    }
                },
                y: {
                    beginAtZero: true,
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    },
                    ticks: {
                        callback: function(value) {
                            return formatCurrency(value);
                        }
                    }
                }
            }
        }
    });
}

function updateCouponUsageChart(couponData) {
    const ctx = document.getElementById('coupon-usage-chart').getContext('2d');
    
    // Détruire le graphique existant s'il existe
    if (window.couponUsageChart) {
        window.couponUsageChart.destroy();
    }
    
    // Préparer les données pour le graphique
    const labels = couponData.map(item => item.coupon_used === 'true' ? 'Avec coupon' : 'Sans coupon');
    const data = couponData.map(item => item.count);
    const revenues = couponData.map(item => item.revenue);
    
    // Couleurs pour les segments
    const backgroundColors = [
        'rgba(75, 192, 192, 0.7)',
        'rgba(255, 99, 132, 0.7)'
    ];
    
    window.couponUsageChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: backgroundColors,
                borderColor: '#fff',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: 'Utilisation des coupons',
                    font: {
                        size: 16
                    }
                },
                legend: {
                    position: 'bottom'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.raw || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = Math.round((value / total) * 100);
                            const revenue = revenues[context.dataIndex];
                            
                            return [
                                `${label}: ${value.toLocaleString()} commandes (${percentage}%)`,
                                `Chiffre d'affaires: ${formatCurrency(revenue)}`
                            ];
                        }
                    }
                }
            }
        }
    });
}

function updateStoreStatsChart(storeStats) {
    const ctx = document.getElementById('store-stats-chart').getContext('2d');
    
    // Détruire le graphique existant s'il existe
    if (window.storeStatsChart) {
        window.storeStatsChart.destroy();
    }
    
    // Trier les magasins par chiffre d'affaires décroissant
    const sortedStores = [...storeStats].sort((a, b) => b.total_revenue - a.total_revenue);
    
    window.storeStatsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: sortedStores.map(s => s.store),
            datasets: [
                {
                    label: 'Chiffre d\'affaires (€)',
                    data: sortedStores.map(s => s.total_revenue),
                    backgroundColor: 'rgba(153, 102, 255, 0.7)',
                    borderColor: 'rgba(153, 102, 255, 1)',
                    borderWidth: 1,
                    yAxisID: 'y'
                },
                {
                    label: 'Nombre de ventes',
                    data: sortedStores.map(s => s.total_sales),
                    backgroundColor: 'rgba(255, 159, 64, 0.7)',
                    borderColor: 'rgba(255, 159, 64, 1)',
                    borderWidth: 1,
                    yAxisID: 'y1',
                    type: 'line'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: 'Performance par magasin',
                    font: {
                        size: 16
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            let label = context.dataset.label || '';
                            if (label) {
                                label += ': ';
                            }
                            if (context.parsed.y !== null) {
                                if (context.dataset.yAxisID === 'y') {
                                    label += formatCurrency(context.parsed.y);
                                } else {
                                    label += context.parsed.y.toLocaleString();
                                }
                            }
                            return label;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        display: false
                    }
                },
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    title: {
                        display: true,
                        text: 'Chiffre d\'affaires (€)'
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    },
                    ticks: {
                        callback: function(value) {
                            return formatCurrency(value, 0);
                        }
                    }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    title: {
                        display: true,
                        text: 'Nombre de ventes'
                    },
                    grid: {
                        drawOnChartArea: false
                    }
                }
            }
        }
    });
}

function updateEmployeesTable(employees) {
    const tbody = document.getElementById('employees-tbody');
    if (!tbody) return;
    
    // Trier les employés par ancienneté décroissante
    const sortedEmployees = [...employees].sort((a, b) => (b.anciennete || 0) - (a.anciennete || 0));
    
    tbody.innerHTML = sortedEmployees.map(emp => `
        <tr>
            <td>${emp.nom || 'N/A'}</td>
            <td>${emp.prenom || 'N/A'}</td>
            <td>${emp.ville || 'N/A'}</td>
            <td>${emp.anciennete ? emp.anciennete + ' ans' : 'N/A'}</td>
            <td>${emp.code_postal || 'N/A'}</td>
        </tr>
    `).join('');
}

function updateLastUpdateTime() {
    const now = new Date();
    const timeString = now.toLocaleTimeString('fr-FR', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
    const dateString = now.toLocaleDateString('fr-FR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric'
    });
    
    const lastUpdateElement = document.getElementById('last-update');
    if (lastUpdateElement) {
        lastUpdateElement.textContent = `Dernière mise à jour: ${dateString} à ${timeString}`;
    }
}

function formatCurrency(amount, decimals = 2) {
    return new Intl.NumberFormat('fr-FR', {
        style: 'currency',
        currency: 'EUR',
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
    }).format(amount);
}

function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.role = 'alert';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    const container = document.querySelector('.container-fluid');
    if (container) {
        container.prepend(alertDiv);
        
        // Supprimer l'alerte après 5 secondes
        setTimeout(() => {
            alertDiv.remove();
        }, 5000);
    }
}

// Exporter les fonctions pour les rendre accessibles depuis la console
window.dashboard = {
    initDashboard,
    loadSalesData,
    loadEmployeesData,
    updateKPIs,
    updateSalesTrendChart,
    updateTopProductsChart,
    updateCouponUsageChart,
    updateStoreStatsChart,
    updateEmployeesTable,
    updateLastUpdateTime,
    formatCurrency,
    showAlert
};
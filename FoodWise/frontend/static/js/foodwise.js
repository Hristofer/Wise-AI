const state = { products: [], shopping: [], recipes: [], forecast: [], expiring: [], expired: [] };
const $ = (selector) => document.querySelector(selector);
const money = (value) => new Intl.NumberFormat('en-NL', { style: 'currency', currency: 'EUR' }).format(value || 0);
const icons = { Dairy: '🥛', 'Meat & Fish': '🍗', Vegetables: '🥬', Fruit: '🍎', Bakery: '🍞', 'Grains & Pasta': '🍝', Drinks: '🧃', 'Frozen Food': '🧊', Other: '🛒' };

async function api(url, options = {}) {
  const response = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...options });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Something went wrong.');
  return data;
}
function notify(message) {
  const toast = $('#toast'); toast.textContent = message; toast.hidden = false;
  clearTimeout(notify.timer); notify.timer = setTimeout(() => { toast.hidden = true; }, 2800);
}
function showPage(name) {
  document.querySelectorAll('.page').forEach(page => page.classList.toggle('active', page.id === `page-${name}`));
  document.querySelectorAll('.nav-item').forEach(button => button.classList.toggle('active', button.dataset.page === name));
  const titles = { dashboard: 'Good morning 👋', kitchen: 'My Kitchen', forecast: 'AI Consumption Forecast', shopping: 'Shopping List', waste: 'Food Waste Prevention', meals: 'Smart Meal Planner' };
  $('#page-title').textContent = titles[name] || 'FoodWise AI';
  if (name === 'meals') loadRecipes();
}
async function loadState() {
  const data = await api('/api/state');
  Object.assign(state, { products: data.products, shopping: data.shopping, recipes: data.recipes, forecast: data.forecast.forecasts, expiring: data.expiring, expired: data.expired });
  renderAll(data.summary);
}
function daysUntil(value) {
  if (!value) return null;
  const today = new Date(); today.setHours(0,0,0,0);
  return Math.ceil((new Date(`${value}T00:00:00`) - today) / 86400000);
}
function renderAll(summary) {
  $('#stat-products').textContent = summary.productCount;
  $('#stat-expiring').textContent = summary.expiringCount;
  $('#stat-value').textContent = money(summary.estimatedValue);
  $('#stat-expired').textContent = summary.expiredCount;
  renderProducts(); renderDashboardForecast(); renderExpiring(); renderForecast(); renderShopping(); renderWaste();
}
function renderProducts() {
  const search = ($('#product-search')?.value || '').toLowerCase();
  const category = $('#category-filter')?.value || 'all';
  const products = state.products.filter(p => p.name.toLowerCase().includes(search) && (category === 'all' || p.category === category));
  $('#product-grid').innerHTML = products.length ? products.map(p => `
    <article class="product-card"><div class="product-card-top"><div class="product-emoji">${icons[p.category] || '🛒'}</div><div class="product-actions"><button class="icon-btn" data-consume="${p.id}" aria-label="Log consumption for ${p.name}">−</button><button class="icon-btn" data-edit="${p.id}" aria-label="Edit ${p.name}">✎</button><button class="icon-btn" data-delete="${p.id}" aria-label="Delete ${p.name}">×</button></div></div>
    <h3>${escapeHtml(p.name)}</h3><div class="product-category">${escapeHtml(p.category)}</div><div class="quantity-line"><strong>${Number(p.quantity).toLocaleString('en-NL')}</strong><span>${escapeHtml(p.unit)} available</span></div><div class="product-bottom"><span>${money(p.price)} / item</span><span class="expiry-label">${p.expiry_date ? `Best before ${formatDate(p.expiry_date)}` : 'No expiry date'}</span></div></article>`).join('') : '<div class="empty-state"><strong>No products found</strong>Add a product or change your search.</div>';
}
function renderDashboardForecast() {
  const rows = state.forecast.filter(x => x.status === 'ok').slice(0, 5);
  $('#dashboard-forecast').innerHTML = rows.length ? rows.map(row => `<div class="mini-row"><span>${escapeHtml(row.name)}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, row.predictedDemand / Math.max(row.stock, row.predictedDemand, 1) * 100)}%"></div></div><b>${row.predictedDemand}</b></div>`).join('') : '<div class="empty-state">Add at least three weeks of consumption history to see forecasts.</div>';
}
function renderExpiring() {
  const list = state.expiring.slice(0, 4);
  $('#dashboard-expiring').innerHTML = list.length ? list.map(p => `<div class="expiring-item"><div class="food-dot">${icons[p.category] || '🥗'}</div><div><strong>${escapeHtml(p.name)}</strong><small>${Number(p.quantity)} ${escapeHtml(p.unit)} left</small></div><span class="days-tag">${daysUntil(p.expiry_date) === 0 ? 'Today' : `${daysUntil(p.expiry_date)} days`}</span></div>`).join('') : '<div class="empty-state">Nothing is expiring soon. Nice work!</div>';
}
function renderForecast() {
  $('#forecast-list').innerHTML = state.forecast.map(row => `<article class="forecast-card"><div class="forecast-product"><strong>${escapeHtml(row.name)}</strong><small>${row.status === 'ok' ? 'Based on your consumption history' : 'More history needed'}</small></div><div class="forecast-metric"><small>Current quantity</small><strong>${Number(row.stock).toLocaleString('en-NL')}</strong></div><div class="forecast-metric"><small>Predicted 7-day use</small><strong>${row.predictedDemand === null ? '—' : row.predictedDemand}</strong></div>${row.status === 'ok' ? `<span class="risk risk-${row.risk}">${row.risk} RISK</span>` : '<span class="insufficient">Needs 3+ weeks of data</span>'}</article>`).join('') || '<div class="empty-state">Add products to start your forecast.</div>';
}
function renderShopping() {
  const open = state.shopping.filter(item => !item.done).length;
  $('#shopping-count').textContent = `${open} items remaining`;
  $('#shopping-list').innerHTML = state.shopping.length ? state.shopping.map(item => `<div class="shopping-row ${item.done ? 'done' : ''}"><input type="checkbox" data-toggle-shopping="${item.id}" ${item.done ? 'checked disabled' : ''}><span class="shopping-name">${escapeHtml(item.name)}</span><small>${Number(item.quantity)} ${escapeHtml(item.unit)} · ${escapeHtml(item.source)}</small><button class="icon-btn" data-remove-shopping="${item.id}" aria-label="Remove ${escapeHtml(item.name)}">×</button></div>`).join('') : '<div class="empty-state"><strong>Your list is clear</strong>Add an item or generate recommendations with AI.</div>';
}
function renderWaste() {
  $('#waste-expiring-count').textContent = state.expiring.length;
  $('#waste-expired-count').textContent = state.expired.length;
  const products = [...state.expired.map(p => ({...p, expired: true})), ...state.expiring];
  $('#waste-list').innerHTML = products.length ? products.map(p => `<div class="waste-row"><div class="food-dot">${icons[p.category] || '🥗'}</div><div><strong>${escapeHtml(p.name)}</strong><small>${Number(p.quantity)} ${escapeHtml(p.unit)} · ${p.expiry_date ? formatDate(p.expiry_date) : ''}</small></div><span class="waste-status">${p.expired ? 'Expired' : daysUntil(p.expiry_date) === 0 ? 'Expires today' : `${daysUntil(p.expiry_date)} days left`}</span></div>`).join('') : '<div class="empty-state"><strong>All clear!</strong>No products need urgent attention.</div>';
}
async function loadRecipes() {
  const data = await api('/api/recipes');
  $('#recipe-grid').innerHTML = data.recipes.map(recipe => `<article class="recipe-card"><div class="recipe-icon">🍽️</div><h3>${escapeHtml(recipe.name)}</h3><p>${escapeHtml(recipe.description)}</p><div class="match-line"><span>Ingredient match</span><strong>${recipe.match}%</strong></div><div class="bar-track"><div class="bar-fill" style="width:${recipe.match}%"></div></div><div class="ingredient-list" style="margin-top:12px">${recipe.available.map(x => `<span class="ingredient">✓ ${escapeHtml(x)}</span>`).join('')}${recipe.missing.map(x => `<span class="ingredient missing">＋ ${escapeHtml(x)}</span>`).join('')}</div><details><summary>View simple recipe</summary><p>${escapeHtml(recipe.instructions)}</p>${recipe.missing.length ? `<button class="text-link" data-add-missing="${escapeHtml(recipe.missing.join(','))}">Add missing ingredients to list →</button>` : ''}</details></article>`).join('');
}
function formatDate(value) { return new Date(`${value}T00:00:00`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }); }
function escapeHtml(value) { return String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[char])); }
function openProductDialog(product = null) {
  $('#product-form').reset(); $('#edit-product-id').value = product?.id || '';
  $('#product-modal-title').textContent = product ? 'Edit product' : 'Add a product';
  $('#product-name').value = product?.name || ''; $('#product-category').value = product?.category || 'Dairy';
  $('#product-quantity').value = product?.quantity ?? 1; $('#product-unit').value = product?.unit || 'pcs';
  $('#product-price').value = product?.price ?? 0; $('#product-expiry').value = product?.expiry_date || '';
  $('#product-dialog').showModal();
}

// Navigation buttons and links
 document.querySelectorAll('[data-page]').forEach(button => button.addEventListener('click', () => showPage(button.dataset.page)));
 document.querySelectorAll('[data-go]').forEach(button => button.addEventListener('click', () => showPage(button.dataset.go)));
 $('#today-date').textContent = new Date().toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });
 $('#open-add-product').addEventListener('click', () => openProductDialog());
 $('#close-product-dialog').addEventListener('click', () => $('#product-dialog').close());
 $('#cancel-product').addEventListener('click', () => $('#product-dialog').close());
 $('#product-search').addEventListener('input', renderProducts); $('#category-filter').addEventListener('change', renderProducts);

$('#product-form').addEventListener('submit', async event => {
  event.preventDefault();
  const id = $('#edit-product-id').value;
  const data = { name: $('#product-name').value, category: $('#product-category').value, quantity: $('#product-quantity').value, unit: $('#product-unit').value, price: $('#product-price').value, expiry_date: $('#product-expiry').value };
  try { await api(id ? `/api/products/${id}` : '/api/products', { method: id ? 'PUT' : 'POST', body: JSON.stringify(data) }); $('#product-dialog').close(); await loadState(); notify(id ? 'Product updated.' : 'Product added to your kitchen.'); }
  catch (error) { notify(error.message); }
});
$('#product-grid').addEventListener('click', async event => {
  const edit = event.target.closest('[data-edit]'); const remove = event.target.closest('[data-delete]'); const consume = event.target.closest('[data-consume]');
  if (consume) {
    const product = state.products.find(p => p.id === Number(consume.dataset.consume));
    const amount = prompt(`How much ${product.unit} of ${product.name} did you use this week?`);
    if (amount !== null && amount.trim() !== '') { try { await api(`/api/products/${product.id}/consumption`, { method: 'POST', body: JSON.stringify({ amount }) }); await loadState(); notify('Consumption recorded.'); } catch (error) { notify(error.message); } }
  }
  if (edit) openProductDialog(state.products.find(p => p.id === Number(edit.dataset.edit)));
  if (remove && confirm('Delete this product from your kitchen?')) { try { await api(`/api/products/${remove.dataset.delete}`, { method: 'DELETE' }); await loadState(); notify('Product deleted.'); } catch (error) { notify(error.message); } }
});
$('#shopping-form').addEventListener('submit', async event => {
  event.preventDefault();
  try { await api('/api/shopping', { method: 'POST', body: JSON.stringify({ name: $('#shopping-name').value, quantity: $('#shopping-quantity').value, unit: $('#shopping-unit').value }) }); event.target.reset(); $('#shopping-quantity').value = 1; $('#shopping-unit').value = 'pcs'; await loadState(); notify('Added to your shopping list.'); }
  catch (error) { notify(error.message); }
});
$('#generate-shopping').addEventListener('click', async () => { try { const result = await api('/api/shopping/generate', { method: 'POST' }); await loadState(); notify(result.message); } catch (error) { notify(error.message); } });
$('#shopping-list').addEventListener('click', async event => {
  const toggle = event.target.closest('[data-toggle-shopping]'); const remove = event.target.closest('[data-remove-shopping]');
  try { if (toggle) await api(`/api/shopping/${toggle.dataset.toggleShopping}/toggle`, { method: 'POST' }); if (remove) await api(`/api/shopping/${remove.dataset.removeShopping}`, { method: 'DELETE' }); if (toggle || remove) await loadState(); }
  catch (error) { notify(error.message); }
});
$('#recipe-grid').addEventListener('click', async event => {
  const button = event.target.closest('[data-add-missing]'); if (!button) return;
  try { for (const name of button.dataset.addMissing.split(',')) await api('/api/shopping', { method: 'POST', body: JSON.stringify({ name, quantity: 1, unit: 'pcs' }) }); await loadState(); notify('Missing ingredients added to your list.'); }
  catch (error) { notify(error.message); }
});

loadState().catch(error => notify(`Could not load FoodWise: ${error.message}`));

import { apiRequest } from "../api.js";
import { addToCart, escapeHtml, formatMYR, getCart, saveCart } from "../utils.js";

export async function initMarketplacePage() {
  const grid = document.getElementById("marketplace-products-grid");
  if (!grid) return;

  try {
    const data = await apiRequest("/public/products");
    if (data.products && data.products.length > 0) {
      grid.innerHTML = data.products.map((p) => `
        <article class="card">
          <img src="${escapeHtml(p.image_url)}" alt="${escapeHtml(p.name)}" style="border-radius:8px;margin-bottom:1rem;height:180px;width:100%;object-fit:cover;">
          <span class="badge">${escapeHtml(p.category ? p.category.name : "Sabah Product")}</span>
          <h3 style="margin-top:0.6rem;">${escapeHtml(p.name)}</h3>
          <p class="text-muted" style="font-size:0.9rem;">${escapeHtml(p.short_description)}</p>
          <p style="font-size:0.82rem;margin-top:0.4rem;">Producer: <strong>${escapeHtml(p.business ? p.business.business_name : "Sabah UMKM")}</strong></p>
          <div class="price-tag">${formatMYR(p.price_myr)}</div>
          <button type="button" class="btn btn-primary btn-sm add-cart-btn" data-id="${p.id}">Add to Cart</button>
        </article>
      `).join("");

      grid.querySelectorAll(".add-cart-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const prod = data.products.find((item) => item.id === Number(btn.dataset.id));
          if (prod) {
            addToCart(prod, 1);
            btn.textContent = "Added!";
            setTimeout(() => { btn.textContent = "Add to Cart"; }, 1200);
          }
        });
      });
    }
  } catch (err) {
    console.warn("Using static fallback products:", err.message);
  }
}

export function initCheckoutPage() {
  const cartSummary = document.getElementById("checkout-cart-summary");
  const form = document.getElementById("checkout-order-form");
  if (!cartSummary || !form) return;

  function renderCartSummary() {
    const items = getCart();
    if (items.length === 0) {
      cartSummary.innerHTML = `<p class="text-muted">Your cart is currently empty. Visit the <a href="marketplace.html" style="text-decoration:underline;">Marketplace</a> to add Sabah products.</p>`;
      return;
    }
    const total = items.reduce((s, i) => s + i.price_myr * i.quantity, 0);
    cartSummary.innerHTML = `
      <table>
        <thead><tr><th>Product</th><th>Qty</th><th>Subtotal</th></tr></thead>
        <tbody>
          ${items.map((i) => `<tr><td>${escapeHtml(i.name)}</td><td>${i.quantity}</td><td>${formatMYR(i.price_myr * i.quantity)}</td></tr>`).join("")}
        </tbody>
      </table>
      <div class="price-tag" style="margin-top:1rem;">Total: ${formatMYR(total)}</div>
    `;
  }

  renderCartSummary();

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const feedback = document.getElementById("checkout-feedback");
    const items = getCart();
    if (items.length === 0) {
      feedback.innerHTML = `<div class="alert alert-danger">Please add at least one product to your cart before checking out.</div>`;
      return;
    }
    try {
      const order = await apiRequest("/marketplace/orders", {
        method: "POST",
        body: JSON.stringify({
          customer_name: form.customer_name.value,
          customer_email: form.customer_email.value,
          customer_phone: form.customer_phone.value,
          shipping_address: form.shipping_address.value,
          items: items.map((i) => ({ product_id: i.product_id, quantity: i.quantity })),
        }),
      });
      const payment = await apiRequest("/payments/billplz/initiate", {
        method: "POST",
        body: JSON.stringify({ order_type: "marketplace_order", order_number: order.order_number }),
      });
      saveCart([]);
      renderCartSummary();
      feedback.innerHTML = `
        <div class="alert alert-success">
          Order <strong>${escapeHtml(order.order_number)}</strong> created! Payment Ref: <strong>${escapeHtml(payment.payment_reference)}</strong> (${escapeHtml(payment.status)}).
          ${payment.billplz_url ? `<br><a href="${escapeHtml(payment.billplz_url)}" class="btn btn-navy btn-sm" style="margin-top:0.5rem;">Proceed to Billplz Payment</a>` : ""}
        </div>
      `;
    } catch (err) {
      feedback.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  });
}

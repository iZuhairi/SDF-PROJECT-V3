import { SDF_CONFIG } from "./config.js";

export function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function formatMYR(amount) {
  if (amount === null || amount === undefined || Number.isNaN(Number(amount))) {
    return "Configurable — Request Official Quote";
  }
  return `RM ${Number(amount).toFixed(2)}`;
}

export function getCart() {
  try {
    return JSON.parse(localStorage.getItem(SDF_CONFIG.CART_KEY) || "[]");
  } catch {
    return [];
  }
}

export function saveCart(items) {
  localStorage.setItem(SDF_CONFIG.CART_KEY, JSON.stringify(items));
  window.dispatchEvent(new CustomEvent("sdf:cart-updated", { detail: items }));
}

export function addToCart(product, quantity = 1) {
  const cart = getCart();
  const idx = cart.findIndex((i) => i.product_id === product.id);
  if (idx >= 0) {
    cart[idx].quantity += quantity;
  } else {
    cart.push({
      product_id: product.id,
      name: product.name,
      price_myr: Number(product.price_myr),
      image_url: product.image_url || "/assets/images/product-coffee.svg",
      quantity,
    });
  }
  saveCart(cart);
}

import { apiRequest } from "../api.js";
import { escapeHtml, formatMYR } from "../utils.js";

export async function initSitePreview() {
  const root = document.getElementById("site-preview-root");
  if (!root) return;
  const params = new URLSearchParams(window.location.search);
  const websiteId = params.get("website_id") || "1";

  try {
    const site = await apiRequest(`/public/websites/${websiteId}/render`);
    const cfg = site.configuration || {};
    root.innerHTML = `
      <div style="background:${escapeHtml(cfg.secondary_color || "#051329")};color:#FFFFFF;padding:4rem 0;">
        <div class="container">
          <span class="badge" style="background:${escapeHtml(cfg.primary_color || "#FFA700")};color:#051329;">SDF Hosted Client Website</span>
          <h1 style="margin-top:1rem;">${escapeHtml(site.site_name)}</h1>
          <p style="font-size:1.15rem;opacity:0.9;margin-top:0.75rem;">${escapeHtml(cfg.tagline || "")}</p>
        </div>
      </div>
      <div class="container section">
        <h2>Featured Business Offerings</h2>
        <div class="grid-3" style="margin-top:1.5rem;">
          ${(site.products || []).map((p) => `
            <div class="card">
              <h3>${escapeHtml(p.name)}</h3>
              <p class="text-muted">${escapeHtml(p.short_description)}</p>
              <div class="price-tag">${formatMYR(p.price_myr)}</div>
            </div>
          `).join("") || `<p class="text-muted">Published website sections active.</p>`}
        </div>
      </div>
    `;
  } catch (err) {
    root.innerHTML = `<div class="container section"><div class="alert alert-danger">${escapeHtml(err.message)}</div></div>`;
  }
}

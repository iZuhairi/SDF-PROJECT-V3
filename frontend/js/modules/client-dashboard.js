import { apiRequest } from "../api.js";
import { escapeHtml } from "../utils.js";

export async function initClientDashboard() {
  const container = document.getElementById("client-dashboard-root");
  if (!container) return;

  try {
    const data = await apiRequest("/client/overview");
    document.getElementById("client-company-title").textContent = data.client.company_name;
    document.getElementById("metric-websites").textContent = data.metrics.websites_count;
    document.getElementById("metric-products").textContent = data.metrics.products_count;
    document.getElementById("metric-tickets").textContent = data.metrics.open_tickets;

    const sitesDiv = document.getElementById("client-websites-list");
    if (sitesDiv) {
      sitesDiv.innerHTML = data.websites.map((w) => `
        <div class="card" style="margin-bottom:1rem;">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
            <div>
              <h3>${escapeHtml(w.site_name)}</h3>
              <p class="text-muted">Subdomain: <code>${escapeHtml(w.subdomain_slug)}.sabahdigitalforce.my</code></p>
            </div>
            <div>
              <span class="badge badge-success">${escapeHtml(w.publication_status)}</span>
              <a href="site-preview.html?website_id=${w.id}" class="btn btn-primary btn-sm" style="margin-left:0.5rem;">Live Preview</a>
            </div>
          </div>
        </div>
      `).join("") || `<p class="text-muted">No websites assigned yet.</p>`;
    }
  } catch (err) {
    const alertBox = document.getElementById("client-auth-alert");
    if (alertBox) {
      alertBox.innerHTML = `<div class="alert alert-info">Log in as a Business Client (e.g., <strong>demo.client@sabahdigitalforce.my</strong> / <strong>ClientDemo@2026!</strong>) to manage your live website, products, and support tickets. (${escapeHtml(err.message)})</div>`;
    }
  }
}

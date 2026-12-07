import { apiRequest } from "../api.js";
import { escapeHtml } from "../utils.js";

export async function initAdminDashboard() {
  const root = document.getElementById("admin-dashboard-root");
  if (!root) return;

  try {
    const overview = await apiRequest("/admin/overview");
    const m = overview.metrics;
    document.getElementById("adm-users").textContent = m.total_users;
    document.getElementById("adm-clients").textContent = m.total_clients;
    document.getElementById("adm-websites").textContent = m.total_websites;
    document.getElementById("adm-products").textContent = m.total_products;
    document.getElementById("adm-orders").textContent = m.marketplace_orders;
    document.getElementById("adm-payments").textContent = m.total_payments;

    const logs = await apiRequest("/admin/audit-logs");
    const logsTbody = document.getElementById("admin-audit-tbody");
    if (logsTbody) {
      logsTbody.innerHTML = logs.map((l) => `
        <tr>
          <td>${escapeHtml(l.actor_email || "system")}</td>
          <td><code>${escapeHtml(l.action)}</code></td>
          <td>${escapeHtml(l.resource_type)} #${escapeHtml(l.resource_id || "-")}</td>
          <td><span class="badge">${escapeHtml(l.status)}</span></td>
        </tr>
      `).join("");
    }
  } catch (err) {
    const alertBox = document.getElementById("admin-auth-alert");
    if (alertBox) {
      alertBox.innerHTML = `<div class="alert alert-info">Log in as Super Admin (<strong>admin@sabahdigitalforce.my</strong> / <strong>ChangeMe@SDF2026!</strong>) to access platform governance, package pricing, product approvals, and audit logs. (${escapeHtml(err.message)})</div>`;
    }
  }
}

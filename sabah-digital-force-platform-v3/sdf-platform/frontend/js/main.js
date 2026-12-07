import { renderFooter, renderNavbar } from "./components.js";
import { initNavigation } from "./navigation.js";
import { loginUser, registerUser } from "./auth.js";
import { apiRequest } from "./api.js";
import { escapeHtml } from "./utils.js";
import { initCheckoutPage, initMarketplacePage } from "./modules/marketplace.js";
import { initClientDashboard } from "./modules/client-dashboard.js";
import { initAdminDashboard } from "./modules/admin-dashboard.js";
import { initSitePreview } from "./modules/site-preview.js";

document.addEventListener("DOMContentLoaded", () => {
  renderNavbar();
  renderFooter();
  initNavigation();

  window.addEventListener("sdf:cart-updated", renderNavbar);

  const loginForm = document.getElementById("login-form");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const box = document.getElementById("login-feedback");
      try {
        const user = await loginUser(loginForm.email.value, loginForm.password.value);
        window.location.href = (user.role === "admin" || user.role === "super_admin")
          ? "admin-dashboard.html"
          : "client-dashboard.html";
      } catch (err) {
        box.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
      }
    });
  }

  const registerForm = document.getElementById("register-form");
  if (registerForm) {
    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const box = document.getElementById("register-feedback");
      try {
        const user = await registerUser({
          full_name: registerForm.full_name.value,
          email: registerForm.email.value,
          phone: registerForm.phone.value,
          password: registerForm.password.value,
          account_type: registerForm.account_type.value,
          company_name: registerForm.company_name ? registerForm.company_name.value : null,
          district: registerForm.district ? registerForm.district.value : "Sabah",
        });
        window.location.href = user.role === "client" ? "client-dashboard.html" : "marketplace.html";
      } catch (err) {
        box.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
      }
    });
  }

  const contactForm = document.getElementById("contact-inquiry-form");
  if (contactForm) {
    contactForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const box = document.getElementById("contact-feedback");
      try {
        const res = await apiRequest("/public/inquiries", {
          method: "POST",
          body: JSON.stringify({
            full_name: contactForm.full_name.value,
            email: contactForm.email.value,
            phone: contactForm.phone.value,
            service_interest: contactForm.service_interest.value,
            business_name: contactForm.business_name.value,
            message: contactForm.message.value,
          }),
        });
        box.innerHTML = `<div class="alert alert-success">Inquiry logged! Reference: <strong>${escapeHtml(res.reference_number)}</strong></div>`;
        contactForm.reset();
      } catch (err) {
        box.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
      }
    });
  }

  const trackForm = document.getElementById("order-tracking-form");
  if (trackForm) {
    trackForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const resultDiv = document.getElementById("tracking-result");
      try {
        const ord = await apiRequest(`/marketplace/orders/${encodeURIComponent(trackForm.order_number.value.trim())}`);
        resultDiv.innerHTML = `
          <div class="card">
            <h3>Order ${escapeHtml(ord.order_number)}</h3>
            <p>Customer: <strong>${escapeHtml(ord.customer_name)}</strong></p>
            <p>Order Status: <span class="badge">${escapeHtml(ord.order_status)}</span> &bull; Payment: <span class="badge badge-success">${escapeHtml(ord.payment_status)}</span></p>
            <p style="margin-top:0.5rem;">Total: <strong>RM ${Number(ord.total_myr).toFixed(2)}</strong></p>
          </div>
        `;
      } catch (err) {
        resultDiv.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
      }
    });
  }

  initMarketplacePage();
  initCheckoutPage();
  initClientDashboard();
  initAdminDashboard();
  initSitePreview();
});

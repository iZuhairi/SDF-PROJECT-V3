import { getStoredUser, clearAuthSession } from "./auth.js";
import { getCart } from "./utils.js";

export function renderNavbar() {
  const header = document.getElementById("sdf-navbar");
  if (!header) return;
  const inPages = window.location.pathname.includes("/pages/");
  const prefix = inPages ? "" : "pages/";
  const homeHref = inPages ? "../index.html" : "index.html";
  const logoSrc = inPages ? "../assets/branding/sdf-logo-light.png" : "assets/branding/sdf-logo-light.png";
  const user = getStoredUser();
  const cartCount = getCart().reduce((acc, item) => acc + item.quantity, 0);

  let authButtons = `
    <a href="${prefix}login.html" class="btn btn-outline btn-sm">Log In</a>
    <a href="${prefix}register.html" class="btn btn-primary btn-sm">Register</a>
  `;
  if (user) {
    const dashHref = (user.role === "admin" || user.role === "super_admin")
      ? `${prefix}admin-dashboard.html`
      : `${prefix}client-dashboard.html`;
    authButtons = `
      <a href="${dashHref}" class="btn btn-navy btn-sm">Dashboard</a>
      <button type="button" id="sdf-logout-btn" class="btn btn-outline btn-sm">Logout</button>
    `;
  }

  header.innerHTML = `
    <div class="container nav-inner">
      <a href="${homeHref}" class="brand-link" aria-label="Sabah Digital Force Home">
        <img src="${logoSrc}" alt="Sabah Digital Force Logo">
      </a>
      <button type="button" class="mobile-toggle" id="sdf-mobile-toggle" aria-label="Toggle Menu">Menu</button>
      <ul class="nav-links" id="sdf-nav-links">
        <li><a href="${homeHref}">Home</a></li>
        <li><a href="${prefix}about.html">About</a></li>
        <li><a href="${prefix}services.html">Services</a></li>
        <li><a href="${prefix}packages.html">Packages</a></li>
        <li><a href="${prefix}templates.html">Templates</a></li>
        <li><a href="${prefix}marketplace.html">Marketplace (${cartCount})</a></li>
        <li><a href="${prefix}contact.html">Contact</a></li>
      </ul>
      <div class="nav-actions">${authButtons}</div>
    </div>
  `;

  const logoutBtn = document.getElementById("sdf-logout-btn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", () => {
      clearAuthSession();
      window.location.href = homeHref;
    });
  }
}

export function renderFooter() {
  const footer = document.getElementById("sdf-footer");
  if (!footer) return;
  const inPages = window.location.pathname.includes("/pages/");
  const prefix = inPages ? "" : "pages/";
  const logoSrc = inPages ? "../assets/branding/sdf-logo-dark.png" : "assets/branding/sdf-logo-dark.png";

  footer.innerHTML = `
    <div class="container">
      <div class="footer-grid">
        <div>
          <img src="${logoSrc}" alt="Sabah Digital Force" style="height:44px;margin-bottom:1rem;">
          <p style="color:rgba(255,255,255,0.78);font-size:0.92rem;">
            Empowering Sabah UMKM, entrepreneurs, and local manufacturers with digital marketing, manageable websites, consultation, and an integrated product marketplace.
          </p>
        </div>
        <div>
          <h4>Services</h4>
          <ul class="footer-links">
            <li><a href="${prefix}services.html">Digital Marketing</a></li>
            <li><a href="${prefix}services.html">Website Development</a></li>
            <li><a href="${prefix}packages.html">Packages &amp; Pricing</a></li>
            <li><a href="${prefix}templates.html">Website Templates</a></li>
          </ul>
        </div>
        <div>
          <h4>Marketplace</h4>
          <ul class="footer-links">
            <li><a href="${prefix}marketplace.html">SDF Service Packages</a></li>
            <li><a href="${prefix}checkout.html">Cart &amp; Checkout</a></li>
            <li><a href="${prefix}order-tracking.html">Track Order</a></li>
            <li><a href="${prefix}portfolio.html">Case Concepts</a></li>
          </ul>
        </div>
        <div>
          <h4>Portals</h4>
          <ul class="footer-links">
            <li><a href="${prefix}client-dashboard.html">Client Dashboard</a></li>
            <li><a href="${prefix}admin-dashboard.html">Admin Governance</a></li>
            <li><a href="${prefix}contact.html">Book Consultation</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>&copy; 2026 Sabah Digital Force (SDF). Kota Kinabalu, Sabah, Malaysia.</span>
        <span>Official Colors: #FFA700 &bull; #051329 &bull; #FFFFFF</span>
      </div>
    </div>
  `;
}

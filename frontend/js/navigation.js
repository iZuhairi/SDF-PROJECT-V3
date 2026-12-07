export function initNavigation() {
  const toggle = document.getElementById("sdf-mobile-toggle");
  const links = document.getElementById("sdf-nav-links");
  if (toggle && links) {
    toggle.addEventListener("click", () => links.classList.toggle("open"));
  }
}

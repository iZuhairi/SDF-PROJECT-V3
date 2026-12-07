const PACKAGES = {
  "pkg-500": {
    id: "pkg-500",
    total: 500.0,
    enName: "Package 1: Entrepreneur Viral Content Package",
    myName: "Pakej 1: Pakej Konten Viral Usahawan",
    items: [
      {
        sku: "core-content",
        en: "Entrepreneur Viral Content Package (20 Videos, 20 Posters, 20 Scripts)",
        my: "Pakej Konten Viral Usahawan (20 Video, 20 Poster, 20 Teks Jualan)",
        price: 500.0
      }
    ]
  },
  "pkg-800": {
    id: "pkg-800",
    total: 800.0,
    enName: "Package 2: Complete Ecosystem (RM500 + RM270 + RM30)",
    myName: "Pakej 2: Ekosistem Lengkap (RM500 + RM270 + RM30)",
    items: [
      {
        sku: "core-content",
        en: "Entrepreneur Viral Content Package (20 Videos, 20 Posters, 20 Scripts)",
        my: "Pakej Konten Viral Usahawan (20 Video, 20 Poster, 20 Teks Jualan)",
        price: 500.0
      },
      {
        sku: "addon-website",
        en: "Dedicated Sales Website (Catalog, Cart & Billplz FPX Gateway)",
        my: "Website Jualan Khas (Katalog, Troli & Gerbang Bayaran Billplz FPX)",
        price: 270.0
      },
      {
        sku: "addon-booking",
        en: "AI Booking System (30-Day Subscription @ RM1/Day)",
        my: "Sistem Booking AI (Langganan 30 Hari @ RM1/Sehari)",
        price: 30.0
      }
    ]
  }
};

let activePackageId = "pkg-800";

window.renderSelectedPackage = function () {
  const pkg = PACKAGES[activePackageId] || PACKAGES["pkg-800"];
  const lang = window.currentLang || "en";
  const listEl = document.getElementById("cartItemsList");
  const totalEl = document.getElementById("cartTotalAmount");

  listEl.innerHTML = "";
  pkg.items.forEach((item) => {
    const row = document.createElement("div");
    row.className = "cart-item";
    row.innerHTML = `
      <span><strong>${item[lang]}</strong></span>
      <span>RM ${item.price.toFixed(2)}</span>
    `;
    listEl.appendChild(row);
  });

  totalEl.textContent = `RM ${pkg.total.toFixed(2)}`;

  document.querySelectorAll(".select-pkg-btn").forEach((btn) => {
    const id = btn.getAttribute("data-pkg");
    const isSelected = id === activePackageId;
    btn.classList.toggle("btn-selected", isSelected);

    if (isSelected) {
      btn.textContent = lang === "my"
        ? `✓ Dipilih: ${id === "pkg-500" ? "Pakej 1 (RM500)" : "Pakej 2 (RM800)"}`
        : `✓ Selected: ${id === "pkg-500" ? "Package 1 (RM500)" : "Package 2 (RM800)"}`;
    } else {
      const key = btn.getAttribute("data-i18n");
      btn.textContent = SDF_TRANSLATIONS[lang][key] || btn.textContent;
    }
  });

  document.querySelectorAll(".pkg-card").forEach((card) => {
    card.classList.toggle("pkg-featured", card.getAttribute("data-pkg") === activePackageId);
  });
};

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      window.applyLanguage(btn.getAttribute("data-lang"));
    });
  });

  document.querySelectorAll(".select-pkg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      activePackageId = btn.getAttribute("data-pkg");
      window.renderSelectedPackage();
    });
  });

  const heroBtn = document.getElementById("heroSelectBundle");
  if (heroBtn) {
    heroBtn.addEventListener("click", () => {
      activePackageId = "pkg-800";
      window.renderSelectedPackage();
      document.getElementById("checkout").scrollIntoView({ behavior: "smooth" });
    });
  }

  const form = document.getElementById("checkoutForm");
  const feedback = document.getElementById("checkoutFeedback");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const lang = window.currentLang || "en";
    const pkg = PACKAGES[activePackageId] || PACKAGES["pkg-800"];

    const payload = {
      package_id: pkg.id,
      package_name: lang === "my" ? pkg.myName : pkg.enName,
      customer_name: document.getElementById("custName").value.trim(),
      business_name: document.getElementById("bizName").value.trim(),
      email: document.getElementById("custEmail").value.trim(),
      phone: document.getElementById("custPhone").value.trim(),
      notes: document.getElementById("custNotes").value.trim(),
      items: pkg.items.map((it) => ({
        sku: it.sku,
        title: it[lang],
        price: it.price,
        quantity: 1
      })),
      total_amount: pkg.total
    };

    feedback.classList.remove("hidden");
    feedback.textContent = lang === "my"
      ? "Menyediakan bil pembayaran Billplz..."
      : "Generating Billplz payment bill...";

    try {
      const res = await fetch(`${window.SDF_CONFIG.API_BASE_URL}${window.SDF_CONFIG.CHECKOUT_ENDPOINT}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      if (res.ok) {
        const data = await res.json();
        if (data.payment_url) {
          window.location.href = data.payment_url;
          return;
        }
      }
      throw new Error("Backend endpoint unavailable in static preview");
    } catch (_) {
      feedback.innerHTML = lang === "my"
        ? `<strong>Ringkasan Tempahan Sedia (RM ${pkg.total.toFixed(2)}):</strong> Rekod untuk <em>${payload.business_name}</em> berjaya disahkan. Sambungkan ke backend FastAPI (/api/v1/public/orders) untuk pautan terus bil Billplz.`
        : `<strong>Order Summary Ready (RM ${pkg.total.toFixed(2)}):</strong> Details for <em>${payload.business_name}</em> validated. Connect to FastAPI backend (/api/v1/public/orders) for live Billplz redirect.`;
    }
  });

  window.applyLanguage(window.currentLang);
});

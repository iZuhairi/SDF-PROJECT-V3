(function () {
  function isMy() {
    return (localStorage.getItem("sdf_lang") || "en") === "my";
  }

  function hasCorePackageInCart() {
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      const raw = localStorage.getItem(key) || "";
      if (/konten viral|viral content|pakej-konten-viral/i.test(raw)) {
        return true;
      }
    }
    const summary = document.body ? document.body.innerText : "";
    if (/Order Summary|Ringkasan Pesanan/i.test(summary) && /Pakej Konten Viral|Entrepreneur Viral Content/i.test(summary)) {
      return true;
    }
    return false;
  }

  function showGateBanner(msg) {
    let box = document.getElementById("sdf-gate-alert");
    if (!box) {
      box = document.createElement("div");
      box.id = "sdf-gate-alert";
      box.style.cssText = "position:fixed;top:84px;left:50%;transform:translateX(-50%);z-index:9999;background:#051329;color:#FFFFFF;border:2px solid #FFA700;border-radius:14px;padding:1rem 1.4rem;max-width:540px;width:92%;box-shadow:0 16px 36px rgba(5,19,41,0.35);font-size:0.95rem;line-height:1.5;";
      document.body.appendChild(box);
    }
    box.innerHTML = `<strong style="color:#FFA700;display:block;margin-bottom:4px;">${isMy() ? "Syarat Pakej Kempen SDF" : "SDF Campaign Package Rule"}</strong><span>${msg}</span>`;
    clearTimeout(box._timer);
    box._timer = setTimeout(() => { if (box) box.remove(); }, 5500);
  }

  document.addEventListener("click", function (e) {
    const btn = e.target.closest("button, a");
    if (!btn) return;
    const btnLabel = (btn.textContent || "").trim();
    if (!/^(Add to Cart|Tambah ke Troli)$/i.test(btnLabel)) return;

    const card = btn.closest(".card, article, .product-card, div");
    const cardText = card ? card.innerText : "";
    const isAddon = /Add-On|Sistem Booking AI|AI Booking System|Website Jualan Sendiri|Dedicated Sales Website/i.test(cardText);

    if (isAddon && !hasCorePackageInCart()) {
      e.preventDefault();
      e.stopImmediatePropagation();
      const msg = isMy()
        ? "Sila masukkan <b>Pakej Konten Viral Usahawan (RM500)</b> ke dalam troli terlebih dahulu sebelum memilih Add-On ini."
        : "Please add the <b>Entrepreneur Viral Content Package (RM500)</b> to your cart first before selecting this Add-On.";
      showGateBanner(msg);
    }
  }, true);

  document.addEventListener("DOMContentLoaded", function () {
    if (window.location.pathname.includes("marketplace.html")) {
      const main = document.querySelector("main") || document.body;
      const h1 = main.querySelector("h1");
      if (h1 && !document.getElementById("sdf-service-rule-note")) {
        const note = document.createElement("div");
        note.id = "sdf-service-rule-note";
        note.style.cssText = "background:#FEF3C7;border:1.5px solid #F59E0B;color:#051329;border-radius:12px;padding:0.9rem 1.2rem;margin:1rem 0 1.5rem;font-size:0.92rem;font-weight:600;";
        note.textContent = isMy()
          ? "Syarat Tempahan: Pilih Pakej Konten Viral Usahawan (RM500) sebagai asas dahulu sebelum menambah Add-On Booking AI (RM1/hari) atau Website Jualan (RM270)."
          : "Booking Rule: Select the Entrepreneur Viral Content Package (RM500) as your foundation first before adding the AI Booking System (RM1/day) or Sales Website (RM270).";
        h1.parentElement.insertBefore(note, h1.nextSibling.nextSibling || h1.nextSibling);
      }
    }
  });
})();

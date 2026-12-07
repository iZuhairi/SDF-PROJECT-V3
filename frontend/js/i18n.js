(function () {
  const STORAGE_KEY = "sdf_lang";
  const originalNodes = new WeakMap();
  const originalPlaceholders = new WeakMap();
  let isApplying = false;
  let observerTimer = null;

  const EN_TO_MY = {
    "Service Store": "Katalog Servis",
    "SDF Service Packages": "Pakej Servis SDF",
    "SDF DIGITAL SERVICE STORE": "KATALOG SERVIS DIGITAL SDF",
    "Official SDF Digital & Content Packages": "Pakej Rasmi Konten & Digital SDF",
    "Select your core content campaign package first, then unlock optional AI Booking or Sales Website add-ons with instant Billplz checkout.": "Pilih pakej teras konten kempen dahulu, kemudian buka pilihan tambahan Booking AI atau Website Jualan dengan pembayaran terus Billplz.",
    "Booking Rule: Select the Entrepreneur Viral Content Package (RM500) as your foundation first before adding the AI Booking System (RM1/day) or Sales Website (RM270).": "Syarat Tempahan: Pilih Pakej Konten Viral Usahawan (RM500) sebagai asas dahulu sebelum menambah Add-On Booking AI (RM1/hari) atau Website Jualan (RM270).",
    "Track Order": "Jejak Tempahan",
    "Go to Checkout": "Terus ke Pembayaran",
    "Core Package • Required First": "Teras Utama • Wajib Dahulu",
    "System Add-On (RM1 / Day)": "Add-On Sistem (RM1 / Sehari)",
    "Website & Domain Add-On": "Add-On Website & Domain",
    "System & Website Add-Ons": "Add-On Sistem & Website",
    "Entrepreneur Viral Content Package (Core)": "Pakej Konten Viral Usahawan (Teras Utama)",
    "20 promotional videos, 20 sales posters & 20 persuasive copywriting scripts for FB, Threads, WhatsApp, IG & TikTok (Worth RM5,000).": "20 Video promosi, 20 Poster jualan & 20 Copywriting untuk FB, Threads, WhatsApp, IG & TikTok (Nilai RM5,000).",
    "Add-On: AI Booking System (30 Days)": "Add-On: Sistem Booking AI (30 Hari)",
    "Automated booking slots, calendar management, schedule reminders & customer follow-ups. Requires Core Content Package first.": "Pengurusan slot tempahan, kalendar, reminder & follow-up automatik (RM1/sehari). Wajib ambil Pakej Konten dahulu.",
    "Add-On: Dedicated Sales Website": "Add-On: Website Jualan Sendiri",
    "Official business domain, service/product catalog, shopping cart checkout & Billplz online payment. Requires Core Content Package first.": "Domain rasmi, katalog servis/produk, troli checkout & bayaran Billplz. Wajib ambil Pakej Konten dahulu.",
    "Service Store": "Katalog Servis",
    "SDF DIGITAL SERVICE STORE": "KATALOG SERVIS DIGITAL SDF",
    "Official SDF Digital & Content Packages": "Pakej Rasmi Konten & Digital SDF",
    "Select your core content campaign package first, then unlock optional AI Booking or Sales Website add-ons with instant Billplz checkout.": "Pilih pakej teras konten kempen dahulu, kemudian buka pilihan tambahan Booking AI atau Website Jualan dengan pembayaran terus Billplz.",
    "Complete Your SDF Service Booking": "Lengkapkan Tempahan Servis SDF Anda",
    "Business & Client Details": "Butiran Perniagaan & Klien",
    "Business Name & Social Media Link (TikTok / FB / IG)": "Nama Perniagaan & Pautan Media Sosial (TikTok / FB / IG)",
    "Visit the Service Store to select your SDF campaign package.": "Lawati Katalog Servis untuk memilih pakej kempen SDF anda.",
    "Booking Rule: Select the Entrepreneur Viral Content Package (RM500) as your foundation first before adding the AI Booking System (RM1/day) or Sales Website (RM270).": "Syarat Tempahan: Pilih Pakej Konten Viral Usahawan (RM500) sebagai asas dahulu sebelum menambah Add-On Booking AI (RM1/hari) atau Website Jualan (RM270).",
    "Home": "Utama",
    "About": "Tentang",
    "Services": "Servis",
    "Packages": "Pakej",
    "Templates": "Templat",
    "Contact": "Hubungi",
    "Dashboard": "Dashboard",
    "Logout": "Keluar",
    "Log In": "Log Masuk",
    "Register": "Daftar",

    "Digital Marketing, Manageable Websites & Local Product Marketplace": "Pemasaran Digital, Laman Web Terurus & Pasaran Produk Tempatan",
    "Sabah Digital Force (SDF) helps Sabah entrepreneurs, local producers, and SMEs establish credible websites, run targeted TikTok and social media promotions, and sell across Malaysia.": "Sabah Digital Force (SDF) membantu usahawan Sabah, pengeluar tempatan, dan PKS membina laman web yang diyakini, menjalankan promosi TikTok serta media sosial bersasar, dan menjual ke seluruh Malaysia.",
    "Explore Packages": "Lihat Pakej",
    "Browse Sabah Marketplace": "Terokai Pasaran Sabah",
    "Start Your Business Digitalization": "Mulakan Pendigitalan Perniagaan Anda",
    "Launch a manageable business website or list your Sabah products on our verified marketplace.": "Lancarkan laman web perniagaan yang mudah diurus atau senaraikan produk Sabah anda di pasaran rasmi kami.",
    "Request Free Consultation": "Mohon Konsultasi Percuma",
    "4 Pillars": "4 Teras Utama",
    "Marketing, Web, Coaching, Market": "Pemasaran, Web, Bimbingan, Pasaran",
    "100% Managed": "100% Terurus",
    "Client Website CMS & Hosting": "CMS Laman Web Klien & Hosting",
    "Billplz Ready": "Sedia Billplz",
    "FPX Online Banking Checkout": "Pembayaran Perbankan Dalam Talian FPX",
    "STRATEGIC & ECOSYSTEM PARTNERS": "RAKAN STRATEGIK & EKOSISTEM",
    "CORE CAPABILITIES": "KEUPAYAAN TERAS",
    "Integrated Solutions Built for Sabah Businesses": "Penyelesaian Bersepadu Dibina untuk Perniagaan Sabah",
    "Everything required to build brand visibility, launch an online presence, and fulfill customer orders.": "Semua keperluan untuk membina keterlihatan jenama, melancarkan kehadiran dalam talian, dan mengurus pesanan pelanggan.",
    "Digital Marketing": "Pemasaran Digital",
    "Website Engine": "Enjin Laman Web",
    "Learning & Advisory": "Pembelajaran & Khidmat Nasihat",
    "Local Marketplace": "Pasaran Tempatan",

    "ABOUT SDF": "TENTANG SDF",
    "ABOUT SABAH DIGITAL FORCE": "TENTANG SABAH DIGITAL FORCE",
    "Bridging Sabah Entrepreneurs to the Digital Economy": "Menghubungkan Usahawan Sabah ke Ekonomi Digital",
    "Sabah Digital Force (SDF) operates as an integrated digital agency, website management platform, and local product marketplace dedicated to Sabah UMKM, local manufacturers, and growing SMEs.": "Sabah Digital Force (SDF) beroperasi sebagai agensi digital bersepadu, platform pengurusan laman web, dan pasaran produk tempatan khusus untuk UMKM Sabah, pengeluar tempatan, dan PKS yang sedang berkembang.",
    "Practical Execution": "Pelaksanaan Praktikal",
    "We pair hands-on digital marketing with real technical infrastructure so business owners can focus on production and sales.": "Kami menggabungkan pemasaran digital praktikal dengan infrastruktur teknikal sebenar supaya pemilik perniagaan dapat menumpukan perhatian pada pengeluaran dan jualan.",
    "Client Ownership": "Pemilikan Klien",
    "Every website client receives secure dashboard access to update their branding, text, and product catalog anytime.": "Setiap klien laman web menerima akses papan pemuka yang selamat untuk mengemas kini penjenamaan, teks, dan katalog produk pada bila-bila masa.",
    "Transparent Governance": "Tadbir Urus Telus",
    "Official package pricing, product approvals, and payment reconciliations are managed cleanly through role-based governance.": "Harga pakej rasmi, kelulusan produk, dan penyelarasan pembayaran diuruskan secara teratur melalui tadbir urus berasaskan peranan.",

    "SERVICES DIRECTORY": "DIREKTORI PERKHIDMATAN",
    "Digital Marketing, Website Engineering & Consultation": "Pemasaran Digital, Kejuruteraan Laman Web & Konsultasi",
    "Product Promotion & TikTok Growth": "Promosi Produk & Pertumbuhan TikTok",
    "Targeted social media campaigns, short-form TikTok video production, and brand positioning for local products.": "Kempen media sosial bersasar, produksi video pendek TikTok, dan penjenamaan untuk produk tempatan.",
    "Inquire Now": "Tanya Sekarang",
    "Website Services": "Perkhidmatan Laman Web",
    "Business & E-Commerce Websites": "Laman Web Perniagaan & E-Dagang",
    "Responsive company profiles, conversion landing pages, e-commerce catalogs, domain registration, and annual hosting.": "Profil syarikat responsif, halaman pendaratan berkonversi tinggi, katalog e-dagang, pendaftaran domain, dan hosting tahunan.",
    "View Website Packages": "Lihat Pakej Laman Web",
    "Learning & Consultation": "Pembelajaran & Konsultasi",
    "Configurable Digital Coaching": "Bimbingan Digital Boleh Laras",
    "Tailored advisory and practical digital training sessions structured around your team's schedule and goals.": "Khidmat nasihat khusus dan sesi latihan digital praktikal yang disusun mengikut jadual serta matlamat pasukan anda.",
    "Request Custom Session": "Mohon Sesi Khas",

    "PACKAGES & HOSTING": "PAKEJ & HOSTING",
    "Website Packages, Domains & Managed Hosting": "Pakej Laman Web, Domain & Hosting Terurus",
    "Official package rates are configurable by SDF Admin based on project scope, or request an official quote directly.": "Kadar rasmi pakej boleh ditetapkan oleh Admin SDF mengikut skop projek, atau mohon sebut harga rasmi secara terus.",
    "Website Package": "Pakej Laman Web",
    "UMKM Starter Website": "Laman Web Permulaan UMKM",
    "Configurable Rate — Request Quote": "Kadar Boleh Laras — Mohon Sebut Harga",
    "Configurable Rate - Request Quote": "Kadar Boleh Laras — Mohon Sebut Harga",
    "Responsive Company Profile or Landing Page": "Profil Syarikat Responsif atau Halaman Pendaratan",
    "Template Selection from SDF Gallery": "Pilihan Templat daripada Galeri SDF",
    "Client Dashboard Content Editor": "Editor Kandungan Papan Pemuka Klien",
    "WhatsApp Direct Inquiry Button": "Butang Pertanyaan Terus WhatsApp",
    "Request Quote": "Mohon Sebut Harga",
    "Most Selected": "Paling Dipilih",
    "SME Growth Website": "Laman Web Pertumbuhan PKS",
    "Multi-Page Corporate Website": "Laman Web Korporat Pelbagai Halaman",
    "Integrated Product Showcase Catalog": "Katalog Pameran Produk Bersepadu",
    "Full Client Website Management Engine": "Enjin Pengurusan Laman Web Klien Penuh",
    "Domain & Hosting Setup Assistance": "Bantuan Penyediaan Domain & Hosting",
    "Domain & Hosting": "Domain & Hosting",
    "Managed Annual Hosting & Domain": "Hosting Tahunan Terurus & Domain",
    ".com / .my / .com.my Registration": "Pendaftaran .com / .my / .com.my",
    "SSL / HTTPS Security Provisioning": "Penyediaan Keselamatan SSL / HTTPS",
    "Automated Backups & Maintenance": "Sandaran & Penyelenggaraan Automatik",
    "Inquire Hosting": "Tanya Pakej Hosting",

    "SDF WEBSITE ENGINE": "ENJIN LAMAN WEB SDF",
    "Responsive Website Templates": "Templat Laman Web Responsif",
    "Choose a starting layout for your business website. Colors, logos, pages, and products remain fully editable in your Client Dashboard.": "Pilih susun atur permulaan untuk laman web perniagaan anda. Warna, logo, halaman, dan produk boleh diubah suai sepenuhnya dalam Papan Pemuka Klien.",
    "Clean executive layout for Sabah SMEs, consultancies, and service companies.": "Susun atur eksekutif kemas untuk PKS Sabah, firma perunding, dan syarikat perkhidmatan.",
    "Product-forward storefront designed for local food producers and Sabah entrepreneurs.": "Paparan kedai berfokuskan produk untuk pengeluar makanan tempatan dan usahawan Sabah.",
    "Modern retail catalog layout built for direct online orders and mobile shoppers.": "Susun atur katalog runcit moden untuk tempahan terus dalam talian dan pembeli mudah alih.",
    "Focused single-page promotional template for product launches and TikTok campaigns.": "Templat promosi satu halaman berfokus untuk pelancaran produk dan kempen TikTok.",
    "Live Preview": "Pratonton Langsung",
    "Preview Template": "Pratonton Templat",
    "Use Template": "Guna Templat",

    "SDF Digital Service Store": "PASARAN UMKM SABAH",
    "Verified SDF Service Packages": "Produk Tempatan Sabah Disahkan",
    "Support authentic Sabah producers. Add items to your cart and proceed to Billplz checkout.": "Sokong pengeluar asli Sabah. Masukkan produk ke dalam troli anda dan teruskan ke pembayaran Billplz.",
    "Go to Checkout": "Terus ke Pembayaran",
    "Add to Cart": "Tambah ke Troli",
    "Out of Stock": "Stok Habis",
            "20 Video promosi tarik pelanggan, 20 Poster jualan pantas & 20 Ayat jualan untuk FB, Threads, WhatsApp, IG & TikTok.": "Beg tote tenunan buatan tangan dengan motif geometri asli Sabah.",
            "Pengurusan slot tempahan, kalendar automatik, reminder jadual & follow-up pelanggan (RM1/sehari).": "100% halia tanah tinggi Sabah tulen yang dikeringkan.",
        "Domain rasmi perniagaan, katalog servis/produk, troli checkout & bayaran online Billplz.": "Biji kopi Robusta panggang sederhana gelap dari Tenom, Sabah.",

    "SECURE CHECKOUT": "PEMBAYARAN SELAMAT",
    "Complete Your Marketplace Order": "Lengkapkan Pesanan Pasaran Anda",
    "Delivery & Buyer Details": "Butiran Penghantaran & Pembeli",
    "Order Summary": "Ringkasan Pesanan",
    "Your cart is currently empty. Visit the Marketplace to add Sabah products.": "Troli anda masih kosong. Lawati Pasaran untuk menambah produk Sabah.",
    "Full Name": "Nama Penuh",
    "Email Address": "Alamat E-mel",
    "Phone / WhatsApp": "Telefon / WhatsApp",
    "Shipping Address": "Alamat Penghantaran",
    "Place Order & Initiate Billplz": "Buat Pesanan & Mulakan Billplz",
    "Proceed to Billplz Payment": "Teruskan ke Pembayaran Billplz",

    "GET IN TOUCH": "HUBUNGI KAMI",
    "Request a Quote or Book a Consultation": "Mohon Sebut Harga atau Tempah Konsultasi",
    "Business / Enterprise Name": "Nama Perniagaan / Perusahaan",
    "Email": "E-mel",
    "WhatsApp / Phone": "WhatsApp / Telefon",
    "Service Interest": "Servis Diminati",
    "Website Development Package": "Pakej Pembangunan Laman Web",
    "Digital Marketing Package": "Pakej Pemasaran Digital",
    "E-Commerce & Marketplace Package": "Pakej E-Dagang & Pasaran",
    "Learning & Business Consultation": "Pembelajaran & Konsultasi Perniagaan",
    "Project Details / Goals": "Butiran Projek / Matlamat",
    "Submit Inquiry": "Hantar Pertanyaan",

    "Portals": "Portal",
    "SDF Service Packages": "Produk Tempatan Sabah",
    "Cart & Checkout": "Troli & Pembayaran",
    "Track Order": "Jejak Pesanan",
    "Case Concepts": "Konsep Kajian Kes",
    "Website Development": "Pembangunan Laman Web",
    "Packages & Pricing": "Pakej & Harga",
    "Website Templates": "Templat Laman Web",
    "Client Dashboard": "Papan Pemuka Klien",
    "Admin Governance": "Tadbir Urus Admin",
    "Book Consultation": "Tempah Konsultasi",
    "Empowering Sabah UMKM, entrepreneurs, and local manufacturers with digital marketing, manageable websites, consultation, and an integrated product marketplace.": "Memperkasa UMKM Sabah, usahawan, dan pengeluar tempatan dengan pemasaran digital, laman web terurus, konsultasi, dan pasaran produk bersepadu."
  };

  const EXTRA_MY_TO_EN = {
    "Pakej Konten Viral Usahawan": "Entrepreneur Viral Content Package",
    "Cerita Usahawan Sabah • Promosi Tamat 31 Disember 2026": "Sabah Entrepreneur Story • Promotion Ends 31 December 2026",
    "Konten Hari-Hari, Tapi Order Masih Sunyi Bah?": "Posting Content Daily, Yet Orders Are Still Quiet?",
    "Ramai usahawan tempatan bertungkus-lumus menguruskan kedai, produk, dan pelanggan setiap hari sehingga pemasaran digital dan susulan tempahan terlepas pandang.": "Many local entrepreneurs work tirelessly managing their shops, products, and daily operations, leaving digital marketing and customer follow-ups overlooked.",
    "01 • Realiti Cabaran Perniagaan": "01 • Real Business Challenges",
    "Live Berjam, Tontonan Rendah": "Hours of Live Streams, Low Views",
    "Sudah cuba buat konten dan siaran langsung setiap hari, namun capaian masih perlahan dan belum menukar penonton menjadi pembeli.": "Creating content and going live every day, yet reach remains slow and fails to convert viewers into paying buyers.",
    "Jadual Booking Kelam-Kabut": "Chaotic Booking Schedules",
    "Tempahan masuk melalui mesej bertindih tanpa sistem slot tersusun, menyukarkan pengurusan jadual harian operasi.": "Bookings arrive through overlapping messages without an organized slot system, complicating daily operational scheduling.",
    "Pelanggan Terlepas Follow-Up": "Missed Customer Follow-Ups",
    "Prospek yang sudah bertanya harga tidak sempat dihubungi semula kerana pemilik bisnes sibuk menguruskan operasi kedai.": "Prospects who inquired about prices are not followed up in time because owners are busy running daily store operations.",
    "Caj Platform Makin Tinggi": "Rising Platform Commission Fees",
    "Margin keuntungan semakin nipis apabila jualan RM1,000 ditolak caj platform RM150 dan kos operasi RM520, meninggalkan untung bersih RM330 sahaja.": "Profit margins shrink when RM1,000 in sales loses RM150 in platform fees and RM520 in operating costs, leaving only RM330 net profit.",
    "02 • Penyelesaian Ekosistem Sabah Digital Force": "02 • Sabah Digital Force Ecosystem Solution",
    "Anda Fokus Operasi, Kami Urus Pemasaran & Tempahan": "You Focus on Operations, We Handle Marketing & Bookings",
    "Mulakan dengan pakej konten berpotensi viral sebagai asas pemasaran, dan tambah sistem tempahan AI atau laman web jualan sendiri apabila perniagaan anda bersedia berkembang.": "Start with our viral-potential content package as your marketing foundation, and add an AI booking system or your own e-commerce website when ready to scale.",
    "TERHAD 20 SLOT SAHAJA": "LIMITED TO 20 SLOTS ONLY",
    "Sah Sehingga 31 Disember 2026": "Valid Until 31 December 2026",
    "Langkah Wajib • Teras Utama": "Required Step • Core Foundation",
        "RM500 Sahaja": "RM500 Only",
    "20 Video promosi tarik pelanggan": "20 Customer-attracting promotional videos",
    "20 Poster jualan pantas": "20 Fast-converting sales posters",
    "20 Ayat jualan menggoda (Copywriting)": "20 High-converting sales copywriting scripts",
    "Optimasi Facebook, Threads, WhatsApp, Instagram & TikTok": "Optimized for Facebook, Threads, WhatsApp, Instagram & TikTok",
    "Pilihan Tambahan 01": "Optional Add-On 01",
    "Sistem Booking AI": "AI Booking System",
    "RM1 Sehari": "RM1 Per Day",
    "Pengurusan tempahan & kalendar slot automatik": "Automated booking & slot calendar management",
    "Peringatan (Reminder) jadual kepada pelanggan": "Automated schedule reminders to customers",
    "Susulan (Follow-up) prospek secara tersusun": "Structured automated prospect follow-ups",
    "Syarat: Ambil servis konten SDF dahulu": "Requirement: Subscribe to SDF content service first",
    "Pilihan Tambahan 02": "Optional Add-On 02",
    "Website Jualan Sendiri": "Dedicated Sales Website",
    "Tambahan RM270": "Add-On RM270",
    "Nama domain rasmi perniagaan anda": "Official custom domain name for your business",
    "Sistem troli & checkout mudah alih": "Mobile-friendly shopping cart & checkout system",
    "Integrasi bayaran dalam talian terus ke akaun": "Direct online payment gateway integration",
    "03 • Kesesuaian Industri": "03 • Industry Fit",
    "Siapa Yang Boleh Pakai Servis Ini?": "Who Can Use This Service?",
    "Direka khusus untuk usahawan mikro, kecil dan sederhana (UMKM) serta penyedia perkhidmatan di Sabah yang mahu meningkatkan jualan secara konsisten:": "Specially built for Sabah micro, small, and medium enterprises (MSMEs) and service providers aiming to grow sales consistently:",
    "Spa & Kecantikan": "Spa & Beauty",
    "Automotif & Bengkel": "Automotive & Workshop",
    "Katering & Kafe": "Catering & Cafe",
    "Salun Rambut": "Hair Salon",
    "Butik & Fesyen": "Boutique & Fashion",
    "Hotel & Resort": "Hotel & Resort",
    "Homestay & Kampungstay": "Homestay & Kampungstay",
    "Produk Makanan": "Food Products",
    "Kosmetik & Penjagaan Diri": "Cosmetics & Personal Care",
    "Minuman Tempatan": "Local Beverages",
    "Kraf Tangan Sabah": "Sabah Handicrafts",
    "04 • Pasukan & Rakan Strategik": "04 • Team & Strategic Partners",
    "Siapa Yang Menjalankan Servis Ini?": "Who Delivers This Service?",
    "Perunding & Strategi Kempen": "Campaign Consultant & Strategist",
    "Koordinator Produksi & Konten": "Production & Content Coordinator",
    "Sistem Web, Booking AI & Digital": "Web Systems, Booking AI & Digital",
    "Khidmat Pelanggan & Tempahan Slot": "Customer Support & Slot Booking"
  };

  const MY_TO_EN = Object.assign({}, EXTRA_MY_TO_EN);
  Object.keys(EN_TO_MY).forEach((en) => {
    const my = EN_TO_MY[en];
    if (!MY_TO_EN[my]) MY_TO_EN[my] = en;
  });

  const LOWER_EN_TO_MY = {};
  Object.keys(EN_TO_MY).forEach((k) => {
    LOWER_EN_TO_MY[k.toLowerCase()] = EN_TO_MY[k];
  });

  const LOWER_MY_TO_EN = {};
  Object.keys(MY_TO_EN).forEach((k) => {
    LOWER_MY_TO_EN[k.toLowerCase()] = MY_TO_EN[k];
  });

  function injectStyles() {
    if (document.getElementById("sdf-i18n-style")) return;
    const style = document.createElement("style");
    style.id = "sdf-i18n-style";
    style.textContent = `
      header a,
      header button,
      nav a,
      nav button {
        white-space: nowrap !important;
      }
      html[lang="ms"] header nav {
        gap: 0.9rem !important;
      }
      html[lang="ms"] header nav a {
        font-size: 0.9rem !important;
      }
      html[lang="ms"] header a.btn,
      html[lang="ms"] header button.btn {
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
        font-size: 0.86rem !important;
      }
      .sdf-lang-toggle {
        display: inline-flex;
        align-items: center;
        background: #F1F5F9;
        border: 1.5px solid #CBD5E1;
        border-radius: 999px;
        padding: 2px;
        gap: 2px;
        margin-right: 0.45rem;
        vertical-align: middle;
        flex-shrink: 0;
      }
      .sdf-lang-toggle button {
        border: none;
        background: transparent;
        color: #475569;
        font-size: 0.74rem;
        font-weight: 800;
        letter-spacing: 0.04em;
        padding: 0.3rem 0.58rem;
        border-radius: 999px;
        cursor: pointer;
        line-height: 1;
        transition: all 0.18s ease;
      }
      .sdf-lang-toggle button:hover {
        color: #051329;
      }
      .sdf-lang-toggle button.active {
        background: #051329;
        color: #FFA700;
        box-shadow: 0 1px 4px rgba(5, 19, 41, 0.25);
      }
    `;
    document.head.appendChild(style);
  }

  function translateString(raw, lang) {
    const leading = raw.match(/^\s*/)[0];
    const trailing = raw.match(/\s*$/)[0];
    const normalized = raw.replace(/\s+/g, " ").trim();
    if (!normalized) return raw;

    const marketMatch = normalized.match(/^(Service Store|Marketplace|Katalog Servis|Pasaran)\s*\((\d+)\)$/i);
    if (marketMatch) {
      const label = lang === "my" ? "Katalog Servis" : "Service Store";
      return `${leading}${label} (${marketMatch[2]})${trailing}`;
    }

    const producerMatch = normalized.match(/^(Producer|Pengeluar):\s*(.+)$/i);
    if (producerMatch) {
      const prefix = lang === "my" ? "Pelaksana" : "Producer";
      return `${leading}${prefix}: ${producerMatch[2]}${trailing}`;
    }

    const lower = normalized.toLowerCase();
    if (lang === "my") {
      const hit = EN_TO_MY[normalized] || LOWER_EN_TO_MY[lower];
      if (hit) return `${leading}${hit}${trailing}`;
    } else {
      const hit = MY_TO_EN[normalized] || LOWER_MY_TO_EN[lower];
      if (hit) return `${leading}${hit}${trailing}`;
    }
    return raw;
  }

  function applyLanguage(lang) {
    if (isApplying || !document.body) return;
    isApplying = true;
    try {
      document.documentElement.lang = lang === "my" ? "ms" : "en";

      document.querySelectorAll("[data-en][data-my]").forEach((el) => {
        const targetHtml = lang === "my" ? el.getAttribute("data-my") : el.getAttribute("data-en");
        if (targetHtml && el.innerHTML !== targetHtml) {
          el.innerHTML = targetHtml;
        }
      });

      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
        acceptNode(node) {
          const parent = node.parentElement;
          if (!parent) return NodeFilter.FILTER_REJECT;
          const tag = parent.tagName;
          if (tag === "SCRIPT" || tag === "STYLE" || tag === "CODE" || tag === "PRE" || parent.closest(".sdf-lang-toggle")) {
            return NodeFilter.FILTER_REJECT;
          }
          return node.nodeValue.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
        }
      });

      const nodes = [];
      let current;
      while ((current = walker.nextNode())) {
        nodes.push(current);
      }

      for (const node of nodes) {
        if (!originalNodes.has(node)) {
          originalNodes.set(node, node.nodeValue);
        }
        const baseText = originalNodes.get(node);
        const updated = translateString(baseText, lang);
        if (node.nodeValue !== updated) {
          node.nodeValue = updated;
        }
      }

      document.querySelectorAll("input[placeholder], textarea[placeholder]").forEach((el) => {
        if (!originalPlaceholders.has(el)) {
          originalPlaceholders.set(el, el.getAttribute("placeholder"));
        }
        const basePh = originalPlaceholders.get(el);
        const updatedPh = translateString(basePh, lang);
        if (el.getAttribute("placeholder") !== updatedPh) {
          el.setAttribute("placeholder", updatedPh);
        }
      });

      document.querySelectorAll(".sdf-lang-toggle button").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.lang === lang);
      });
    } finally {
      isApplying = false;
    }
  }

  function setLanguage(lang) {
    localStorage.setItem(STORAGE_KEY, lang);
    applyLanguage(lang);
  }

  function createToggleElement() {
    const wrap = document.createElement("div");
    wrap.className = "sdf-lang-toggle";
    wrap.setAttribute("role", "group");
    wrap.setAttribute("aria-label", "Language Switcher");

    const btnEn = document.createElement("button");
    btnEn.type = "button";
    btnEn.dataset.lang = "en";
    btnEn.textContent = "EN";
    btnEn.addEventListener("click", () => setLanguage("en"));

    const btnMy = document.createElement("button");
    btnMy.type = "button";
    btnMy.dataset.lang = "my";
    btnMy.textContent = "MY";
    btnMy.addEventListener("click", () => setLanguage("my"));

    wrap.appendChild(btnEn);
    wrap.appendChild(btnMy);
    return wrap;
  }

  function mountToggle() {
    const bar = document.querySelector("header, nav, .navbar, .site-header");
    if (!bar || bar.querySelector(".sdf-lang-toggle")) return;

    const candidates = Array.from(bar.querySelectorAll("a, button"));
    const anchorBtn = candidates.find((el) =>
      /^(Dashboard|Log In|Log Masuk|Logout|Keluar|Log Keluar|Register|Daftar)$/i.test(el.textContent.trim())
    );

    const toggle = createToggleElement();
    if (anchorBtn && anchorBtn.parentElement) {
      anchorBtn.parentElement.insertBefore(toggle, anchorBtn);
    } else {
      bar.appendChild(toggle);
    }
  }

  function boot() {
    injectStyles();
    mountToggle();
    const saved = localStorage.getItem(STORAGE_KEY) || "en";
    applyLanguage(saved);

    if (document.body && !document.body.dataset.sdfI18nObserved) {
      document.body.dataset.sdfI18nObserved = "1";
      const observer = new MutationObserver(() => {
        if (isApplying) return;
        clearTimeout(observerTimer);
        observerTimer = setTimeout(() => {
          mountToggle();
          const currentLang = localStorage.getItem(STORAGE_KEY) || "en";
          applyLanguage(currentLang);
        }, 60);
      });
      observer.observe(document.body, { childList: true, subtree: true });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
  window.addEventListener("load", boot);
})();

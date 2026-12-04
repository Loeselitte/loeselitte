/* Lieselotte · Loeselitte — animated banner: colour switch and language picker.
   © 2026 Lieselotte Hsiang-Mei Hsu, CC BY-NC-SA 4.0. No dependencies. */
(() => {
  "use strict";

  // ------------------------------------------------------------ content --
  const I18N = {
    en: {
      htmlLang: "en",
      styleLabel: "Landscape style", styleQinglu: "Blue-green", styleInk: "Ink wash",
      langLabel: "Language", bannerTitle: "Visit loeselitte.github.io",
      footer: "Banner", credit: "typing banner inspired by", sourceLink: "source",
      alt: "Hi! I’m Lieselotte, a sinologist by training. Hi! I’m Loeselitte, a digital sinologist out of love. Catch me on loeselitte.github.io/",
    },
    fr: {
      htmlLang: "fr",
      styleLabel: "Style de paysage", styleQinglu: "Bleu-vert", styleInk: "Lavis d’encre",
      langLabel: "Langue", bannerTitle: "Visiter loeselitte.github.io",
      footer: "Bannière", credit: "bannière animée inspirée de", sourceLink: "code source",
      alt: "Moi, c’est Lieselotte, sinologue de formation. Moi, c’est Loeselitte, sinologue numérique par amour. Retrouvez-moi sur loeselitte.github.io/",
    },
    de: {
      htmlLang: "de",
      styleLabel: "Landschaftsstil", styleQinglu: "Blau-grün", styleInk: "Tuschmalerei",
      langLabel: "Sprache", bannerTitle: "loeselitte.github.io besuchen",
      footer: "Banner", credit: "Tipp-Banner inspiriert von", sourceLink: "Quellcode",
      alt: "Hallo! Ich bin Lieselotte, gelernte Sinologin. Hallo! Ich bin Loeselitte, digitale Sinologin aus Liebe. Besuch mich auf loeselitte.github.io/",
    },
  };

  // ------------------------------------------------------------- utils --
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } },
  };

  // ------------------------------------------------------ banner switch --
  // The banner is typed in the page's language; French is the default.
  const DEFAULT_LANG = "fr";
  const STYLES = ["qinglu", "ink"];
  let style = "qinglu";
  let lang = DEFAULT_LANG;
  let L = I18N[DEFAULT_LANG];

  const bannerSrc = () =>
    `assets/banner${lang === DEFAULT_LANG ? "" : `-${lang}`}${style === "ink" ? "-ink" : ""}.svg`;
  function showBanner() {
    const img = $("#banner-img"), src = bannerSrc();
    img.alt = L.alt;
    if (img.getAttribute("src") === src) return;
    img.classList.add("fading");
    setTimeout(() => {
      img.onload = () => img.classList.remove("fading");
      img.src = src;
    }, 200);
  }
  function setStyle(next, remember = true) {
    style = STYLES.includes(next) ? next : "qinglu";
    $$("[data-style]").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.style === style)));
    if (remember) store.set("banner-style", style);
    showBanner();
  }
  $$("[data-style]").forEach((b) => b.addEventListener("click", () => setStyle(b.dataset.style)));

  // ----------------------------------------------------------- language --
  function pickLang() {
    const q = new URLSearchParams(location.search).get("lang");
    if (q && I18N[q]) return q;
    const saved = store.get("lang");
    if (saved && I18N[saved]) return saved;
    return DEFAULT_LANG;
  }
  function setLang(next, remember = true) {
    lang = I18N[next] ? next : DEFAULT_LANG;
    L = I18N[lang];
    showBanner();
    document.documentElement.lang = L.htmlLang;
    $$("[data-lang]").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.lang === lang)));
    $$("[data-i18n]").forEach((el) => { const v = L[el.dataset.i18n]; if (typeof v === "string") el.textContent = v; });
    $$("[data-i18n-aria]").forEach((el) => el.setAttribute("aria-label", L[el.dataset.i18nAria]));
    $$("[data-i18n-title]").forEach((el) => el.setAttribute("title", L[el.dataset.i18nTitle]));
    if (remember) {
      store.set("lang", lang);
      const u = new URL(location.href); u.searchParams.set("lang", lang); history.replaceState(null, "", u);
    }
  }
  $$("[data-lang]").forEach((b) => b.addEventListener("click", () => setLang(b.dataset.lang)));

  // --------------------------------------------------------------- init --
  const qs = new URLSearchParams(location.search).get("style");
  setStyle(qs || store.get("banner-style") || "qinglu", false);
  setLang(pickLang(), false);
})();

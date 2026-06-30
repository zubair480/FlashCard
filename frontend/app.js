// ── FlashCard frontend logic ─────────────────────────────────────
(function () {
  "use strict";

  const cfg = window.FLASHCARD_CONFIG;

  // ?mock=1 / ?mock=0 lets you override the config flag at runtime.
  const params = new URLSearchParams(location.search);
  const mockParam = params.get("mock");
  const useMock = mockParam === "1" ? true : mockParam === "0" ? false : cfg.USE_MOCK;

  // ---- element refs ----
  const form = document.getElementById("card-form");
  const emailEl = document.getElementById("email");
  const linkedinEl = document.getElementById("linkedin_url");
  const toggleBtn = document.getElementById("manual-toggle");
  const manualWrap = document.getElementById("manual-fields");
  const headlineEl = document.getElementById("headline");
  const companyEl = document.getElementById("company");
  const interestEl = document.getElementById("interest");
  const submitBtn = document.getElementById("submit-btn");
  const formError = document.getElementById("form-error");

  const views = {
    form: document.getElementById("view-form"),
    loading: document.getElementById("view-loading"),
    result: document.getElementById("view-result"),
  };

  const resultImg = document.getElementById("result-img");
  const resultName = document.getElementById("result-name");
  const resultTitle = document.getElementById("result-title");
  const shareBtn = document.getElementById("share-btn");
  const downloadBtn = document.getElementById("download-btn");
  const againBtn = document.getElementById("again-btn");

  let lastResult = null;

  // ---- view switching ----
  function show(view) {
    Object.entries(views).forEach(([k, el]) => (el.hidden = k !== view));
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  // ---- manual toggle ----
  let manualOpen = false;
  toggleBtn.addEventListener("click", () => {
    manualOpen = !manualOpen;
    toggleBtn.setAttribute("aria-expanded", String(manualOpen));
    manualWrap.hidden = !manualOpen;
    if (!manualOpen) clearManualErrors();
  });

  // ---- validation helpers ----
  function setError(el, msg) {
    el.classList.toggle("invalid", Boolean(msg));
    const slot = document.querySelector(`[data-error-for="${el.id}"]`);
    if (slot) {
      slot.textContent = msg || "";
      slot.classList.toggle("show", Boolean(msg));
    }
    return !msg;
  }
  function clearManualErrors() {
    [headlineEl, companyEl, interestEl].forEach((el) => setError(el, ""));
  }

  function validEmail(v) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);
  }

  function validate() {
    let ok = true;
    formError.hidden = true;

    const email = emailEl.value.trim();
    if (!email) ok = setError(emailEl, "Email is required") && ok;
    else if (!validEmail(email)) ok = setError(emailEl, "Enter a valid email") && ok;
    else setError(emailEl, "");

    const linkedin = linkedinEl.value.trim();
    if (linkedin && !/linkedin\.com\/in\//i.test(linkedin)) {
      ok = setError(linkedinEl, "Looks like that isn't a profile URL") && ok;
    } else {
      setError(linkedinEl, "");
    }

    // Manual fields are REQUIRED when no LinkedIn URL is provided.
    if (!linkedin) {
      if (!manualOpen) {
        manualOpen = true;
        toggleBtn.setAttribute("aria-expanded", "true");
        manualWrap.hidden = false;
      }
      const h = headlineEl.value.trim();
      const c = companyEl.value.trim();
      const i = interestEl.value.trim();
      if (!h) ok = setError(headlineEl, "Required without LinkedIn") && ok;
      else setError(headlineEl, "");
      if (!c) ok = setError(companyEl, "Required without LinkedIn") && ok;
      else setError(companyEl, "");
      if (!i) ok = setError(interestEl, "Required without LinkedIn") && ok;
      else setError(interestEl, "");
    } else {
      clearManualErrors();
    }

    if (!ok && !formError.textContent) {
      formError.textContent = "Add a LinkedIn URL, or fill in the manual fields.";
    }
    return ok;
  }

  function buildPayload() {
    const linkedin = linkedinEl.value.trim();
    const useManual = !linkedin;
    return {
      email: emailEl.value.trim(),
      linkedin_url: linkedin || null,
      manual: useManual
        ? {
            headline: headlineEl.value.trim(),
            company: companyEl.value.trim(),
            interest: interestEl.value.trim(),
          }
        : null,
    };
  }

  // ---- network ----
  async function callBackend(payload) {
    if (useMock) return window.FLASHCARD_MOCK(payload);

    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), 60000); // generation can be slow
    try {
      const res = await fetch(cfg.API_BASE + cfg.ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: ctrl.signal,
      });
      if (!res.ok) throw new Error(`Server returned ${res.status}`);
      return await res.json();
    } finally {
      clearTimeout(t);
    }
  }

  // ---- submit ----
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validate()) return;

    submitBtn.classList.add("loading");
    submitBtn.disabled = true;
    show("loading");

    try {
      const data = await callBackend(buildPayload());
      if (!data || !data.image_url) throw new Error("No card came back");
      lastResult = data;
      renderResult(data);
      show("result");
    } catch (err) {
      console.error(err);
      show("form");
      formError.hidden = false;
      formError.textContent =
        err.name === "AbortError"
          ? "That took too long. Give it another shot."
          : "Something went sideways generating your card. Try again.";
    } finally {
      submitBtn.classList.remove("loading");
      submitBtn.disabled = false;
    }
  });

  // ---- result rendering ----
  function renderResult(data) {
    resultImg.src = data.image_url;
    resultName.textContent = data.name || "";
    const bits = [data.title, data.company].filter(Boolean);
    resultTitle.textContent = bits.join(" · ");
    downloadBtn.href = data.image_url;
  }

  // ---- share / download ----
  shareBtn.addEventListener("click", async () => {
    const shareData = {
      title: "My FlashCard hero card",
      text: `${lastResult?.name || "Check out"} — forged at RunPod Flash Hack Day ⚡`,
      url: location.href,
    };

    // Try sharing the actual image file where supported.
    try {
      const file = await toShareableFile(lastResult.image_url);
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
        await navigator.share({ ...shareData, files: [file] });
        return;
      }
      if (navigator.share) {
        await navigator.share(shareData);
        return;
      }
    } catch (err) {
      if (err.name === "AbortError") return; // user dismissed the sheet
    }

    // Fallback: copy the page link.
    try {
      await navigator.clipboard.writeText(location.href);
      flash(shareBtn, "Link copied!");
    } catch {
      flash(shareBtn, "Long-press the card to save");
    }
  });

  async function toShareableFile(url) {
    try {
      const blob = await (await fetch(url)).blob();
      const ext = blob.type.includes("svg") ? "svg" : blob.type.split("/")[1] || "png";
      return new File([blob], `flashcard.${ext}`, { type: blob.type });
    } catch {
      return null;
    }
  }

  function flash(btn, msg) {
    const label = btn.querySelector(".cta-label");
    const original = label.textContent;
    label.textContent = msg;
    setTimeout(() => (label.textContent = original), 1800);
  }

  // ---- make another ----
  againBtn.addEventListener("click", () => {
    formError.hidden = true;
    show("form");
  });

  // Pre-fill email if it came in via the QR link (?email=...).
  const qEmail = params.get("email");
  if (qEmail) emailEl.value = qEmail;
})();

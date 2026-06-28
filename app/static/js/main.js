(function () {
  "use strict";

  /* ---------------------------------------------------------------------
     Theme toggle (dark / light), persisted in localStorage
     --------------------------------------------------------------------- */
  function initTheme() {
    var root = document.documentElement;
    var saved = localStorage.getItem("echovault-theme");
    if (saved) root.setAttribute("data-theme", saved);

    document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
      updateThemeIcon(btn, root.getAttribute("data-theme") || "dark");
      btn.addEventListener("click", function () {
        var current = root.getAttribute("data-theme") === "light" ? "light" : "dark";
        var next = current === "light" ? "dark" : "light";
        root.setAttribute("data-theme", next);
        localStorage.setItem("echovault-theme", next);
        document.querySelectorAll("[data-theme-toggle]").forEach(function (b) {
          updateThemeIcon(b, next);
        });
      });
    });
  }

  function updateThemeIcon(btn, theme) {
    var sun = btn.querySelector(".icon-sun");
    var moon = btn.querySelector(".icon-moon");
    if (!sun || !moon) return;
    sun.style.display = theme === "light" ? "none" : "block";
    moon.style.display = theme === "light" ? "block" : "none";
  }

  /* ---------------------------------------------------------------------
     Mobile nav toggle
     --------------------------------------------------------------------- */
  function initNavToggle() {
    var toggle = document.querySelector("[data-nav-toggle]");
    var links = document.querySelector("[data-nav-links]");
    if (!toggle || !links) return;
    toggle.addEventListener("click", function () {
      links.classList.toggle("is-open");
    });
  }

  /* ---------------------------------------------------------------------
     Dismissible flash messages, auto-hide after a few seconds
     --------------------------------------------------------------------- */
  function initFlashes() {
    document.querySelectorAll(".flash").forEach(function (flash) {
      var closeBtn = flash.querySelector("[data-flash-close]");
      if (closeBtn) closeBtn.addEventListener("click", function () { flash.remove(); });
      setTimeout(function () {
        flash.style.transition = "opacity 0.4s ease";
        flash.style.opacity = "0";
        setTimeout(function () { flash.remove(); }, 400);
      }, 6000);
    });
  }

  /* ---------------------------------------------------------------------
     Password visibility toggle
     --------------------------------------------------------------------- */
  function initPasswordToggles() {
    document.querySelectorAll("[data-toggle-password]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var input = document.getElementById(btn.getAttribute("data-toggle-password"));
        if (!input) return;
        input.type = input.type === "password" ? "text" : "password";
        btn.classList.toggle("is-visible");
      });
    });
  }

  /* ---------------------------------------------------------------------
     Live password strength meter (mirrors app/utils.py password_strength)
     --------------------------------------------------------------------- */
  function scorePassword(password) {
    password = password || "";
    var rules = {
      length: password.length >= 8,
      upper: /[A-Z]/.test(password),
      lower: /[a-z]/.test(password),
      digit: /\d/.test(password),
    };
    var score = Object.keys(rules).filter(function (k) { return rules[k]; }).length;
    return score;
  }

  function initStrengthMeter() {
    var input = document.querySelector("[data-password-strength-input]");
    var meter = document.querySelector("[data-password-strength-meter]");
    if (!input || !meter) return;
    input.addEventListener("input", function () {
      meter.setAttribute("data-score", scorePassword(input.value));
    });
  }

  /* ---------------------------------------------------------------------
     Character counter for the secret-message textarea
     --------------------------------------------------------------------- */
  function initCharCounter() {
    var textarea = document.querySelector("[data-char-counter-input]");
    var counter = document.querySelector("[data-char-counter-output]");
    if (!textarea || !counter) return;

    function update() {
      var max = parseInt(counter.getAttribute("data-max") || "0", 10);
      var len = textarea.value.length;
      counter.textContent = max ? len + " / " + max + " characters" : len + " characters";
      counter.classList.toggle("is-over", max > 0 && len > max);
    }
    textarea.addEventListener("input", update);
    update();
  }

  /* ---------------------------------------------------------------------
     Algorithm choice -> updates the max-character hint + counter limit
     --------------------------------------------------------------------- */
  function initAlgoCapacity() {
    var radios = document.querySelectorAll("[data-algo-radio]");
    var counter = document.querySelector("[data-char-counter-output]");
    if (!radios.length) return;

    function applyCapacity() {
      var checked = document.querySelector("[data-algo-radio]:checked");
      if (!checked || !counter) return;
      var capacity = checked.getAttribute("data-capacity");
      if (capacity) counter.setAttribute("data-max", capacity);
      var textarea = document.querySelector("[data-char-counter-input]");
      if (textarea) textarea.dispatchEvent(new Event("input"));
    }
    radios.forEach(function (r) { r.addEventListener("change", applyCapacity); });
    applyCapacity();
  }

  /* ---------------------------------------------------------------------
     Drag & drop upload zone + audio preview + capacity lookup
     --------------------------------------------------------------------- */
  function humanSize(bytes) {
    var units = ["B", "KB", "MB", "GB"];
    var i = 0;
    var size = bytes;
    while (size >= 1024 && i < units.length - 1) { size /= 1024; i++; }
    return size.toFixed(1) + " " + units[i];
  }

  function initDropzone() {
    var zone = document.querySelector("[data-dropzone]");
    if (!zone) return;

    var input = zone.querySelector("input[type=file]");
    var chip = document.querySelector("[data-file-chip]");
    var nameEl = document.querySelector("[data-file-name]");
    var sizeEl = document.querySelector("[data-file-size]");
    var player = document.querySelector("[data-audio-preview]");
    var infoUrl = zone.getAttribute("data-info-url");
    var capacityHintLsb = document.querySelector("[data-capacity-lsb]");
    var capacityHintPhase = document.querySelector("[data-capacity-phase]");

    zone.addEventListener("click", function (e) {
      if (e.target.tagName !== "INPUT") input.click();
    });

    ["dragenter", "dragover"].forEach(function (evt) {
      zone.addEventListener(evt, function (e) {
        e.preventDefault();
        zone.classList.add("is-dragover");
      });
    });
    ["dragleave", "drop"].forEach(function (evt) {
      zone.addEventListener(evt, function (e) {
        e.preventDefault();
        zone.classList.remove("is-dragover");
      });
    });
    zone.addEventListener("drop", function (e) {
      if (e.dataTransfer.files.length) {
        input.files = e.dataTransfer.files;
        handleFile(e.dataTransfer.files[0]);
      }
    });
    input.addEventListener("change", function () {
      if (input.files.length) handleFile(input.files[0]);
    });

    function handleFile(file) {
      if (chip) chip.style.display = "flex";
      if (nameEl) nameEl.textContent = file.name;
      if (sizeEl) sizeEl.textContent = humanSize(file.size);

      if (player) {
        player.src = URL.createObjectURL(file);
        player.style.display = "block";
      }

      if (infoUrl) {
        var formData = new FormData();
        formData.append("audio_file", file);
        var csrfToken = document.querySelector('meta[name="csrf-token"]');
        fetch(infoUrl, {
          method: "POST",
          body: formData,
          headers: csrfToken ? { "X-CSRFToken": csrfToken.content } : {},
        })
          .then(function (res) { return res.json(); })
          .then(function (data) {
            if (data.error) return;
            if (capacityHintLsb) capacityHintLsb.textContent = data.lsb_capacity + " characters";
            if (capacityHintPhase) capacityHintPhase.textContent = data.phase_capacity + " characters";

            document.querySelectorAll("[data-algo-radio]").forEach(function (radio) {
              var cap = radio.value === "phase" ? data.phase_capacity : data.lsb_capacity;
              radio.setAttribute("data-capacity", cap);
            });
            initAlgoCapacity();
          })
          .catch(function () { /* capacity is a nice-to-have; ignore network errors */ });
      }
    }
  }

  /* ---------------------------------------------------------------------
     Submit-button loading state (spinner + disable) for long actions
     --------------------------------------------------------------------- */
  function initFormLoadingState() {
    document.querySelectorAll("form[data-loading-form]").forEach(function (form) {
      form.addEventListener("submit", function () {
        var btn = form.querySelector("[data-submit-btn]");
        if (!btn) return;
        btn.dataset.originalText = btn.innerHTML;
        btn.innerHTML = '<span class="spinner"></span> ' + (btn.getAttribute("data-loading-text") || "Working\u2026");
        btn.disabled = true;
      });
    });
  }

  /* ---------------------------------------------------------------------
     Phase Coding can't fit an encrypted token, so disable the password
     field whenever it's selected (mirrors the server-side check).
     --------------------------------------------------------------------- */
  function initPhasePasswordLock() {
    var radios = document.querySelectorAll("[data-algo-radio]");
    var passwordField = document.querySelector("[data-password-field]");
    if (!radios.length || !passwordField) return;

    var input = passwordField.querySelector("input");

    function apply() {
      var checked = document.querySelector("[data-algo-radio]:checked");
      var isPhase = checked && checked.value === "phase";
      input.disabled = !!isPhase;
      passwordField.style.opacity = isPhase ? "0.5" : "1";
      if (isPhase) input.value = "";
    }
    radios.forEach(function (r) { r.addEventListener("change", apply); });
    apply();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initTheme();
    initNavToggle();
    initFlashes();
    initPasswordToggles();
    initStrengthMeter();
    initCharCounter();
    initAlgoCapacity();
    initDropzone();
    initFormLoadingState();
    initPhasePasswordLock();
  });
})();

(() => {
  const navbarToggler = document.querySelector(".navbar-toggler[data-bs-target]");
  const navbarTarget = navbarToggler
    ? document.querySelector(navbarToggler.dataset.bsTarget)
    : null;

  if (navbarToggler && navbarTarget) {
    navbarToggler.addEventListener("click", () => {
      const isExpanded = navbarToggler.getAttribute("aria-expanded") === "true";
      navbarTarget.classList.toggle("show", !isExpanded);
      navbarToggler.setAttribute("aria-expanded", String(!isExpanded));
    });
  }

  document.addEventListener("click", (event) => {
    const target = event.target;
    const dismissButton =
      target instanceof Element
        ? target.closest("[data-bs-dismiss='alert']")
        : null;
    const alert = dismissButton?.closest(".alert-dismissible");

    if (!alert) return;
    alert.classList.remove("show");
    window.setTimeout(() => alert.remove(), 150);
  });

  const form = document.querySelector('form[data-auth-form="login"]');
  if (!(form instanceof HTMLFormElement)) return;

  const identifier = form.querySelector("#identifier");
  const password = form.querySelector("#password");

  const setFieldMessage = (input, message) => {
    const output = input
      ?.closest(".mb-3, .mb-4")
      ?.querySelector(".js-field-error");
    if (output) output.textContent = message;
  };

  const validateRequiredField = (input, label) => {
    if (!input || input.value.trim()) return "";
    return `Completa ${label}.`;
  };

  identifier?.addEventListener("input", () => {
    const requiredMessage = validateRequiredField(
      identifier,
      "el correo electrónico o nombre de usuario",
    );
    const lengthMessage =
      identifier.value && (identifier.value.length < 6 || identifier.value.length > 40)
        ? "El correo o usuario debe tener entre 6 y 40 caracteres."
        : "";
    setFieldMessage(identifier, requiredMessage || lengthMessage);
  });
  password?.addEventListener("input", () => {
    const requiredMessage = validateRequiredField(password, "la contraseña");
    const lengthMessage =
      password.value && (password.value.length < 10 || password.value.length > 64)
        ? "La contraseña debe tener entre 10 y 64 caracteres."
        : "";
    setFieldMessage(password, requiredMessage || lengthMessage);
  });

  form.addEventListener("submit", (event) => {
    setFieldMessage(
      identifier,
      validateRequiredField(identifier, "el correo electrónico o nombre de usuario"),
    );
    setFieldMessage(
      password,
      validateRequiredField(password, "la contraseña"),
    );
    form.classList.add("was-validated");
    if (!form.checkValidity()) {
      event.preventDefault();
      form.reportValidity();
    }
  });
})();

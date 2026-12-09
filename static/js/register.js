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

  const form = document.querySelector('form[data-auth-form="register"]');
  if (!(form instanceof HTMLFormElement)) return;

  const password = form.querySelector("#id_password");
  const confirmation = form.querySelector("#id_confirmar");

  if (password) {
    password.minLength = 10;
    password.maxLength = 64;
  }
  if (confirmation) {
    confirmation.minLength = 10;
    confirmation.maxLength = 64;
  }

  const validateConfirmation = () => {
    if (!password || !confirmation) return;
    confirmation.setCustomValidity(
      confirmation.value && confirmation.value !== password.value
        ? "Las contraseñas no coinciden."
        : "",
    );
  };

  password?.addEventListener("input", validateConfirmation);
  confirmation?.addEventListener("input", validateConfirmation);

  form.addEventListener("submit", (event) => {
    validateConfirmation();
    form.classList.add("was-validated");
    if (!form.checkValidity()) {
      event.preventDefault();
      form.reportValidity();
    }
  });
})();

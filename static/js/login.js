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

  form.addEventListener("submit", (event) => {
    form.classList.add("was-validated");
    if (!form.checkValidity()) {
      event.preventDefault();
      form.reportValidity();
    }
  });
})();

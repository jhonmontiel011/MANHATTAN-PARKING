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

  const rules = {
    id_nombres: { label: "los nombres", min: 2, max: 30 },
    id_apellidos: { label: "los apellidos", min: 2, max: 30 },
    id_documento: { label: "el documento", min: 5, max: 15, numeric: true },
    id_telefono: { label: "el teléfono", min: 7, max: 12, numeric: true },
    id_email: { label: "el correo electrónico", min: 6, max: 40, email: true },
    id_password: { label: "la contraseña", min: 10, max: 64 },
    id_confirmar: { label: "la confirmación", min: 10, max: 64 },
  };

  const setFieldMessage = (input, message) => {
    const container = input.closest(".col-md-6");
    const output = container?.querySelector(
      `.js-field-error[data-for="${input.id}"]`,
    );
    if (output) output.textContent = message;
  };

  const validateField = (input) => {
    const rule = rules[input.id];
    if (!rule) return "";
    if (!input.value.trim()) return `Completa ${rule.label}.`;
    if (rule.numeric && !/^[0-9]+$/.test(input.value)) {
      return `El ${rule.label.slice(3)} solo puede contener números.`;
    }
    if (rule.email && input.validity.typeMismatch) {
      return "Ingresa un correo electrónico válido.";
    }
    if (input.value.length < rule.min) {
      return `${rule.label[0].toUpperCase()}${rule.label.slice(1)} debe tener al menos ${rule.min} caracteres.`;
    }
    if (input.value.length > rule.max) {
      return `${rule.label[0].toUpperCase()}${rule.label.slice(1)} no debe superar ${rule.max} caracteres.`;
    }
    return "";
  };

  Object.keys(rules).forEach((id) => {
    const input = form.querySelector(`#${id}`);
    if (!(input instanceof HTMLInputElement)) return;
    const rule = rules[id];
    input.minLength = rule.min;
    input.maxLength = rule.max;
    input.required = true;
    if (rule.numeric) {
      input.inputMode = "numeric";
      input.pattern = "[0-9]+";
    }
    input.addEventListener("input", () => {
      const containsNonDigits = rule.numeric && /[^0-9]/.test(input.value);
      if (rule.numeric) input.value = input.value.replace(/[^0-9]/g, "");
      if (containsNonDigits) {
        setFieldMessage(input, `El ${rule.label.slice(3)} solo puede contener números.`);
        return;
      }
      setFieldMessage(input, validateField(input));
      if (input === password || input === confirmation) validateConfirmation();
    });
    input.addEventListener("blur", () => {
      setFieldMessage(input, validateField(input));
    });
  });

  const validateConfirmation = () => {
    if (!password || !confirmation) return;
    const mismatch =
      confirmation.value && confirmation.value !== password.value;
    confirmation.setCustomValidity(
      mismatch ? "Las contraseñas no coinciden." : "",
    );
    if (confirmation.value) {
      setFieldMessage(
        confirmation,
        mismatch ? "Las contraseñas no coinciden." : "",
      );
    }
  };

  password?.addEventListener("input", validateConfirmation);
  confirmation?.addEventListener("input", validateConfirmation);

  form.addEventListener("submit", (event) => {
    validateConfirmation();
    Object.keys(rules).forEach((id) => {
      const input = form.querySelector(`#${id}`);
      if (input instanceof HTMLInputElement) {
        setFieldMessage(input, validateField(input));
      }
    });
    form.classList.add("was-validated");
    if (!form.checkValidity()) {
      event.preventDefault();
      form.reportValidity();
    }
  });
})();

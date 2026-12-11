(() => {
  const form = document.querySelector("[data-admin-reservation-form]");
  if (!(form instanceof HTMLFormElement)) return;

  const client = form.querySelector("#id_cliente");
  const vehicle = form.querySelector("#id_vehiculo");
  if (!(client instanceof HTMLSelectElement) || !(vehicle instanceof HTMLSelectElement)) {
    console.error("The admin reservation form is missing its client or vehicle selector.");
    return;
  }

  const filterVehicles = () => {
    const clientId = client.value;
    const placeholder = vehicle.options[0];
    placeholder.textContent = clientId
      ? "Selecciona un vehículo"
      : "Selecciona un cliente primero";

    for (const option of Array.from(vehicle.options).slice(1)) {
      const belongsToClient = option.dataset.clientId === clientId;
      option.hidden = !belongsToClient;
      option.disabled = !belongsToClient;
      if (!belongsToClient && option.selected) vehicle.value = "";
    }
  };

  client.addEventListener("change", filterVehicles);
  filterVehicles();
})();

(() => {
  const widget = document.querySelector("[data-location-globe]");
  if (!(widget instanceof HTMLElement)) return;

  const trigger = widget.querySelector("[data-globe-trigger]");
  const map = widget.querySelector(".hero-location-map");
  const reset = widget.querySelector("[data-globe-reset]");
  const frame = map?.querySelector("iframe[data-map-src]");
  const globe = widget.querySelector(".hero-globe");
  const surface = globe?.querySelector("[data-globe-surface]");
  const mapUrl = frame?.getAttribute("data-map-src");

  if (
    !(trigger instanceof HTMLButtonElement) ||
    !(map instanceof HTMLElement) ||
    !(reset instanceof HTMLButtonElement) ||
    !(frame instanceof HTMLIFrameElement) ||
    !(globe instanceof SVGSVGElement) ||
    !(surface instanceof SVGGElement)
  ) {
    return;
  }
  if (!mapUrl) {
    console.error("The location map URL is missing.");
    return;
  }

  let pointerId = null;
  let previousX = 0;
  let previousY = 0;
  let startX = 0;
  let startY = 0;
  let rotationY = 0;
  let rotationX = 0;
  let isDragging = false;
  let dragged = false;
  let suppressClickUntil = 0;

  globe.addEventListener("pointerdown", (event) => {
    if (event.pointerType === "mouse" && event.button !== 0) return;
    pointerId = event.pointerId;
    previousX = startX = event.clientX;
    previousY = startY = event.clientY;
    isDragging = true;
    dragged = false;
    globe.setPointerCapture(pointerId);
    event.preventDefault();
  });

  globe.addEventListener("pointermove", (event) => {
    if (!isDragging || event.pointerId !== pointerId) return;
    const deltaX = event.clientX - previousX;
    const deltaY = event.clientY - previousY;
    previousX = event.clientX;
    previousY = event.clientY;

    if (Math.hypot(event.clientX - startX, event.clientY - startY) > 4) {
      dragged = true;
    }
    if (!dragged) return;

    rotationY += deltaX * 0.8;
    rotationX = Math.max(-55, Math.min(55, rotationX + deltaY * 0.55));
    surface.style.transform = `rotateY(${rotationY}deg) rotateX(${rotationX}deg)`;
  });

  const finishDrag = (event) => {
    if (!isDragging || event.pointerId !== pointerId) return;
    isDragging = false;
    if (globe.hasPointerCapture(pointerId)) globe.releasePointerCapture(pointerId);
    if (dragged) suppressClickUntil = Date.now() + 400;
    pointerId = null;
  };

  globe.addEventListener("pointerup", finishDrag);
  globe.addEventListener("pointercancel", finishDrag);

  const openMap = () => {
    map.hidden = false;
    if (!frame.hasAttribute("src")) {
      frame.src = mapUrl;
    }

    window.requestAnimationFrame(() => {
      widget.classList.add("is-zoomed");
      trigger.setAttribute("aria-expanded", "true");
      trigger.setAttribute("aria-label", "Ubicación en el mapa de Google Maps");
    });
  };

  const closeMap = () => {
    widget.classList.remove("is-zoomed");
    trigger.setAttribute("aria-expanded", "false");
    trigger.setAttribute(
      "aria-label",
      "Acercar al Parque de Bello en el globo terráqueo",
    );
    window.setTimeout(() => {
      map.hidden = true;
      trigger.focus();
    }, 420);
  };

  trigger.addEventListener("click", (event) => {
    if (Date.now() < suppressClickUntil) {
      event.preventDefault();
      return;
    }
    openMap();
  });
  reset.addEventListener("click", closeMap);
  widget.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && widget.classList.contains("is-zoomed")) {
      closeMap();
    }
  });
})();

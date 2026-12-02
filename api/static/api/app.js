(() => {
  const API = "/api/products/";
  const csrf = document.querySelector("[name=csrfmiddlewaretoken]").value;
  const $ = (id) => document.getElementById(id);
  const form = $("product-form");
  const money = new Intl.NumberFormat("es-PE", { style: "currency", currency: "PEN" });
  let debounce;

  async function request(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf, Accept: "application/json" },
      credentials: "same-origin",
      ...options,
    });
    if (res.status === 204) return null;
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw Object.assign(new Error("HTTP " + res.status), { data });
    return data;
  }

  async function checkHealth() {
    const dot = $("health-dot"), status = $("health-status"), detail = $("health-detail");
    try {
      const res = await fetch("/health/", { cache: "no-store" });
      const data = await res.json();
      const ok = res.ok && data.status === "ok";
      dot.className = "dot " + (ok ? "ok" : "bad");
      status.textContent = ok ? "Servicio operativo (200)" : `Degradado (${res.status})`;
      detail.textContent = ok
        ? `BD ${data.database.engine}: ${data.database.status} · ${data.database.latency_ms} ms · ${data.instance}`
        : `BD: ${data.database?.status ?? "desconocido"}`;
    } catch {
      dot.className = "dot bad";
      status.textContent = "Sin respuesta";
      detail.textContent = "No se pudo contactar /health/";
    }
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  async function loadProducts() {
    const params = new URLSearchParams();
    if ($("search").value.trim()) params.set("search", $("search").value.trim());
    if ($("filter-cat").value) params.set("categoria", $("filter-cat").value);
    params.set("page_size", "100");
    const rows = $("product-rows");
    try {
      const data = await request(API + "?" + params);
      const items = data.results ?? data;
      $("stat-count").textContent = data.count ?? items.length;
      $("stat-stock").textContent = items.reduce((a, p) => a + p.stock, 0).toLocaleString("es-PE");
      $("stat-value").textContent = money.format(items.reduce((a, p) => a + p.stock * parseFloat(p.precio), 0));
      rows.innerHTML = items.length
        ? items.map((p) => `
          <tr>
            <td>${p.id}</td>
            <td>${escapeHtml(p.nombre)}</td>
            <td><span class="tag">${escapeHtml(p.categoria_display)}</span></td>
            <td class="num">${money.format(p.precio)}</td>
            <td class="num ${p.stock < 5 ? "low" : ""}">${p.stock}</td>
            <td class="acts">
              <button class="btn small" data-edit="${p.id}">Editar</button>
              <button class="btn small danger" data-del="${p.id}">Eliminar</button>
            </td>
          </tr>`).join("")
        : `<tr><td colspan="6" class="muted">No hay productos registrados.</td></tr>`;
    } catch (e) {
      rows.innerHTML = `<tr><td colspan="6" class="msg err">Error al cargar productos (${e.message}).</td></tr>`;
    }
  }

  function setMsg(text, kind) {
    const m = $("form-msg");
    m.textContent = text;
    m.className = "msg " + (kind || "");
  }

  function resetForm() {
    form.reset();
    form.id.value = "";
    $("form-title").textContent = "Nuevo producto";
    $("cancel-btn").hidden = true;
  }

  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const id = form.id.value;
    const body = JSON.stringify({
      nombre: form.nombre.value,
      precio: form.precio.value,
      stock: parseInt(form.stock.value, 10),
      categoria: form.categoria.value,
    });
    try {
      await request(id ? `${API}${id}/` : API, { method: id ? "PUT" : "POST", body });
      setMsg(id ? "Producto actualizado." : "Producto creado.", "ok");
      resetForm();
      loadProducts();
    } catch (e) {
      const errs = e.data ? Object.entries(e.data).map(([k, v]) => `${k}: ${[].concat(v).join(" ")}`).join(" · ") : e.message;
      setMsg("Error: " + errs, "err");
    }
  });

  $("cancel-btn").addEventListener("click", () => { resetForm(); setMsg(""); });

  $("product-rows").addEventListener("click", async (ev) => {
    const editId = ev.target.dataset.edit, delId = ev.target.dataset.del;
    if (editId) {
      const p = await request(`${API}${editId}/`);
      form.id.value = p.id;
      form.nombre.value = p.nombre;
      form.precio.value = p.precio;
      form.stock.value = p.stock;
      form.categoria.value = p.categoria;
      $("form-title").textContent = `Editar producto #${p.id}`;
      $("cancel-btn").hidden = false;
      form.nombre.focus();
    } else if (delId && confirm(`¿Eliminar el producto #${delId}?`)) {
      await request(`${API}${delId}/`, { method: "DELETE" });
      setMsg(`Producto #${delId} eliminado.`, "ok");
      loadProducts();
    }
  });

  $("search").addEventListener("input", () => { clearTimeout(debounce); debounce = setTimeout(loadProducts, 250); });
  $("filter-cat").addEventListener("change", loadProducts);

  checkHealth();
  loadProducts();
  setInterval(checkHealth, 15000);
})();

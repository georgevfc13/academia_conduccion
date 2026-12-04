document.addEventListener("DOMContentLoaded", () => {
    // Validación de formularios en el lado del cliente (Bootstrap 5)
    const forms = document.querySelectorAll(".needs-validation");
    forms.forEach((form) => {
        form.addEventListener("submit", (event) => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add("was-validated");
        });
    });

    // Confirmación amigable antes de eliminar registros
    const deleteForms = document.querySelectorAll("form[data-confirm]");
    deleteForms.forEach((form) => {
        form.addEventListener("submit", (event) => {
            const msg = form.getAttribute("data-confirm") || "¿Confirmas eliminar este registro?";
            if (!window.confirm(msg)) {
                event.preventDefault();
            }
        });
    });

    // Botón de actualización de estado de nodos en el panel principal
    const refreshBtn = document.getElementById("btn-refresh-nodos");
    if (refreshBtn) {
        refreshBtn.addEventListener("click", async () => {
            refreshBtn.disabled = true;
            const originalHtml = refreshBtn.innerHTML;
            refreshBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Verificando...';
            try {
                const res = await fetch("/api/nodos");
                if (res.ok) {
                    const data = await res.json();
                    renderNodos(data.nodos || []);
                }
            } catch (err) {
                console.error("Error verificando nodos:", err);
            } finally {
                refreshBtn.disabled = false;
                refreshBtn.innerHTML = originalHtml;
            }
        });
    }
});

function renderNodos(nodos) {
    const container = document.getElementById("nodos-grid");
    if (!container) return;

    container.innerHTML = nodos
        .map((nodo) => {
            const dotClass = !nodo.configured ? "idle" : nodo.online ? "online" : "offline";
            const badgeClass = !nodo.configured
                ? "bg-secondary-subtle text-secondary"
                : nodo.online
                ? "bg-success-subtle text-success"
                : "bg-danger-subtle text-danger";
            const statusText = !nodo.configured
                ? "No configurado"
                : nodo.online
                ? `Activo · ${nodo.latency_ms} ms`
                : "Fuera de línea";

            return `
            <div class="col-md-4">
                <div class="border rounded-3 p-3 h-100 bg-light-subtle">
                    <div class="d-flex justify-content-between align-items-start mb-2">
                        <div class="d-flex align-items-center gap-2">
                            <span class="node-dot ${dotClass}"></span>
                            <strong class="small">${escapeHtml(nodo.label)}</strong>
                        </div>
                        <span class="badge ${badgeClass}">${escapeHtml(statusText)}</span>
                    </div>
                    <div class="text-muted small">
                        <div>Host: <code>${escapeHtml(nodo.host)}:${escapeHtml(String(nodo.port))}</code></div>
                        <div>Estudiantes en nodo: <strong>${nodo.estudiantes}</strong></div>
                    </div>
                </div>
            </div>`;
        })
        .join("");
}

function escapeHtml(str) {
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

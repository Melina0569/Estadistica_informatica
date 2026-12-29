// ---------- Utilidades ----------
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, c => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[c]));
const num = (n) => (n || n === 0) ? Number(n).toLocaleString("es-PE") : "—";
const ETIQUETAS_TABLAS_REVERSION = {
  estudiante: "Estudiantes",
  ingreso: "Ingresos",
  matricula: "Matrículas",
  facultad: "Facultades",
  programa: "Programas",
  especialidad: "Especialidades",
  sede: "Sedes",
  local: "Locales",
  ubigeo: "Ubigeos",
  beca: "Becas",
  colegio: "Colegios",
  discapacidad: "Discapacidades",
  movilidad: "Movilidades",
  documentos_pendientes: "Documentos pendientes",
  auditoria_correcciones: "Auditorías de correcciones",
  historial_cargas: "Historial de cargas",
  historial_cargas_cambios: "Cambios de cargas"
};
const periodoAcademicoLocal = (fecha = new Date()) => (
  `${fecha.getFullYear()}-${fecha.getMonth() < 6 ? "1" : "2"}`
);
const CLAVE_PERIODO_ACADEMICO = "dataunmsm.periodoAcademico";

function periodoAcademicoConfigurado() {
  return localStorage.getItem(CLAVE_PERIODO_ACADEMICO)
    || periodoAcademicoLocal();
}

function mostrarPeriodoAcademico() {
  const periodo = $("periodo-actual");
  if (!periodo) return;
  const valor = periodoAcademicoConfigurado();
  periodo.textContent = valor;
  periodo.title = "Haz clic para configurar el periodo académico";
}

function configurarPeriodoAcademico() {
  const actual = periodoAcademicoConfigurado().split("-");
  const anio = $("periodo-anio");
  const semestre = $("periodo-semestre");
  const error = $("periodo-error");
  if (!anio || !semestre) return;
  anio.innerHTML = "";
  for (let valor = new Date().getFullYear() - 2; valor <= new Date().getFullYear() + 3; valor += 1) {
    anio.insertAdjacentHTML("beforeend", `<option value="${valor}">${valor}</option>`);
  }
  anio.value = actual[0];
  semestre.value = actual[1] || "1";
  actualizarVistaPreviaPeriodo();
  error.hidden = true;
  $("periodo-modal").hidden = false;
  semestre.focus();
}

function actualizarVistaPreviaPeriodo() {
  const preview = $("periodo-preview-valor");
  const anio = $("periodo-anio")?.value;
  const semestre = $("periodo-semestre")?.value;
  if (preview && anio && semestre) preview.textContent = `${anio}-${semestre}`;
}

function cerrarConfiguracionPeriodo() {
  const modal = $("periodo-modal");
  if (modal) modal.hidden = true;
}

function guardarPeriodoAcademico() {
  const anio = $("periodo-anio")?.value;
  const semestre = $("periodo-semestre")?.value;
  const error = $("periodo-error");
  if (!/^\d{4}$/.test(anio || "") || !["1", "2"].includes(semestre)) {
    error.textContent = "Selecciona un año y un semestre válidos.";
    error.hidden = false;
    return;
  }
  localStorage.setItem(CLAVE_PERIODO_ACADEMICO, `${anio}-${semestre}`);
  mostrarPeriodoAcademico();
  cerrarConfiguracionPeriodo();
}

function inicializarPeriodoAcademico() {
  const periodo = $("periodo-actual");
  if (!periodo || periodo.dataset.inicializado === "true") return;
  mostrarPeriodoAcademico();
  periodo.addEventListener("click", configurarPeriodoAcademico);
  $("configurar-periodo")?.addEventListener(
    "click",
    configurarPeriodoAcademico
  );
  $("cerrar-periodo")?.addEventListener("click", cerrarConfiguracionPeriodo);
  $("cancelar-periodo")?.addEventListener("click", cerrarConfiguracionPeriodo);
  $("guardar-periodo")?.addEventListener("click", guardarPeriodoAcademico);
  $("periodo-anio")?.addEventListener("change", actualizarVistaPreviaPeriodo);
  $("periodo-semestre")?.addEventListener("change", actualizarVistaPreviaPeriodo);
  document.querySelector("[data-cerrar-periodo]")?.addEventListener(
    "click",
    cerrarConfiguracionPeriodo
  );
  periodo.dataset.inicializado = "true";
}

// ---------- Componentes (sidebar, header, footer) ----------
async function cargarComponente(id, ruta) {
  const el = $(id);
  if (!el) return;
  el.innerHTML = await (await fetch(ruta)).text();
  if (id === "sidebar") inicializarPeriodoAcademico();
}

function marcarNavActivo() {
  const prefijo = window.DATAUNMSM_BASE_PATH || "";
  const actual = location.pathname.startsWith(`${prefijo}/`)
    ? location.pathname.slice(prefijo.length)
    : location.pathname;
  document.querySelectorAll(".nav-link").forEach(a => {
    const ruta = `/${a.dataset.path.replace(/^\/+/, "")}`;
    const activo = ruta.endsWith("/")
      ? actual.startsWith(ruta)
      : actual === ruta || (ruta === "/index.html" && actual === "/");
    a.classList.toggle("active", activo);
    if (activo) a.setAttribute("aria-current", "page");
  });
}

function iniciarReloj() {
  const fecha = $("header-date"), hora = $("header-time");
  if (!fecha || !hora) return;
  const tick = () => {
    const d = new Date();
    fecha.textContent = d.toLocaleDateString("es-PE", { day: "numeric", month: "long", year: "numeric" });
    hora.textContent = d.toLocaleTimeString("es-PE", { hour: "2-digit", minute: "2-digit" });
  };
  tick();
  setInterval(tick, 30000);
}

function iniciarCarruselTiposPlanilla() {
  const carrusel = document.querySelector(".dashboard-upload-carousel");
  const viewport = carrusel?.querySelector(".dashboard-upload-viewport");
  const track = carrusel?.querySelector(".dashboard-upload-track");
  const controles = carrusel?.querySelectorAll("[data-dashboard-carousel-direction]");
  if (!carrusel || !viewport || !track || !controles?.length) return;

  let indice = 0;
  let intervalo = null;

  const actualizar = () => {
    const tarjetas = track.querySelectorAll(".filter-pill");
    const visibles = window.innerWidth <= 420 ? 1 : 2;
    const maximo = Math.max(0, tarjetas.length - visibles);
    indice = indice > maximo ? 0 : indice;
    const ancho = tarjetas[0]?.getBoundingClientRect().width || 0;
    const espacio = tarjetas.length > 1
      ? tarjetas[1].getBoundingClientRect().left
        - tarjetas[0].getBoundingClientRect().right
      : 0;
    track.style.transform = `translateX(-${Math.round(indice * (ancho + espacio))}px)`;
  };

  const mover = (direccion) => {
    const visibles = window.innerWidth <= 420 ? 1 : 2;
    const maximo = Math.max(0, track.children.length - visibles);
    indice = direccion > 0
      ? (indice >= maximo ? 0 : indice + 1)
      : (indice <= 0 ? maximo : indice - 1);
    actualizar();
    iniciar();
  };

  const iniciar = () => {
    window.clearInterval(intervalo);
    intervalo = window.setInterval(() => mover(1), 4500);
  };

  controles.forEach((control) => {
    control.addEventListener("click", () => mover(Number(control.dataset.dashboardCarouselDirection)));
  });
  window.addEventListener("resize", actualizar);
  carrusel.addEventListener("mouseenter", () => window.clearInterval(intervalo));
  carrusel.addEventListener("mouseleave", iniciar);
  actualizar();
  iniciar();
}

// ---------- Dashboard ----------
const BADGES = {
  completado: {
    clase: "badge-ok",
    texto: "Completado",
    accion: "Abrir planilla",
    icono: "open_in_new",
    deshabilitado: false
  },
  observaciones: {
    clase: "badge-obs",
    texto: "Con observaciones",
    accion: "Ver detalle",
    icono: "visibility",
    deshabilitado: false
  },
  revision: {
    clase: "badge-rev",
    texto: "En revisión",
    accion: "Ver detalle",
    icono: "visibility",
    deshabilitado: false
  },
  eliminado: {
    clase: "badge-eliminado",
    texto: "Eliminado",
    accion: "Planilla eliminada",
    icono: "block",
    deshabilitado: true
  },
  reversionParcial: {
    clase: "badge-obs",
    texto: "Reversión parcial",
    accion: "Datos conservados",
    icono: "info",
    deshabilitado: true
  }
};

function pintarResumen(r) {
  $("kpi-archivos").textContent        = num(r.archivosHoy);
  $("kpi-validadas").textContent       = num(r.validados);
  $("kpi-observadas").textContent      = num(r.conObservaciones);
  $("kpi-registros").textContent       = num(r.registrosProcesados);
  $("kpi-inconsistencias").textContent = num(r.inconsistencias);
  const periodo = $("periodo-actual");
  if (periodo) {
    const periodoActual = periodoAcademicoConfigurado();
    periodo.textContent = periodoActual;
    periodo.title = `Periodo configurado: ${periodoActual}`;
  }
}

function filaArchivo(a) {
  const estado = String(a.estado || "").trim().toLowerCase();

  const clave = estado === "revertida parcialmente"
    ? "reversionParcial"
    : estado === "eliminado"
      ? "eliminado"
      : estado.includes("observ")
        ? "observaciones"
        : estado.includes("complet") ||
          estado === "validado" ||
          estado === "apto"
          ? "completado"
          : "revision";

  const b = BADGES[clave];

  const botonAccion = b.deshabilitado
    ? `
      <button
        type="button"
        class="action-btn"
        disabled
        aria-disabled="true"
        title="${clave === "reversionParcial"
          ? "La reversión fue parcial; se conservaron registros relacionados."
          : "Esta carga fue revertida."}"
      >
        ${b.accion}
        <span class="material-symbols-outlined text-sm">
          ${b.icono}
        </span>
      </button>
    `
    : `
      <a
        class="action-btn"
        href="frontend/paginas/consultas/index.html?carga=${encodeURIComponent(a.id)}"
      >
        ${b.accion}
        <span class="material-symbols-outlined text-sm">
          ${b.icono}
        </span>
      </a>
    `;

  const botonEliminar = b.deshabilitado
    ? `
      <button
        type="button"
        class="action-btn"
        disabled
        aria-disabled="true"
        title="${clave === "reversionParcial"
          ? "La reversión fue parcial; esta carga ya no se puede revertir."
          : "Esta carga ya fue revertida."}"
      >
        ${clave === "reversionParcial" ? "Reversión parcial" : "Carga revertida"}
        <span class="material-symbols-outlined text-sm">
          ${clave === "reversionParcial" ? "info" : "block"}
        </span>
      </button>
    `
    : `
      <button
        type="button"
        class="action-btn js-eliminar-carga"
        data-id="${esc(a.id)}"
      >
        Revertir carga
        <span class="material-symbols-outlined text-sm">delete</span>
      </button>
    `;

  return `
    <tr class="dashboard-file-row hover:bg-surface-container-low transition-colors">
      <td class="dashboard-file-name py-space-sm px-space-md">
        <div class="dashboard-file-title">
          <span class="dashboard-file-icon material-symbols-outlined" aria-hidden="true">description</span>
          <span class="font-data-mono text-data-mono text-primary font-bold">${esc(a.nombre)}</span>
        </div>
        <div class="dashboard-file-meta font-data-mono-sm text-data-mono-sm text-outline">
          ${num(a.registros)} registros
        </div>
      </td>

      <td class="dashboard-file-type py-space-sm px-space-md">${esc(a.tipo)}</td>
      <td class="dashboard-file-dependency py-space-sm px-space-md font-medium">${esc(a.dependencia)}</td>

      <td class="dashboard-file-uploader py-space-sm px-space-md">
        <div class="font-medium">${esc(a.subidoPor)}</div>
        <div class="text-outline">${esc(a.cargo)}</div>
      </td>

      <td class="dashboard-file-time py-space-sm px-space-md font-data-mono-sm text-data-mono-sm text-on-surface-variant">
        ${esc(a.hora)}
      </td>

      <td class="dashboard-file-status py-space-sm px-space-md">
        <span class="badge ${b.clase}">
          <span class="dot"></span>${b.texto}
        </span>
      </td>

      <td class="dashboard-file-actions py-space-sm px-space-md text-right">
        <div class="dashboard-file-action-group flex justify-end gap-space-xs">
          ${botonAccion}
          ${botonEliminar}
        </div>
      </td>
    </tr>
  `;
}

function marcarBotonReversionCompletada(boton, parcial) {
  if (!boton) return;
  boton.disabled = true;
  boton.setAttribute("aria-disabled", "true");
  boton.removeAttribute("aria-busy");
  boton.classList.remove("js-eliminar-carga");
  boton.title = parcial
    ? "La reversión fue parcial; esta carga ya no se puede revertir."
    : "Esta carga ya fue revertida.";
  boton.innerHTML = `
    ${parcial ? "Reversión parcial" : "Carga revertida"}
    <span class="material-symbols-outlined text-sm">
      ${parcial ? "info" : "block"}
    </span>
  `;
}

function detalleConteosReversion(conteos, operacion) {
  const filas = Object.entries(conteos || {})
    .filter(([, cantidad]) => Number(cantidad) > 0);
  if (!filas.length) {
    const mensajes = {
      eliminar: "No se eliminarían registros nuevos.",
      restaurar: "No hay valores anteriores que restaurar.",
      conservar: "No se prevé conservar registros."
    };
    return `<p class="reversion-no-details">${mensajes[operacion]}</p>`;
  }

  return `
    <ul class="reversion-count-list">
      ${filas.map(([tabla, cantidad]) => `
        <li>
          <span>${esc(ETIQUETAS_TABLAS_REVERSION[tabla] || tabla.replace(/_/g, " "))}</span>
          <strong>${num(cantidad)}</strong>
        </li>
      `).join("")}
    </ul>
  `;
}

function confirmarReversion(previsualizacion) {
  const dialogo = $("reversion-dialog");
  const resumen = previsualizacion.resumen || {};
  const advertencias = previsualizacion.advertencias || [];
  $("reversion-nombre").textContent = previsualizacion.nombre || "Archivo sin nombre";
  $("reversion-total-eliminar").textContent = num(resumen.totalEliminar || 0);
  $("reversion-total-restaurar").textContent = num(resumen.totalRestaurar || 0);
  $("reversion-total-conservar").textContent = num(resumen.totalConservar || 0);
  $("reversion-detalle-eliminar").innerHTML =
    detalleConteosReversion(resumen.eliminar, "eliminar");
  $("reversion-detalle-restaurar").innerHTML =
    detalleConteosReversion(resumen.restaurar, "restaurar");
  $("reversion-detalle-conservar").innerHTML =
    detalleConteosReversion(resumen.conservar, "conservar");

  const listaAdvertencias = $("reversion-advertencias-lista");
  listaAdvertencias.innerHTML = advertencias
    .map((advertencia) => `<li>${esc(advertencia)}</li>`)
    .join("");
  $("reversion-advertencias").hidden = advertencias.length === 0;

  dialogo.returnValue = "";
  return new Promise((resolve) => {
    dialogo.addEventListener(
      "close",
      () => resolve(dialogo.returnValue === "confirm"),
      { once: true }
    );
    dialogo.showModal();
  });
}

let reversionEnCurso = false;

async function eliminarCarga(id) {
  if (reversionEnCurso) return;
  reversionEnCurso = true;

  const boton = document.querySelector(
    `.js-eliminar-carga[data-id="${CSS.escape(String(id))}"]`
  );
  const textoOriginal = boton ? boton.innerHTML : "";
  const progreso = $("eliminacion-progreso");
  const barra = $("eliminacion-barra");
  const porcentaje = $("eliminacion-porcentaje");
  const detalle = $("eliminacion-detalle");
  let porcentajeActual = 8;
  let progresoIntervalo = null;
  let completada = false;

  const actualizarProgreso = (valor) => {
    porcentajeActual = Math.max(0, Math.min(100, valor));
    barra.style.width = `${porcentajeActual}%`;
    porcentaje.textContent = `${porcentajeActual}%`;
    progreso.querySelector("[role='progressbar']")
      .setAttribute("aria-valuenow", String(porcentajeActual));
  };

  const detenerProgreso = () => {
    window.clearInterval(progresoIntervalo);
    progresoIntervalo = null;
  };

  try {
    if (boton) {
      boton.disabled = true;
      boton.setAttribute("aria-busy", "true");
      boton.textContent = "Calculando impacto...";
    }

    const previsualizacion = await API.previsualizarEliminacionCarga(id);
    if (!await confirmarReversion(previsualizacion)) {
      return;
    }

    progreso.hidden = false;
    document.body.classList.add("is-eliminando-carga");
    actualizarProgreso(8);
    progresoIntervalo = window.setInterval(() => {
      if (porcentajeActual >= 90) return;
      actualizarProgreso(porcentajeActual < 45 ? porcentajeActual + 5 : porcentajeActual + 2);
      detalle.textContent = porcentajeActual < 45
        ? "Preparando la reversión de los registros."
        : "Restaurando valores y eliminando registros creados.";
    }, 500);

    const resultado = await API.eliminarCarga(id);
    detenerProgreso();
    actualizarProgreso(100);
    barra.classList.add("is-complete");
    const advertencias = resultado.advertencias || [];
    const resumen = resultado.resumen || {};
    const parcial = String(resultado.estado || "").toLowerCase()
      === "revertida parcialmente";
    const estadoFinal = resultado.estado
      || (parcial ? "Revertida parcialmente" : "Eliminado");
    reversionesConfirmadas.set(String(resultado.id ?? id), estadoFinal);
    marcarBotonReversionCompletada(boton, parcial);
    detalle.textContent = parcial
      ? "Reversión parcial: algunos registros se conservaron."
      : "La carga fue revertida completamente.";
    completada = true;
    await cargarDashboard();
    await new Promise((resolve) => window.setTimeout(resolve, 800));
    if (parcial) {
      window.alert(
        `La reversión fue parcial. Se conservaron ` +
        `${num(resumen.totalConservar || 0)} registros por conflictos o relaciones.\n\n` +
        advertencias.join("\n")
      );
    }
  } catch (error) {
    detenerProgreso();
    progreso.hidden = true;
    document.body.classList.remove("is-eliminando-carga");
    console.error("Error al revertir la carga:", error);
    window.alert(
      error.message || "No se pudo revertir la carga."
    );
  } finally {
    detenerProgreso();
    progreso.hidden = true;
    document.body.classList.remove("is-eliminando-carga");
    barra.classList.remove("is-complete");
    if (boton && !completada && boton.isConnected) {
      boton.disabled = false;
      boton.removeAttribute("aria-busy");
      boton.innerHTML = textoOriginal;
    }
    reversionEnCurso = false;
  }
}

let archivos = [];
const reversionesConfirmadas = new Map();

function pintarTabla(lista) {
  const tbody = $("files-tbody");
  if (!lista.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty-state">
      ${archivos.length ? "Ningún archivo coincide con el filtro." : 'Aún no hay planillas cargadas. <a href="frontend/paginas/carga/index.html">Cargar un archivo Excel</a>'}
    </td></tr>`;
  } else {
    tbody.innerHTML = lista.map(filaArchivo).join("");
  }
  $("rows-count-indicator").textContent = `Mostrando ${lista.length} de ${archivos.length} archivos`;
}

function filtrarTabla() {
  const q = $("table-search-input").value.toLowerCase().trim();
  pintarTabla(archivos.filter(a =>
    [a.nombre, a.tipo, a.dependencia, a.subidoPor].join(" ").toLowerCase().includes(q)));
}

async function cargarDashboard() {
    try {
        const [resumen, lista] = await Promise.all([
            API.getResumen(),
            API.getArchivos(10)
        ]);

        archivos = (Array.isArray(lista) ? lista : []).map((archivo) => {
            const estadoConfirmado = reversionesConfirmadas.get(
                String(archivo.id)
            );
            return estadoConfirmado
                ? { ...archivo, estado: estadoConfirmado }
                : archivo;
        });

        pintarResumen(resumen || {});
        pintarTabla(archivos);

    } catch (error) {
        console.error(
            "Error al cargar el dashboard:",
            error
        );

        pintarResumen({});

        const tbody = document.getElementById("files-tbody");

        if (tbody) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="7" class="empty-state">
                        No se pudo cargar la información.
                        Verifique la conexión con el backend.
                    </td>
                </tr>
            `;
        }

        const indicador = document.getElementById(
            "rows-count-indicator"
        );

        if (indicador) {
            indicador.textContent = "";
        }
    }
}

// ---------- Inicio ----------
document.addEventListener("DOMContentLoaded", async () => {
    await Promise.all([
        cargarComponente(
            "sidebar",
            "frontend/components/sidebar.html"
        ),
        cargarComponente(
            "header",
            "frontend/components/header.html"
        ),
        cargarComponente(
            "footer",
            "frontend/components/footer.html"
        )
    ]);

    marcarNavActivo();
    iniciarReloj();
    inicializarPeriodoAcademico();
    iniciarCarruselTiposPlanilla();

    if ($("files-tbody")) {
        $("table-search-input").addEventListener(
            "input",
            filtrarTabla
        );

        $("refresh-grid-btn").addEventListener(
            "click",
            cargarDashboard
        );

        $("files-tbody").addEventListener("click", (evento) => {
            const boton = evento.target.closest(".js-eliminar-carga");
            if (!boton) return;

            eliminarCarga(boton.dataset.id);
        });

        cargarDashboard();
    }
});

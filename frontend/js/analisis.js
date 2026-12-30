(() => {
  const $ = (id) => document.getElementById(id);
  const state = {opciones: null, configuracion: null, resultado: null, reportes: []};
  const etiquetasDimension = {
    facultad: "Facultad",
    programa: "Programa",
    carrera: "Carrera",
    genero: "Género",
    periodo: "Periodo académico",
    periodo_ingreso: "Periodo de ingreso",
    nivel: "Nivel",
    ciclo: "Ciclo",
    modalidad: "Modalidad",
    beca: "Beca"
  };
  const etiquetasMetrica = {
    frecuencia: "Frecuencia",
    porcentaje: "Porcentaje",
    suma: "Suma",
    promedio: "Promedio",
    mediana: "Mediana",
    minimo: "Mínimo",
    maximo: "Máximo"
  };
  const tiposReporte = {
    tabla: {texto: "Tabla", icono: "table_chart", clase: "table"},
    grafico: {texto: "Gráfico", icono: "bar_chart", clase: "chart"},
    resumen: {texto: "Resumen", icono: "analytics", clase: "summary"}
  };
  const etiquetas = (filas, encabezado) => [
    `<option value="">${encabezado}</option>`,
    ...filas.map((fila) => `<option value="${escapar(fila.valor)}">${escapar(fila.texto)}</option>`)
  ].join("");
  const escapar = (valor) => String(valor ?? "").replace(/[&<>"']/g, (caracter) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[caracter]));
  const formato = (valor) => Number(valor).toLocaleString("es-PE", {
    maximumFractionDigits: 2
  });

  async function peticion(ruta, opciones = {}) {
    const respuesta = await fetch(API.url(ruta), {
      cache: "no-store",
      ...opciones,
      headers: {
        ...(opciones.body ? {"Content-Type": "application/json"} : {}),
        ...(opciones.headers || {})
      }
    });
    const cuerpo = await respuesta.json().catch(() => ({}));
    if (!respuesta.ok) throw new Error(cuerpo.error || `Error ${respuesta.status}`);
    return cuerpo;
  }

  function mensaje(id, texto, tipo = "") {
    const elemento = $(id);
    elemento.textContent = texto;
    elemento.className = `analysis-message${tipo ? ` ${tipo}` : ""}`;
  }

  function iniciarPestanas() {
    document.querySelectorAll(".analysis-tab").forEach((boton) => {
      boton.addEventListener("click", () => {
        const panelActivo = boton.dataset.analysisTab;
        document.querySelectorAll(".analysis-tab").forEach((elemento) => {
          const activo = elemento === boton;
          elemento.classList.toggle("is-active", activo);
          elemento.setAttribute("aria-selected", String(activo));
        });
        document.querySelectorAll("[data-analysis-panel]").forEach((panel) => {
          const activo = panel.dataset.analysisPanel === panelActivo;
          panel.hidden = !activo;
          panel.classList.toggle("is-active", activo);
        });
        if (panelActivo === "reportes") cargarReportes();
      });
    });
    document.querySelectorAll("[data-analysis-tab]:not(.analysis-tab)").forEach((boton) => {
      boton.addEventListener("click", () => {
        document.querySelector(`.analysis-tab[data-analysis-tab="${boton.dataset.analysisTab}"]`).click();
      });
    });
    $("nuevo-reporte-analisis").addEventListener("click", () => {
      document.querySelector('.analysis-tab[data-analysis-tab="tablas"]').click();
    });
  }


function inicializarCarruselKPI() {
    const carrusel = document.querySelector(".institutional-kpi-carousel");

    if (!carrusel) return;

    const track = carrusel.querySelector("#kpi-carousel-track");
    const viewport = carrusel.querySelector(".kpi-carousel-viewport");
    const botonAnterior = carrusel.querySelector("#kpi-prev");
    const botonSiguiente = carrusel.querySelector("#kpi-next");
    const puntos = carrusel.querySelector("#kpi-carousel-dots");

    if (!track || !viewport || !botonAnterior || !botonSiguiente || !puntos) {
        return;
    }

    const tarjetas = Array.from(track.querySelectorAll(".kpi-card"));

    if (!tarjetas.length) return;

    let posicion = 0;

    function tarjetasVisibles() {
        if (window.innerWidth <= 520) return 1;
        if (window.innerWidth <= 900) return 2;
        return 4;
    }

    function actualizarCarrusel() {
        const visibles = tarjetasVisibles();
        const maximo = Math.max(0, tarjetas.length - visibles);

        posicion = Math.max(0, Math.min(posicion, maximo));

        const anchoTarjeta = tarjetas[0].getBoundingClientRect().width;
        const espacio = parseFloat(getComputedStyle(track).gap) || 0;

        const desplazamiento = Math.round(
            posicion * (anchoTarjeta + espacio)
        );

        track.style.transform = `translateX(-${desplazamiento}px)`;

        botonAnterior.disabled = posicion === 0;
        botonSiguiente.disabled = posicion >= maximo;

        puntos.replaceChildren();

        for (let i = 0; i <= maximo; i++) {
            const punto = document.createElement("button");

            punto.type = "button";
            punto.classList.toggle("is-active", i === posicion);
            punto.setAttribute("aria-label", `Mostrar grupo ${i + 1}`);

            punto.addEventListener("click", () => {
                posicion = i;
                actualizarCarrusel();
            });

            puntos.appendChild(punto);
        }
    }

    botonAnterior.addEventListener("click", () => {
        posicion--;
        actualizarCarrusel();
    });

    botonSiguiente.addEventListener("click", () => {
        posicion++;
        actualizarCarrusel();
    });

    window.addEventListener("resize", actualizarCarrusel);

    // Movimiento automático del carrusel
    let intervaloCarrusel = null;

    function iniciarMovimientoAutomatico() {
        detenerMovimientoAutomatico();

        intervaloCarrusel = setInterval(() => {
            const maximo = Math.max(0, tarjetas.length - tarjetasVisibles());

            if (maximo === 0) return;

            if (posicion >= maximo) {
                posicion = 0;
            } else {
                posicion++;
            }

            actualizarCarrusel();
        }, 3500);
    }

    function detenerMovimientoAutomatico() {
        if (intervaloCarrusel !== null) {
            clearInterval(intervaloCarrusel);
            intervaloCarrusel = null;
        }
    }

    // Pausar cuando el usuario interactúa con el carrusel
    carrusel.addEventListener("mouseenter", detenerMovimientoAutomatico);
    carrusel.addEventListener("mouseleave", iniciarMovimientoAutomatico);

    carrusel.addEventListener("focusin", detenerMovimientoAutomatico);
    carrusel.addEventListener("focusout", iniciarMovimientoAutomatico);

    // Iniciar
    actualizarCarrusel();
    iniciarMovimientoAutomatico();
}


  function llenarConfiguracion() {
    const {dimensiones, metricas, variables, filtros} = state.opciones;
    const filasDimension = etiquetas(dimensiones, "Selecciona una dimensión");
    ["tabla-fila", "grafico-fila"].forEach((id) => { $(id).innerHTML = filasDimension; });
    const columnasDimension = `<option value="">Sin cruce</option>${dimensiones.map((fila) => (
      `<option value="${escapar(fila.valor)}">${escapar(fila.texto)}</option>`
    )).join("")}`;
    ["tabla-columna", "grafico-columna"].forEach((id) => { $(id).innerHTML = columnasDimension; });
    $("tabla-fila").value = "facultad";
    $("grafico-fila").value = "facultad";
    $("tabla-metrica").innerHTML = etiquetas(metricas, "Selecciona una métrica");
    $("tabla-metrica").value = "frecuencia";
    $("tabla-variable").innerHTML = etiquetas(variables, "Selecciona una variable");
    $("tabla-variable").value = "promedio_pond";
    const opcionesFiltro = (key, encabezado) => etiquetas(filtros[key] || [], encabezado);
    ["tabla", "grafico"].forEach((prefijo) => {
      $(`${prefijo}-facultad`).insertAdjacentHTML("beforeend", opcionesFiltro("facultad", ""));
      $(`${prefijo}-programa`).insertAdjacentHTML("beforeend", opcionesFiltro("programa", ""));
      $(`${prefijo}-genero`).insertAdjacentHTML("beforeend", opcionesFiltro("genero", ""));
      $(`${prefijo}-periodo`).insertAdjacentHTML("beforeend", opcionesFiltro("periodo", ""));
      $(`${prefijo}-nivel`).insertAdjacentHTML("beforeend", opcionesFiltro("nivel", ""));
    });
  }

  function obtenerConfiguracion(prefijo, esGrafico = false) {
    const configuracion = {
      fila: $(`${prefijo}-fila`).value,
      columna: $(`${prefijo}-columna`).value,
      metrica: esGrafico ? "frecuencia" : $("tabla-metrica").value,
      variable: $("tabla-variable").value,
      filtros: {
        facultad: $(`${prefijo}-facultad`).value,
        programa: $(`${prefijo}-programa`).value,
        genero: $(`${prefijo}-genero`).value,
        periodo: $(`${prefijo}-periodo`).value,
        nivel: $(`${prefijo}-nivel`).value
      }
    };
    return configuracion;
  }

  function pintarTabla(contenedor, resultado) {
    if (!resultado.filas.length) {
      $(contenedor).innerHTML = '<p class="analysis-empty">No hay registros para los filtros seleccionados.</p>';
      return;
    }
    const encabezados = resultado.columnas.map((columna) => `<th scope="col">${escapar(columna)}</th>`).join("");
    const filas = resultado.filas.map((fila) => {
      const total = fila[0] === "Total general";
      return `<tr${total ? ' class="analysis-total-row"' : ""}>${fila.map((celda, indice) => (
        `<${total ? "th" : "td"}${indice === 0 && total ? ' scope="row"' : ""}>${escapar(
          typeof celda === "number" ? formato(celda) : celda
        )}</${total ? "th" : "td"}>`
      )).join("")}</tr>`;
    }).join("");
    $(contenedor).innerHTML = `<div class="analysis-table-scroll"><table class="analysis-table"><thead><tr>${encabezados}</tr></thead><tbody>${filas}</tbody></table></div>`;
  }

  function pintarRecomendaciones(resultado) {
    const contenedor = $("tabla-recomendaciones");
    contenedor.innerHTML = "";
    if (!resultado.recomendaciones.length) return;
    const heading = document.createElement("strong");
    heading.textContent = "Tablas recomendadas";
    contenedor.append(heading);
    resultado.recomendaciones.forEach((sugerencia) => {
      const boton = document.createElement("button");
      boton.type = "button";
      boton.textContent = sugerencia.etiqueta;
      boton.addEventListener("click", () => {
        $("tabla-fila").value = sugerencia.fila;
        $("tabla-columna").value = sugerencia.columna;
        ejecutarTabla();
      });
      contenedor.append(boton);
    });
  }

  function guardarResultado(configuracion, resultado, tipo) {
    state.configuracion = configuracion;
    state.resultado = resultado;
    state.tipo = tipo;
    $("tabla-total-registros").textContent =
      `${formato(resultado.total_registros)} estudiantes analizados`;
  }

  async function ejecutarTabla() {
    const configuracion = obtenerConfiguracion("tabla");
    mensaje("tabla-estadistica-mensaje", "Consultando los datos institucionales…");
    try {
      const resultado = await peticion("/api/analisis/tabla", {
        method: "POST",
        body: JSON.stringify(configuracion)
      });
      guardarResultado(configuracion, resultado, "tabla");
      pintarTabla("tabla-estadistica-resultado", resultado);
      pintarRecomendaciones(resultado);
      mensaje("tabla-estadistica-mensaje", "Tabla calculada con los datos disponibles.", "success");
    } catch (error) {
      mensaje("tabla-estadistica-mensaje", error.message, "error");
    }
  }

  function dibujarGrafico(resultado) {
    const canvas = $("grafico-estadistico");
    const ancho = Math.max(canvas.clientWidth, 560);
    const alto = 330;
    const escala = window.devicePixelRatio || 1;
    canvas.width = ancho * escala;
    canvas.height = alto * escala;
    canvas.style.height = `${alto}px`;
    const contexto = canvas.getContext("2d");
    contexto.scale(escala, escala);
    contexto.clearRect(0, 0, ancho, alto);
    const columnas = resultado.columnas.slice(1).filter((nombre) => nombre !== "Total");
    const filas = resultado.filas.filter((fila) => fila[0] !== "Total general");
    if (!filas.length || !columnas.length) return;
    const margen = {arriba: 24, derecha: 20, abajo: 62, izquierda: 54};
    const anchoGrafico = ancho - margen.izquierda - margen.derecha;
    const altoGrafico = alto - margen.arriba - margen.abajo;
    const maximo = Math.max(1, ...filas.flatMap((fila) => fila.slice(1).map(Number)));
    contexto.font = "12px Inter, sans-serif";
    const colores = ["#0878e8", "#eb4c9a", "#16a88a", "#f0ac21", "#8067e8", "#4da7d9"];
    if ($("grafico-tipo").value === "circular") {
      const porCategoria = columnas.length === 1
        ? filas.map((fila) => ({nombre: fila[0], valor: Number(fila[1]) || 0}))
        : columnas.map((nombre, indice) => ({
          nombre,
          valor: filas.reduce((suma, fila) => suma + (Number(fila[indice + 1]) || 0), 0)
        }));
      const total = porCategoria.reduce((suma, item) => suma + item.valor, 0) || 1;
      let inicio = -Math.PI / 2;
      porCategoria.forEach((item, indice) => {
        const fin = inicio + item.valor / total * Math.PI * 2;
        contexto.beginPath();
        contexto.moveTo(ancho / 2, alto / 2);
        contexto.arc(ancho / 2, alto / 2, Math.min(alto / 2 - 22, 118), inicio, fin);
        contexto.closePath();
        contexto.fillStyle = colores[indice % colores.length];
        contexto.fill();
        inicio = fin;
      });
      return;
    }
    contexto.strokeStyle = "#dbe6f3";
    contexto.fillStyle = "#66758d";
    contexto.textAlign = "right";
    for (let paso = 0; paso <= 4; paso += 1) {
      const y = margen.arriba + altoGrafico * paso / 4;
      contexto.beginPath();
      contexto.moveTo(margen.izquierda, y);
      contexto.lineTo(ancho - margen.derecha, y);
      contexto.stroke();
      contexto.fillText(formato(maximo * (4 - paso) / 4), margen.izquierda - 8, y + 4);
    }
    const anchoGrupo = anchoGrafico / filas.length;
    const espacio = Math.min(12, anchoGrupo * 0.12);
    const anchoBarra = Math.max(3, (anchoGrupo - espacio * 2) / columnas.length);
    if ($("grafico-tipo").value === "lineas") {
      columnas.forEach((_, j) => {
        contexto.beginPath();
        filas.forEach((fila, i) => {
          const valor = Number(fila[j + 1]) || 0;
          const x = margen.izquierda + i * anchoGrupo + anchoGrupo / 2;
          const y = margen.arriba + altoGrafico - valor / maximo * altoGrafico;
          if (i === 0) contexto.moveTo(x, y);
          else contexto.lineTo(x, y);
        });
        contexto.strokeStyle = colores[j % colores.length];
        contexto.lineWidth = 2.5;
        contexto.stroke();
        filas.forEach((fila, i) => {
          const valor = Number(fila[j + 1]) || 0;
          const x = margen.izquierda + i * anchoGrupo + anchoGrupo / 2;
          const y = margen.arriba + altoGrafico - valor / maximo * altoGrafico;
          contexto.beginPath();
          contexto.arc(x, y, 3.5, 0, Math.PI * 2);
          contexto.fillStyle = colores[j % colores.length];
          contexto.fill();
        });
      });
    } else {
      filas.forEach((fila, i) => {
        columnas.forEach((_, j) => {
          const valor = Number(fila[j + 1]) || 0;
          const altura = valor / maximo * altoGrafico;
          const x = margen.izquierda + i * anchoGrupo + espacio + j * anchoBarra;
          const y = margen.arriba + altoGrafico - altura;
          contexto.fillStyle = colores[j % colores.length];
          contexto.fillRect(x, y, Math.max(anchoBarra - 3, 3), altura);
        });
      });
    }
    filas.forEach((fila, i) => {
      const centro = margen.izquierda + i * anchoGrupo + anchoGrupo / 2;
      contexto.fillStyle = "#223656";
      contexto.textAlign = "center";
      contexto.fillText(String(fila[0]).slice(0, 20), centro, alto - margen.abajo + 20);
    });
    if (columnas.length > 1) {
      columnas.forEach((nombre, indice) => {
        const x = margen.izquierda + indice * Math.min(150, anchoGrafico / columnas.length);
        contexto.fillStyle = colores[indice % colores.length];
        contexto.fillRect(x, alto - 17, 10, 10);
        contexto.fillStyle = "#40516b";
        contexto.textAlign = "left";
        contexto.fillText(String(nombre).slice(0, 18), x + 15, alto - 8);
      });
    }
  }

  async function ejecutarGrafico() {
    const configuracion = obtenerConfiguracion("grafico", true);
    mensaje("grafico-estadistico-mensaje", "Construyendo visualización con datos institucionales…");
    try {
      const resultado = await peticion("/api/analisis/tabla", {
        method: "POST",
        body: JSON.stringify(configuracion)
      });
      guardarResultado(configuracion, resultado, "grafico");
      pintarTabla("grafico-estadistico-tabla", resultado);
      $("grafico-estadistico-contenedor").hidden = false;
      dibujarGrafico(resultado);
      mensaje("grafico-estadistico-mensaje", "Gráfico generado con los resultados de la tabla.", "success");
    } catch (error) {
      mensaje("grafico-estadistico-mensaje", error.message, "error");
    }
  }

  async function guardarAnalisis() {
    if (!state.configuracion || !state.resultado) {
      mensaje("reportes-analisis-mensaje", "Primero genera una tabla o gráfico para guardarlo.", "error");
      return;
    }
    const nombre = window.prompt("Nombre del análisis:");
    if (!nombre?.trim()) return;
    try {
      await peticion("/api/analisis/reportes", {
        method: "POST",
        body: JSON.stringify({
          nombre: nombre.trim(),
          tipo: state.tipo,
          configuracion: state.configuracion
        })
      });
      mensaje("reportes-analisis-mensaje", "El reporte se guardó en PostgreSQL.", "success");
      await cargarReportes();
    } catch (error) {
      mensaje("reportes-analisis-mensaje", error.message, "error");
    }
  }

  function fechaReporte(valor) {
    const fecha = new Date(valor);
    if (Number.isNaN(fecha.getTime())) return "Fecha no disponible";
    return new Intl.DateTimeFormat("es-PE", {
      dateStyle: "medium",
      timeStyle: "short"
    }).format(fecha);
  }

  function descripcionReporte(reporte) {
    const configuracion = reporte.configuracion || {};
    const fila = etiquetasDimension[configuracion.fila] || configuracion.fila || "variable";
    const columna = etiquetasDimension[configuracion.columna];
    const metrica = etiquetasMetrica[configuracion.metrica] || "Frecuencia";
    const por = columna ? `${fila} y ${columna}` : fila;
    return `${metrica} de estudiantes por ${por}.`;
  }

  function filtrosReporte(reporte) {
    const filtros = Object.entries(reporte.configuracion?.filtros || {})
      .filter(([, valor]) => valor !== null && valor !== undefined && String(valor).trim())
      .map(([clave, valor]) => `${etiquetasDimension[clave] || clave}: ${valor}`);
    return filtros.length ? filtros.join(" · ") : "Sin filtros adicionales";
  }

  function reportesFiltrados() {
    const texto = $("reportes-buscar").value.trim().toLocaleLowerCase("es");
    const desde = $("reportes-fecha-desde").value;
    const hasta = $("reportes-fecha-hasta").value;
    const tipo = $("reportes-filtro-tipo").value;
    const orden = $("reportes-orden").value;
    const reportes = state.reportes.filter((reporte) => {
      const creado = String(reporte.creado_en || "").slice(0, 10);
      const contenido = `${reporte.nombre} ${JSON.stringify(reporte.configuracion || {})}`
        .toLocaleLowerCase("es");
      return (!texto || contenido.includes(texto))
        && (!desde || creado >= desde)
        && (!hasta || creado <= hasta)
        && (!tipo || reporte.tipo === tipo);
    });
    reportes.sort((a, b) => {
      if (orden === "nombre") return a.nombre.localeCompare(b.nombre, "es");
      const diferencia = new Date(a.creado_en) - new Date(b.creado_en);
      return orden === "antiguos" ? diferencia : -diferencia;
    });
    return reportes;
  }

  function renderizarHistorial() {
    const contenedor = $("reportes-historial");
    const recientes = [...state.reportes]
      .sort((a, b) => new Date(b.actualizado_en) - new Date(a.actualizado_en))
      .slice(0, 5);
    if (!recientes.length) {
      contenedor.innerHTML = '<p class="analysis-empty">No hay actividad guardada todavía.</p>';
      return;
    }
    contenedor.innerHTML = `
      <div class="reports-history-scroll"><table>
        <thead><tr><th>Reporte</th><th>Tipo</th><th>Fecha</th><th>Acciones</th></tr></thead>
        <tbody>${recientes.map((reporte) => {
          const tipo = tiposReporte[reporte.tipo] || tiposReporte.tabla;
          return `<tr data-reporte="${Number(reporte.id)}">
            <th scope="row"><span class="material-symbols-outlined report-history-icon ${tipo.clase}" aria-hidden="true">${tipo.icono}</span>${escapar(reporte.nombre)}</th>
            <td><span class="analysis-report-type ${tipo.clase}">${tipo.texto}</span></td>
            <td>${escapar(fechaReporte(reporte.actualizado_en))}</td>
            <td><button type="button" data-accion="ver" aria-label="Ver ${escapar(reporte.nombre)}"><span class="material-symbols-outlined" aria-hidden="true">visibility</span></button><a href="${escapar(API.url(`/api/analisis/reportes/${reporte.id}/exportar`))}" aria-label="Exportar ${escapar(reporte.nombre)} a Excel"><span class="material-symbols-outlined" aria-hidden="true">download</span></a></td>
          </tr>`;
        }).join("")}</tbody>
      </table></div>`;
    contenedor.querySelectorAll("[data-accion]").forEach((boton) => {
      boton.addEventListener("click", () => gestionarReporte(boton));
    });
  }

  function renderizarReportes() {
    const contenedor = $("lista-reportes-analisis");
    const reportes = reportesFiltrados();
    $("reportes-count").textContent = String(reportes.length);
    if (!reportes.length) {
      const hayReportes = state.reportes.length > 0;
      contenedor.innerHTML = `<div class="reports-empty"><span class="material-symbols-outlined" aria-hidden="true">${hayReportes ? "search_off" : "folder_open"}</span><strong>${hayReportes ? "No hay coincidencias" : "Aún no hay reportes guardados"}</strong><p>${hayReportes ? "Prueba otros términos o cambia los filtros." : "Genera una tabla o gráfico y guárdalo para verlo aquí."}</p></div>`;
    } else {
      contenedor.innerHTML = reportes.map((reporte) => {
        const tipo = tiposReporte[reporte.tipo] || tiposReporte.tabla;
        return `<article class="analysis-report-card ${tipo.clase}" data-reporte="${Number(reporte.id)}">
          <div class="report-card-heading">
            <span class="report-card-icon ${tipo.clase} material-symbols-outlined" aria-hidden="true">${tipo.icono}</span>
            <span class="analysis-report-type ${tipo.clase}">${tipo.texto}</span>
          </div>
          <h4>${escapar(reporte.nombre)}</h4>
          <p class="report-card-description">${escapar(descripcionReporte(reporte))}</p>
          <div class="report-card-meta"><span class="material-symbols-outlined" aria-hidden="true">event</span><span>Guardado: ${escapar(fechaReporte(reporte.creado_en))}</span></div>
          <div class="report-card-filters"><span class="material-symbols-outlined" aria-hidden="true">filter_alt</span><span>${escapar(filtrosReporte(reporte))}</span></div>
          <div class="analysis-report-actions">
            <button type="button" data-accion="ver"><span class="material-symbols-outlined" aria-hidden="true">visibility</span> Ver</button>
            <button type="button" data-accion="renombrar"><span class="material-symbols-outlined" aria-hidden="true">edit</span> Renombrar</button>
            <button type="button" data-accion="duplicar"><span class="material-symbols-outlined" aria-hidden="true">content_copy</span> Duplicar</button>
            <a href="${escapar(API.url(`/api/analisis/reportes/${reporte.id}/exportar`))}"><span class="material-symbols-outlined" aria-hidden="true">download</span> Excel</a>
            <button type="button" data-accion="eliminar" class="danger" aria-label="Eliminar ${escapar(reporte.nombre)}"><span class="material-symbols-outlined" aria-hidden="true">delete</span></button>
          </div>
          <div class="analysis-report-result" hidden></div>
        </article>`;
      }).join("");
      contenedor.querySelectorAll("[data-accion]").forEach((boton) => {
        boton.addEventListener("click", () => gestionarReporte(boton));
      });
    }
    renderizarHistorial();
  }

  async function cargarReportes() {
    try {
      const respuesta = await peticion("/api/analisis/reportes");
      state.reportes = respuesta.reportes;
      renderizarReportes();
      mensaje("reportes-analisis-mensaje", `${state.reportes.length} reportes guardados.`);
    } catch (error) {
      mensaje("reportes-analisis-mensaje", error.message, "error");
      $("lista-reportes-analisis").innerHTML =
        '<div class="reports-empty"><span class="material-symbols-outlined" aria-hidden="true">cloud_off</span><strong>No se pudieron cargar los reportes</strong><p>Verifica la conexión con PostgreSQL e inténtalo de nuevo.</p></div>';
      $("reportes-historial").replaceChildren();
    }
  }

  async function gestionarReporte(boton) {
    let tarjeta = boton.closest("[data-reporte]");
    const id = tarjeta.dataset.reporte;
    try {
      if (boton.dataset.accion === "ver" && !tarjeta.classList.contains("analysis-report-card")) {
        $("reportes-buscar").value = "";
        $("reportes-fecha-desde").value = "";
        $("reportes-fecha-hasta").value = "";
        $("reportes-filtro-tipo").value = "";
        renderizarReportes();
        tarjeta = document.querySelector(`.analysis-report-card[data-reporte="${id}"]`);
        tarjeta.scrollIntoView({behavior: "smooth", block: "center"});
        await gestionarReporte(tarjeta.querySelector('[data-accion="ver"]'));
        return;
      }
      if (boton.dataset.accion === "eliminar") {
        if (!window.confirm("¿Eliminar este reporte guardado?")) return;
        await peticion(`/api/analisis/reportes/${id}`, {method: "DELETE"});
        await cargarReportes();
        mensaje("reportes-analisis-mensaje", "Reporte eliminado.", "success");
        return;
      }
      if (boton.dataset.accion === "renombrar") {
        const actual = tarjeta.querySelector("h4, th[scope='row']").textContent.trim();
        const nombre = window.prompt("Nuevo nombre del reporte:", actual);
        if (!nombre?.trim()) return;
        await peticion(`/api/analisis/reportes/${id}`, {
          method: "PATCH",
          body: JSON.stringify({nombre: nombre.trim()})
        });
        await cargarReportes();
        mensaje("reportes-analisis-mensaje", "Nombre del reporte actualizado.", "success");
        return;
      }
      if (boton.dataset.accion === "duplicar") {
        const reporte = state.reportes.find((item) => String(item.id) === id);
        if (!reporte) throw new Error("No se encontró la configuración del reporte.");
        const nombre = window.prompt("Nombre de la copia:", `${reporte.nombre} (copia)`);
        if (!nombre?.trim()) return;
        await peticion("/api/analisis/reportes", {
          method: "POST",
          body: JSON.stringify({
            nombre: nombre.trim(),
            tipo: reporte.tipo,
            configuracion: reporte.configuracion
          })
        });
        await cargarReportes();
        mensaje("reportes-analisis-mensaje", "Se creó la copia con los datos actuales.", "success");
        return;
      }
      const vista = tarjeta.querySelector(".analysis-report-result");
      if (!vista.hidden) {
        vista.hidden = true;
        return;
      }
      const reporte = await peticion(`/api/analisis/reportes/${id}`);
      pintarTablaElemento(vista, reporte.resultado);
      vista.hidden = false;
    } catch (error) {
      mensaje("reportes-analisis-mensaje", error.message, "error");
    }
  }

  function pintarTablaElemento(elemento, resultado) {
    const tabla = document.createElement("div");
    tabla.className = "analysis-table-scroll";
    const table = document.createElement("table");
    table.className = "analysis-table";
    const encabezado = document.createElement("thead");
    const tr = document.createElement("tr");
    resultado.columnas.forEach((columna) => {
      const th = document.createElement("th");
      th.textContent = columna;
      tr.append(th);
    });
    encabezado.append(tr);
    const cuerpo = document.createElement("tbody");
    resultado.filas.forEach((fila) => {
      const linea = document.createElement("tr");
      fila.forEach((valor) => {
        const celda = document.createElement("td");
        celda.textContent = typeof valor === "number" ? formato(valor) : valor;
        linea.append(celda);
      });
      cuerpo.append(linea);
    });
    table.append(encabezado, cuerpo);
    tabla.append(table);
    elemento.replaceChildren(tabla);
  }

  document.addEventListener("DOMContentLoaded", async () => {
    inicializarCarruselKPI();
    iniciarPestanas();
    $("actualizar-reportes-analisis").addEventListener("click", cargarReportes);
    ["reportes-buscar", "reportes-fecha-desde", "reportes-fecha-hasta", "reportes-filtro-tipo", "reportes-orden"]
      .forEach((id) => $(id).addEventListener(id === "reportes-buscar" ? "input" : "change", renderizarReportes));
    document.querySelectorAll("[data-report-layout]").forEach((boton) => {
      boton.addEventListener("click", () => {
        document.querySelectorAll("[data-report-layout]").forEach((otro) => {
          otro.setAttribute("aria-pressed", String(otro === boton));
        });
        $("lista-reportes-analisis").classList.toggle("is-list", boton.dataset.reportLayout === "list");
      });
    });
    try {
      state.opciones = await peticion("/api/analisis/opciones");
      llenarConfiguracion();
    } catch (error) {
      mensaje("tabla-estadistica-mensaje", `No se pudieron cargar las opciones: ${error.message}`, "error");
    }
    $("generar-tabla-estadistica").addEventListener("click", ejecutarTabla);
    $("generar-grafico-estadistico").addEventListener("click", ejecutarGrafico);
    document.querySelectorAll("[data-guardar-analisis]").forEach((boton) => {
      boton.addEventListener("click", guardarAnalisis);
    });
    $("descargar-grafico-estadistico").addEventListener("click", () => {
      const enlace = document.createElement("a");
      enlace.download = "grafico-estadistico.png";
      enlace.href = $("grafico-estadistico").toDataURL("image/png");
      enlace.click();
    });
    window.addEventListener("resize", () => {
      if (!state.resultado || state.tipo !== "grafico" || $("grafico-estadistico-contenedor").hidden) return;
      dibujarGrafico(state.resultado);
    });
  });
})();

"use strict";

const OBSTACLES = new Set(["A4", "B2", "C4", "D1", "D5", "E3"]);
const RECHARGE = "F1";
const ROWS = ["A", "B", "C", "D", "E", "F"];

const form = document.querySelector("#planner-form");
const message = document.querySelector("#form-message");
const planButton = document.querySelector("#plan-button");
const grid = document.querySelector("#warehouse-grid");
const warehousePanel = grid.closest(".panel");
const metrics = document.querySelector("#metrics");
const explanationList = document.querySelector("#explanation-list");
const traceList = document.querySelector("#trace-list");
const planBody = document.querySelector("#plan-body");
const supervisionChip = document.querySelector("#supervision-chip");
const apiStatus = document.querySelector("#api-status");
const version = document.querySelector("#version");
const animationStatus = document.querySelector("#animation-status");
const phaseProgress = [...document.querySelectorAll("#phase-progress span")];
const playButton = document.querySelector("#play-plan");
const pauseButton = document.querySelector("#pause-plan");
const restartButton = document.querySelector("#restart-plan");
const speedSelect = document.querySelector("#speed-select");
const movementMessage = document.querySelector("#movement-message");
const memoryBefore = document.querySelector("#memory-before");
const memoryAfter = document.querySelector("#memory-after");
const learnedCase = document.querySelector("#learned-case");
const learningMessage = document.querySelector("#learning-message");
const energyStatus = document.querySelector("#energy-status");
const energyDirect = document.querySelector("#energy-direct");
const energyStation = document.querySelector("#energy-station");
const energyRecharges = document.querySelector("#energy-recharges");
const energyFinal = document.querySelector("#energy-final");
const energyMessage = document.querySelector("#energy-message");
const routeStatus = document.querySelector("#route-status");
const routeReason = document.querySelector("#route-reason");
const shortRoute = document.querySelector("#short-route");
const selectedRoute = document.querySelector("#selected-route");
const shortMetrics = document.querySelector("#short-metrics");
const selectedMetrics = document.querySelector("#selected-metrics");
const routeAvoidance = document.querySelector("#route-avoidance");

const helpToggle = document.querySelector("#help-toggle");
const helpContent = document.querySelector("#help-content");
const casesToggle = document.querySelector("#cases-toggle");
const casesContent = document.querySelector("#cases-content");
const casesCount = document.querySelector("#cases-count");
const casesPersistence = document.querySelector("#cases-persistence");
const casesThreshold = document.querySelector("#cases-threshold");
const casesBody = document.querySelector("#cases-body");




let currentPlanData = null;
let playbackIndex = 0;
let playbackTimer = null;
let playbackPaused = false;


const robotSelect = document.querySelector("#robot-cell");
const packageSelect = document.querySelector("#package-cell");
const destinationSelect = document.querySelector("#destination-cell");

function labelFromPosition(position) {
  return `${ROWS[position[0]]}${position[1] + 1}`;
}

function positionFromLabel(label) {
  if (!/^[A-F][1-6]$/.test(label)) {
    throw new Error(`Celda inválida: ${label}`);
  }
  return [ROWS.indexOf(label[0]), Number(label.slice(1)) - 1];
}

function displayFact(fact) {
  return fact.replace(
    /([a-zA-Z_]+)\((\d),(\d)\)/g,
    (_, name, row, col) =>
      `${name}(${labelFromPosition([Number(row), Number(col)])})`,
  );
}

function populateCellSelect(select, defaultValue) {
  select.replaceChildren();

  for (const row of ROWS) {
    for (let col = 1; col <= 6; col += 1) {
      const cell = `${row}${col}`;
      if (OBSTACLES.has(cell)) continue;

      const option = document.createElement("option");
      option.value = cell;
      option.textContent = cell;
      if (cell === defaultValue) option.selected = true;
      select.appendChild(option);
    }
  }
}

function currentConfig() {
  return {
    robot: robotSelect.value,
    package: packageSelect.value,
    destination: destinationSelect.value,
  };
}

function drawGrid(path = [], dynamicState = null) {
  const config = currentConfig();
  const pathCells = new Set(path);
  const dynamicRobot = dynamicState?.robot ?? config.robot;
  const dynamicPackage = dynamicState?.package ?? config.package;
  const carrying = dynamicState?.carrying ?? false;
  const delivered = dynamicState?.delivered ?? false;
  const currentCell = dynamicState?.currentCell ?? null;
  const startCell = config.robot;

  grid.innerHTML = "";

  for (let row = 0; row < 6; row += 1) {
    for (let col = 0; col < 6; col += 1) {
      const cellLabel = labelFromPosition([row, col]);
      const cell = document.createElement("div");
      cell.className = "cell";
      cell.setAttribute("aria-label", `Celda ${cellLabel}`);

      const labels = [];
      if (OBSTACLES.has(cellLabel)) {
        cell.classList.add("obstacle");
        labels.push("X");
      } else {
        if (pathCells.has(cellLabel)) cell.classList.add("path");
        if (cellLabel === currentCell) cell.classList.add("current-step");

        // El punto de partida permanece visible durante toda la ejecución.
        if (cellLabel === startCell) {
          cell.classList.add("start");
          labels.push("S");
        }

        if (cellLabel === dynamicRobot) {
          cell.classList.add("robot");
          labels.push(carrying ? "R·P" : "R");
        }

        if (!carrying && !delivered && cellLabel === dynamicPackage) {
          cell.classList.add("package");
          labels.push("P");
        }

        if (cellLabel === config.destination) {
          cell.classList.add("destination");
          labels.push(delivered ? "✓" : "D");
        }

        if (cellLabel === RECHARGE) {
          cell.classList.add("recharge");
          labels.push("B");
        }
      }

      cell.textContent = labels.join("·") || cellLabel;
      grid.appendChild(cell);
    }
  }
}

function setSupervision(value) {
  supervisionChip.className = "status-chip";
  supervisionChip.textContent = value;

  if (value === "AUTO_APPROVED") supervisionChip.classList.add("success");
  else if (value === "WARNING") supervisionChip.classList.add("warning");
  else if (value === "HUMAN_REVIEW_REQUIRED") supervisionChip.classList.add("danger");
  else supervisionChip.classList.add("neutral");
}


function clearPlaybackTimer() {
  if (playbackTimer !== null) {
    clearTimeout(playbackTimer);
    playbackTimer = null;
  }
}

function setPhase(index) {
  phaseProgress.forEach((node, i) => {
    node.classList.toggle("done", i < index);
    node.classList.toggle("active", i === index);
  });
}

function runReasoningPhases(data) {
  phaseProgress.forEach(node => node.classList.remove("active", "done"));
  data.reasoning_phases.forEach((label, index) => {
    setTimeout(() => {
      setPhase(index);
      animationStatus.textContent = label;
    }, index * 180);
  });

  setTimeout(() => {
    phaseProgress.forEach(node => {
      node.classList.remove("active");
      node.classList.add("done");
    });
    animationStatus.textContent = "Plan calculado · listo para reproducir";
  }, data.reasoning_phases.length * 180);
}

function resetActionRows() {
  [...planBody.querySelectorAll("tr")].forEach(row => {
    row.classList.remove("current-action");
  });
}

function initialPlaybackState() {
  return {
    robot: currentConfig().robot,
    package: currentConfig().package,
    carrying: false,
    delivered: false,
    currentCell: currentConfig().robot,
  };
}

function stateAfterSteps(stepCount) {
  const state = initialPlaybackState();

  for (let i = 0; i < stepCount; i += 1) {
    const step = currentPlanData.plan[i];

    if (step.action === "move") {
      state.robot = labelFromPosition(step.destination);
      state.currentCell = state.robot;
    } else if (step.action === "pick_up") {
      state.carrying = true;
      state.package = null;
      state.currentCell = state.robot;
    } else if (step.action === "deliver") {
      state.carrying = false;
      state.delivered = true;
      state.package = null;
      state.currentCell = state.robot;
    } else if (step.action === "recharge") {
      state.currentCell = state.robot;
    }
  }

  return state;
}

function renderPlaybackPosition(stepCount) {
  const completedMoves = currentPlanData.plan
    .slice(0, stepCount)
    .filter(step => step.action === "move")
    .map(step => labelFromPosition(step.destination));

  const state = stateAfterSteps(stepCount);
  drawGrid(completedMoves, state);

  resetActionRows();
  if (stepCount > 0) {
    const row = planBody.querySelector(`tr:nth-child(${stepCount})`);
    if (row) {
      row.classList.add("current-action");
    }

    const step = currentPlanData.plan[stepCount - 1];
    movementMessage.textContent =
      `Paso ${stepCount}/${currentPlanData.plan.length}: ${step.action.toUpperCase()} ` +
      `${labelFromPosition(step.origin)} → ${labelFromPosition(step.destination)} · ` +
      `batería ${step.battery_before} → ${step.battery_after}`;
  } else {
    movementMessage.textContent = "Estado inicial listo para reproducir.";
  }
}

function scheduleNextStep() {
  clearPlaybackTimer();

  if (playbackPaused || !currentPlanData) return;

  if (playbackIndex >= currentPlanData.plan.length) {
    animationStatus.textContent = "Ejecución completada";
    playButton.disabled = false;
    pauseButton.disabled = true;
    movementMessage.textContent =
      `Plan completado: ${currentPlanData.actions_count} acciones · ` +
      `riesgo ${currentPlanData.total_risk.toFixed(3)}.`;
    return;
  }

  playbackIndex += 1;
  renderPlaybackPosition(playbackIndex);

  playbackTimer = setTimeout(
    scheduleNextStep,
    Number(speedSelect.value),
  );
}

function playPlan() {
  if (!currentPlanData) return;

  if (playbackIndex >= currentPlanData.plan.length) {
    playbackIndex = 0;
    renderPlaybackPosition(0);
  }

  playbackPaused = false;
  playButton.disabled = true;
  pauseButton.disabled = false;
  restartButton.disabled = false;
  animationStatus.textContent = "Ejecutando plan";

  // La reproducción debe observarse en el Almacén, no en la tabla STRIPS.
  if (warehousePanel) {
    warehousePanel.scrollIntoView({ block: "start", behavior: "smooth" });
  }

  scheduleNextStep();
}

function pausePlan() {
  playbackPaused = true;
  clearPlaybackTimer();
  playButton.disabled = false;
  pauseButton.disabled = true;
  animationStatus.textContent = "Ejecución pausada";
}

function restartPlan() {
  playbackPaused = true;
  clearPlaybackTimer();
  playbackIndex = 0;
  renderPlaybackPosition(0);
  playButton.disabled = false;
  pauseButton.disabled = true;
  animationStatus.textContent = "Reiniciado · listo para reproducir";

  if (warehousePanel) {
    warehousePanel.scrollIntoView({ block: "start", behavior: "smooth" });
  }
}

playButton.addEventListener("click", playPlan);
pauseButton.addEventListener("click", pausePlan);
restartButton.addEventListener("click", restartPlan);

function renderResult(data) {
  currentPlanData = data;
  playbackIndex = 0;
  playbackPaused = true;
  clearPlaybackTimer();

  version.textContent = `v${data.version}`;
  runReasoningPhases(data);

  memoryBefore.textContent = data.cbr_memory_before;
  memoryAfter.textContent = data.cbr_memory_after;
  learnedCase.textContent = data.learned_case_id ?? "Ninguno";
  learningMessage.textContent = data.learning_message;

  energyDirect.textContent =
    data.direct_moves_required === null ? "N/A" : `${data.direct_moves_required} mov.`;
  energyStation.textContent =
    data.moves_to_recharge === null ? "N/A" : `${data.moves_to_recharge} mov.`;
  energyRecharges.textContent = data.recharge_count;
  energyFinal.textContent = `${data.final_battery}%`;
  energyMessage.textContent = data.energy_message;

  const routeLabels = positions =>
    positions.map(position => labelFromPosition(position)).join(" → ");

  routeReason.textContent = data.route_reason;
  shortRoute.textContent = routeLabels(data.shortest_route);
  selectedRoute.textContent = routeLabels(data.selected_route);
  shortMetrics.textContent =
    `${data.shortest_moves} movimientos · riesgo ${data.shortest_risk.toFixed(3)} · ` +
    `costo ajustado ${data.shortest_adjusted_cost.toFixed(3)}`;
  selectedMetrics.textContent =
    `${data.selected_moves} movimientos · riesgo ${data.selected_risk.toFixed(3)} · ` +
    `costo ajustado ${data.selected_adjusted_cost.toFixed(3)}`;

  routeStatus.className = "status-chip";
  if (data.route_differs_from_shortest) {
    routeStatus.textContent = "Desvío por riesgo";
    routeStatus.classList.add("warning");
  } else {
    routeStatus.textContent = "Ruta corta";
    routeStatus.classList.add("success");
  }

  if (data.avoided_high_risk_cells.length) {
    routeAvoidance.textContent =
      "Celdas de riesgo alto evitadas: " +
      data.avoided_high_risk_cells.map(labelFromPosition).join(", ") + ".";
  } else {
    routeAvoidance.textContent =
      "No se identificaron celdas de riesgo alto exclusivas de la ruta corta.";
  }

  energyStatus.className = "status-chip";
  if (data.recharge_used) {
    energyStatus.textContent = "RECHARGE incluido";
    energyStatus.classList.add("warning");
  } else {
    energyStatus.textContent = "Autonomía suficiente";
    energyStatus.classList.add("success");
  }

  const values = [
    data.actions_count,
    data.total_cost.toFixed(3),
    data.total_risk.toFixed(3),
    data.expanded_states,
  ];

  [...metrics.querySelectorAll("strong")].forEach((node, index) => {
    node.textContent = values[index];
  });

  setSupervision(data.supervision);

  explanationList.innerHTML = "";
  for (const line of data.explanation) {
    const item = document.createElement("li");
    item.textContent = line;
    explanationList.appendChild(item);
  }

  const traceValues = [
    data.retrieved_case_id ?? "Ninguno",
    data.similarity === null ? "N/A" : data.similarity.toFixed(3),
    data.activated_rules.length ? data.activated_rules.join(", ") : "Ninguna",
    data.rule_severity ?? "N/A",
  ];

  [...traceList.querySelectorAll("dd")].forEach((node, index) => {
    node.textContent = traceValues[index];
  });

  planBody.innerHTML = "";
  for (const step of data.plan) {
    const origin = labelFromPosition(step.origin);
    const destination = labelFromPosition(step.destination);
    const pre = step.preconditions.map(displayFact).join("; ");
    const add = step.add_effects.map(displayFact).join("; ") || "—";
    const del = step.del_effects.map(displayFact).join("; ") || "—";

    const row = document.createElement("tr");
    row.innerHTML = `
      <td>${step.index}</td>
      <td>${step.action}</td>
      <td>${origin}</td>
      <td>${destination}</td>
      <td>${step.battery_before} → ${step.battery_after}</td>
      <td>${step.transition_risk.toFixed(3)}</td>
      <td>
        <details>
          <summary>Ver traza</summary>
          <strong>PRE:</strong> ${pre}<br>
          <strong>ADD:</strong> ${add}<br>
          <strong>DEL:</strong> ${del}<br>
          <strong>P(bloqueo):</strong> ${step.blockage_probability.toFixed(3)}<br>
          <strong>P(fallo):</strong> ${step.movement_failure_probability.toFixed(3)}
        </details>
      </td>
    `;
    planBody.appendChild(row);
  }

  playButton.disabled = false;
  pauseButton.disabled = true;
  restartButton.disabled = false;
  renderPlaybackPosition(0);
}


function renderCasesMemory(data) {
  casesCount.textContent = data.count;
  casesPersistence.textContent = data.persistence;
  casesThreshold.textContent = Number(data.reuse_threshold).toFixed(2);
  casesBody.innerHTML = "";

  if (!data.cases.length) {
    casesBody.innerHTML =
      '<tr><td colspan="9">No hay casos retenidos todavía.</td></tr>';
    return;
  }

  for (const item of data.cases.slice().reverse()) {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td><code>${item.case_id}</code></td>
      <td>${labelFromPosition(item.robot_start)}</td>
      <td>${labelFromPosition(item.package_start)}</td>
      <td>${labelFromPosition(item.destination)}</td>
      <td>${item.battery}%</td>
      <td>${item.actions_count}</td>
      <td>${item.total_cost.toFixed(3)}</td>
      <td>${item.total_risk.toFixed(3)}</td>
      <td>${item.success ? "Sí" : "No"}</td>
    `;
    casesBody.appendChild(row);
  }
}

async function loadCasesMemory() {
  try {
    const response = await fetch("/api/v1/cases");
    if (!response.ok) {
      throw new Error("No fue posible consultar la memoria CBR.");
    }
    renderCasesMemory(await response.json());
  } catch (error) {
    casesBody.innerHTML =
      `<tr><td colspan="9">${error.message}</td></tr>`;
  }
}

if (casesToggle && casesContent) {
  casesToggle.addEventListener("click", async () => {
    const expanded = casesToggle.getAttribute("aria-expanded") === "true";
    casesToggle.setAttribute("aria-expanded", String(!expanded));
    casesContent.hidden = expanded;
    casesToggle.textContent = expanded ? "Ver memoria CBR" : "Ocultar memoria CBR";

    if (!expanded) {
      await loadCasesMemory();
    }
  });
}

async function checkHealth() {
  try {
    const response = await fetch("/api/v1/health");
    const data = await response.json();
    apiStatus.textContent = data.status === "ok" ? "API operativa" : "API con incidencia";
    apiStatus.classList.add(data.status === "ok" ? "success" : "warning");
    version.textContent = `v${data.version}`;
  } catch {
    apiStatus.textContent = "API no disponible";
    apiStatus.classList.add("danger");
  }
}

form.addEventListener("change", () => drawGrid());


function resetFailedPlanView(errorMessage) {
  currentPlanData = null;
  playbackIndex = 0;
  playbackPaused = true;
  clearPlaybackTimer();

  // La grilla debe reflejar SIEMPRE la configuración actual tras un fallo.
  drawGrid();

  playButton.disabled = true;
  pauseButton.disabled = true;
  restartButton.disabled = true;
  animationStatus.className = "status-chip neutral";
  animationStatus.textContent = "Sin plan";
  movementMessage.textContent = "No hay una secuencia ejecutable para reproducir.";

  phaseProgress.forEach(node => node.classList.remove("active", "done"));
  resetActionRows();

  energyStatus.className = "status-chip danger";
  energyStatus.textContent = "Energía inviable";
  energyDirect.textContent = "—";
  energyStation.textContent = "—";
  energyRecharges.textContent = "0";
  energyFinal.textContent = `${Number(document.querySelector("#battery").value)}%`;
  energyMessage.textContent = errorMessage;

  planBody.innerHTML =
    '<tr><td colspan="7">No existe un plan ejecutable para esta configuración.</td></tr>';
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  message.className = "form-message";
  message.textContent = "Planificando…";
  planButton.disabled = true;

  const robot = positionFromLabel(robotSelect.value);
  const packagePosition = positionFromLabel(packageSelect.value);
  const destination = positionFromLabel(destinationSelect.value);

  const payload = {
    robot: { row: robot[0], col: robot[1] },
    package: { row: packagePosition[0], col: packagePosition[1] },
    destination: { row: destination[0], col: destination[1] },
    battery: Number(document.querySelector("#battery").value),
    retain_case: document.querySelector("#retain-case").checked,
  };

  try {
    const response = await fetch("/api/v1/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const data = await response.json();

    if (!response.ok) {
      const detail = typeof data.detail === "string"
        ? data.detail
        : "La solicitud no pudo validarse.";
      throw new Error(detail);
    }

    renderResult(data);
    await loadCasesMemory();
    message.textContent = "Plan generado correctamente.";
  } catch (error) {
    message.classList.add("error");
    message.textContent = error.message;
    resetFailedPlanView(error.message);
  } finally {
    planButton.disabled = false;
  }
});

populateCellSelect(robotSelect, "A1");
populateCellSelect(packageSelect, "C3");
populateCellSelect(destinationSelect, "F6");
drawGrid();
checkHealth();
loadCasesMemory();


if (helpToggle && helpContent) {
  helpToggle.addEventListener("click", () => {
    const expanded = helpToggle.getAttribute("aria-expanded") === "true";
    helpToggle.setAttribute("aria-expanded", String(!expanded));
    helpContent.hidden = expanded;
    helpToggle.textContent = expanded ? "Mostrar ayuda" : "Ocultar ayuda";
  });
}


function apiUrl(route) {
    if (document.documentElement?.dataset.proxy === "php") {
        return `api.php?route=${route.replace("?", "&")}`;
    }
    return `/api/${route}`;
}
const POLLUTANTS = [
    { key: "PM2.5", label: "Fine particles", abbreviation: "PM2.5", sample: 73.24 },
    { key: "PM10", label: "Particulate matter", abbreviation: "PM10", sample: 141.54 },
    { key: "NO", label: "Nitric oxide", abbreviation: "NO", sample: 0.92 },
    { key: "NO2", label: "Nitrogen dioxide", abbreviation: "NO₂", sample: 18.22 },
    { key: "CO", label: "Carbon monoxide", abbreviation: "CO", sample: 0.92, co: true },
    { key: "SO2", label: "Sulphur dioxide", abbreviation: "SO₂", sample: 27.64 },
    { key: "O3", label: "Ozone", abbreviation: "O₃", sample: 133.36 },
];

const fields = document.querySelector("#pollutant-fields");
const form = document.querySelector("#prediction-form");
const result = document.querySelector("#prediction-result");
const citySelect = document.querySelector("#city-select");
const chartCanvas = document.querySelector("#history-chart");
const chartEmpty = document.querySelector("#chart-empty");

function renderFields() {
    fields.innerHTML = POLLUTANTS.map(({ key, label, abbreviation, co }) => `
        <label class="pollutant-field" for="pollutant-${key.replace(".", "-")}">
            <span>${label} (${abbreviation})</span>
            <span class="input-wrap">
                <input id="pollutant-${key.replace(".", "-")}" name="${key}" type="number" min="0" max="3.4028234663852886e38" step="any" inputmode="decimal" required autocomplete="off" aria-label="${label} (${abbreviation})">
                <span>${co ? "mg/m³" : "μg/m³"}</span>
            </span>
        </label>
    `).join("");
}

async function requestApi(route, options = {}) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 9000);
    try {
        const response = await fetch(apiUrl(route), {
            ...options, signal: controller.signal,
        });
        const body = await response.json();
        if (!response.ok) {
            throw new Error(body?.error || `Request failed (${response.status}).`);
        }
        if (route === "predict" && (!Number.isFinite(body?.aqi) || !body.category || !body.basis)) {
            throw new Error("Invalid prediction from the API. Please retry.");
        }
        return body;
    } catch (error) {
        if (error.name === "AbortError" || error instanceof TypeError || error instanceof SyntaxError) {
            throw new Error("No usable response. Check the connection and retry.");
        }
        throw error;
    } finally {
        clearTimeout(timer);
    }
}

let revision = 0;
function clearEstimate() {
    revision++;
    result.hidden = true;
    result.replaceChildren();
}
form.addEventListener("input", clearEstimate);
form.addEventListener("reset", clearEstimate);

function showError(message) {
    result.hidden = false;
    result.classList.add("result-error");
    result.textContent = message;
}

function showPrediction(prediction) {
    result.hidden = false;
    result.classList.remove("result-error");
    const estimate = document.createElement("div");
    const label = document.createElement("span");
    label.className = "result-label";
    label.textContent = "Estimated AQI";
    const value = document.createElement("strong");
    value.className = "result-value";
    value.textContent = String(prediction.aqi);
    estimate.append(label, value);

    const category = document.createElement("span");
    category.className = "category-pill";
    category.textContent = prediction.category;
    const basis = document.createElement("p");
    basis.textContent = prediction.basis;
    result.replaceChildren(estimate, category, basis);
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;

    const values = {};
    for (const pollutant of POLLUTANTS) {
        const input = form.elements.namedItem(pollutant.key);
        const value = input.valueAsNumber;
        if (!Number.isFinite(value) || value < 0) {
            input.setCustomValidity("Enter a finite number that is zero or higher.");
            input.reportValidity();
            input.setCustomValidity("");
            return;
        }
        values[pollutant.key] = value;
    }

    const button = form.querySelector('[type="submit"]');
    clearEstimate();
    const submitted = revision;
    button.disabled = true;
    button.textContent = "Estimating…";
    try {
        const prediction = await requestApi("predict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(values),
        });
        if (submitted === revision) showPrediction(prediction);
    } catch (error) {
        if (submitted === revision) showError(error.message);
    } finally {
        button.disabled = false;
        button.innerHTML = 'Estimate AQI <span aria-hidden="true">→</span>';
    }
});

document.querySelector("#sample-button").addEventListener("click", () => {
    for (const pollutant of POLLUTANTS) {
        form.elements.namedItem(pollutant.key).value = pollutant.sample;
    }
    clearEstimate();
});

function drawHistory(points) {
    const context = chartCanvas.getContext("2d");
    const bounds = chartCanvas.getBoundingClientRect();
    const ratio = window.devicePixelRatio || 1;
    chartCanvas.width = Math.max(320, bounds.width * ratio);
    chartCanvas.height = 300 * ratio;
    context.scale(ratio, ratio);
    const width = chartCanvas.width / ratio;
    const height = chartCanvas.height / ratio;
    const padding = { top: 22, right: 18, bottom: 42, left: 48 };

    if (!points.length) {
        chartEmpty.textContent = "No reported AQI observations for this city.";
        chartEmpty.hidden = false;
        return;
    }
    chartEmpty.hidden = true;
    const values = points.map((point) => point.mean_aqi);
    const maximum = Math.max(100, Math.ceil(Math.max(...values) / 100) * 100);
    const plotWidth = width - padding.left - padding.right;
    const plotHeight = height - padding.top - padding.bottom;
    context.font = "11px system-ui, sans-serif";
    context.lineWidth = 1;
    context.strokeStyle = "#e7ebe5";
    context.fillStyle = "#788177";
    for (let tick = 0; tick <= maximum; tick += Math.max(50, Math.ceil(maximum / 4 / 50) * 50)) {
        const y = padding.top + plotHeight - (tick / maximum) * plotHeight;
        context.beginPath();
        context.moveTo(padding.left, y);
        context.lineTo(width - padding.right, y);
        context.stroke();
        context.textAlign = "right";
        context.fillText(String(tick), padding.left - 9, y + 4);
    }

    // The API returns observed months in chronological order, with gaps omitted.
    const months = points.map(({ month }) => {
        const [year, number] = month.split("-").map(Number);
        return year * 12 + number - 1;
    });
    const first = months[0];
    const last = months[months.length - 1];
    const span = last - first;
    const xAt = (month) => padding.left + plotWidth * (span ? (month - first) / span : 0.5);
    const yAt = (value) => padding.top + plotHeight - (value / maximum) * plotHeight;
    context.beginPath();
    points.forEach((point, index) => {
        const month = months[index];
        const x = xAt(month);
        const y = yAt(point.mean_aqi);
        if (index && month === months[index - 1] + 1) context.lineTo(x, y);
        else context.moveTo(x, y);
    });
    context.strokeStyle = "#267154";
    context.lineWidth = 2.5;
    context.stroke();

    // A month with no adjacent readings has no line segment to make it visible.
    context.fillStyle = context.strokeStyle;
    months.forEach((month, index) => {
        if (months[index - 1] === month - 1 || months[index + 1] === month + 1) return;
        context.beginPath();
        context.arc(xAt(month), yAt(points[index].mean_aqi), 3, 0, 2 * Math.PI);
        context.fill();
    });

    const ticks = new Set([first, first + Math.floor(span / 2), last]);
    context.fillStyle = "#68736a";
    context.textAlign = "center";
    for (const tick of ticks) {
        const month = String(tick % 12 + 1).padStart(2, "0");
        context.fillText(`${month}/${Math.floor(tick / 12)}`, xAt(tick), height - 14);
    }
}

let historyRequest = 0;
let displayedPoints = null;
async function loadHistory(city) {
    const request = ++historyRequest;
    displayedPoints = null;
    chartCanvas.width = chartCanvas.width;
    document.querySelector("#history-caption").textContent = "";
    chartEmpty.textContent = "Loading historical observations…";
    chartEmpty.hidden = false;
    try {
        const data = await requestApi(`history?city=${encodeURIComponent(city)}`);
        if (request !== historyRequest) return;
        drawHistory(data.points);
        displayedPoints = data.points;
        document.querySelector("#history-caption").textContent =
            `${data.city} · observed monthly mean AQI · ${data.points.length} months with reported AQI`;
    } catch (error) {
        if (request !== historyRequest) return;
        chartEmpty.textContent = error.message;
        chartEmpty.hidden = false;
    }
}

async function loadSummary() {
    try {
        const summary = await requestApi("summary");
        citySelect.replaceChildren(...summary.cities.map((city) => {
            const option = document.createElement("option");
            option.value = city;
            option.textContent = city;
            return option;
        }));
        citySelect.disabled = false;
        citySelect.addEventListener("change", () => loadHistory(citySelect.value));
        document.querySelector("#dataset-date").textContent =
            `Source observations: ${summary.first_observation} – ${summary.latest_observation}`;

        const metrics = summary.metrics;
        const metricsContainer = document.querySelector("#metrics");
        const metricDefinitions = [
            ["Mean absolute error", metrics.mae, "AQI points"],
            ["Root mean squared error", metrics.rmse, "AQI points"],
            ["R²", metrics.r2, "holdout statistic"],
            ["Later-date holdout", metrics.holdout_start,
                `through ${metrics.holdout_end} · ${metrics.holdout_observations.toLocaleString()} records`],
        ];
        metricsContainer.replaceChildren(...metricDefinitions.map(([label, value, note]) => {
            const card = document.createElement("div");
            card.className = "metric";
            for (const [className, text] of [["span", label], ["strong", value], ["small", note]]) {
                const element = document.createElement(className);
                element.textContent = String(text);
                card.append(element);
            }
            return card;
        }));
        const limitations = document.querySelector("#limitations-content");
        const evaluationNote = document.createElement("p");
        evaluationNote.textContent =
            `Evaluation used ${metrics.train_observations.toLocaleString()} earlier observations for training and ${metrics.holdout_observations.toLocaleString()} later observations for holdout, beginning ${metrics.holdout_start}. Missing pollutant readings are imputed using medians learned from the training period only.`;
        const limitationList = document.createElement("ul");
        for (const note of summary.limitations) {
            const item = document.createElement("li");
            item.textContent = note;
            limitationList.append(item);
        }
        limitations.append(evaluationNote, limitationList);
        await loadHistory(citySelect.value);
    } catch (error) {
        const errorNote = document.createElement("p");
        errorNote.className = "error-note";
        errorNote.textContent = error.message;
        const retry = document.createElement("button");
        retry.className = "button button-quiet";
        retry.textContent = "Retry connection";
        retry.onclick = () => {
            retry.disabled = true;
            loadSummary();
        };
        document.querySelector("#metrics").replaceChildren(errorNote, retry);
        chartEmpty.textContent = "Could not load history. Check the connection and retry.";
        chartEmpty.hidden = false;
    }
}

renderFields();
loadSummary();
window.addEventListener("resize", () => {
    if (displayedPoints) drawHistory(displayedPoints);
});

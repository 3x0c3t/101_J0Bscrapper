const API = `${window.location.pathname.replace(/\/$/, "")}/api`;

const state = {
    limit: 20,
    offset: 0,
    total: 0,
    running: false,
    pollTimer: null
};

const $ = (selector) => document.querySelector(selector);

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function notify(message) {
    const toast = $("#toast");

    toast.textContent = message;
    toast.classList.add("show");

    setTimeout(() => toast.classList.remove("show"), 3000);
}

function formatDate(value) {
    if (!value) return "Date inconnue";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return escapeHTML(value);

    return date.toLocaleDateString("fr-FR");
}

function truncate(value, length = 220) {
    const text = String(value ?? "")
        .replace(/<[^>]*>/g, " ")
        .replace(/\s+/g, " ")
        .trim();

    return text.length > length
        ? text.substring(0, length) + "..."
        : text;
}

async function apiRequest(url, options = {}) {
    const response = await fetch(url, options);

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.message || data.error || "Erreur API");
    }

    return data;
}


/* STATISTICS */

async function loadStats() {
    try {
        const data = await apiRequest(`${API}/stats`);

        $("#stat-active").textContent = data.active;
        $("#stat-total").textContent = data.total;
        $("#stat-companies").textContent = data.companies;
        $("#stat-sources").textContent = Object.keys(data.sources).length;

    } catch (error) {
        console.error("Statistics:", error);
    }
}


/* JOBS */

async function loadJobs() {
    const container = $("#jobs-container");

    container.innerHTML = '<div class="loading">Chargement des annonces...</div>';

    const params = new URLSearchParams({
        limit: state.limit,
        offset: state.offset
    });

    const search = $("#search").value.trim();
    const location = $("#location-filter").value.trim();
    const source = $("#source-filter").value;

    if (search) params.set("q", search);
    if (location) params.set("location", location);
    if (source) params.set("source", source);

    try {
        const data = await apiRequest(
            `${API}/jobs?${params.toString()}`
        );

        state.total = data.total;

        $("#results-count").textContent =
            `${data.total} annonce(s) trouvée(s)`;

        renderJobs(data.jobs);

        const page = Math.floor(state.offset / state.limit) + 1;
        const pages = Math.max(1, Math.ceil(state.total / state.limit));

        $("#page-info").textContent = `Page ${page} / ${pages}`;

        $("#prev-btn").disabled = state.offset === 0;
        $("#next-btn").disabled =
            state.offset + state.limit >= state.total;

    } catch (error) {
        container.innerHTML = `
            <div class="empty-state">
                Impossible de charger les annonces.<br>
                ${escapeHTML(error.message)}
            </div>
        `;

        notify("Erreur lors du chargement des annonces");
    }
}


function renderJobs(jobs) {
    const container = $("#jobs-container");

    if (!jobs.length) {
        container.innerHTML = `
            <div class="empty-state">
                <h3>Aucune annonce trouvée</h3>
                <p>Modifie tes critères de recherche ou lance une collecte.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = jobs.map(job => {
        const description = truncate(job.description);
        const location = job.location || "Non précisée";

        return `
            <article class="job-card">

                <div class="job-card-header">
                    <div>
                        <h3>${escapeHTML(job.title)}</h3>
                        <div class="job-company">
                            ${escapeHTML(job.company)}
                        </div>
                    </div>

                    <span class="source-badge">
                        ${escapeHTML(job.source)}
                    </span>
                </div>

                <div class="job-meta">

                    <span class="job-tag">
                        📍 ${escapeHTML(location)}
                    </span>

                    ${job.contract ? `
                        <span class="job-tag">
                            ${escapeHTML(job.contract)}
                        </span>
                    ` : ""}

                    ${job.salary ? `
                        <span class="job-tag">
                            ${escapeHTML(job.salary)}
                        </span>
                    ` : ""}

                    ${job.remote ? `
                        <span class="job-tag">
                            Remote
                        </span>
                    ` : ""}

                </div>

                <div class="job-description">
                    ${escapeHTML(description)}
                </div>

                <div class="job-footer">

                    <span class="job-date">
                        Publiée : ${formatDate(job.published_at)}
                    </span>

                    <a
                        class="job-link"
                        href="${escapeHTML(job.url)}"
                        target="_blank"
                        rel="noopener noreferrer"
                    >
                        Voir l'annonce ↗
                    </a>

                </div>

            </article>
        `;
    }).join("");
}


/* COLLECTION */

async function loadCollectionStatus() {
    try {
        const data = await apiRequest(
            `${API}/collection/status`
        );

        state.running = data.running;

        const button = $("#collect-btn");

        button.disabled = data.running;

        button.textContent = data.running
            ? "⟳ Collecte en cours..."
            : "↻ Lancer une collecte";

        $("#collection-message").textContent = data.message;

        $("#collection-count").textContent =
            `${data.collected} annonce(s) collectée(s) · ` +
            `${data.inserted} ajoutée(s) · ${data.updated} mise(s) à jour`;

        $("#collection-time").textContent = data.running
            ? "Collecte en cours"
            : data.finished_at
                ? `Terminée : ${formatDate(data.finished_at)}`
                : "Aucune activité";

        if (!data.running && data.finished_at) {
            if (state.pollTimer) {
                clearInterval(state.pollTimer);
                state.pollTimer = null;
            }
        }

        return data;

    } catch (error) {
        console.error("Collection status:", error);
    }
}


async function startCollection() {
    if (state.running) return;

    const button = $("#collect-btn");

    button.disabled = true;

    try {
        await apiRequest(`${API}/collect`, {
            method: "POST"
        });

        notify("Collecte démarrée");

        await loadCollectionStatus();

        if (state.pollTimer) clearInterval(state.pollTimer);

        state.pollTimer = setInterval(async () => {
            const data = await loadCollectionStatus();

            if (data && !data.running) {
                clearInterval(state.pollTimer);
                state.pollTimer = null;

                await loadStats();
                state.offset = 0;
                await loadJobs();

                notify("Collecte terminée");
            }
        }, 3000);

    } catch (error) {
        button.disabled = false;
        notify(error.message);
    }
}


/* EVENTS */

function searchJobs() {
    state.offset = 0;
    loadJobs();
}

$("#search-btn").addEventListener("click", searchJobs);

$("#search").addEventListener("keydown", event => {
    if (event.key === "Enter") searchJobs();
});

$("#location-filter").addEventListener("keydown", event => {
    if (event.key === "Enter") searchJobs();
});

$("#source-filter").addEventListener("change", searchJobs);

$("#refresh-btn").addEventListener("click", async () => {
    await loadStats();
    await loadJobs();
    notify("Données actualisées");
});

$("#collect-btn").addEventListener("click", startCollection);

$("#prev-btn").addEventListener("click", () => {
    state.offset = Math.max(0, state.offset - state.limit);
    loadJobs();
});

$("#next-btn").addEventListener("click", () => {
    if (state.offset + state.limit < state.total) {
        state.offset += state.limit;
        loadJobs();
    }
});


/* INITIALIZATION */

async function initialize() {
    try {
        await apiRequest(`${API}/health`);

        $("#connection-status").innerHTML =
            '<span class="status-indicator"></span> Connecté';

        await Promise.all([
            loadStats(),
            loadJobs(),
            loadCollectionStatus()
        ]);

        // Reprendre le suivi si une collecte était déjà en cours.
        if (state.running) {
            state.pollTimer = setInterval(async () => {
                const data = await loadCollectionStatus();

                if (data && !data.running) {
                    clearInterval(state.pollTimer);
                    state.pollTimer = null;

                    await loadStats();
                    await loadJobs();

                    notify("Collecte terminée");
                }
            }, 3000);
        }

    } catch (error) {
        $("#connection-status").textContent = "Déconnecté";
        notify("Impossible de joindre le serveur");
        console.error(error);
    }
}

document.addEventListener("DOMContentLoaded", initialize);

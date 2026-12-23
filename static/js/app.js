const themeToggle = document.getElementById("themeToggle");
const html = document.documentElement;
let savedTheme;
try {
    savedTheme = localStorage.getItem("workbeam-theme");
} catch (_error) {
    // Restricted browser storage must not disable the rest of the UI.
}
const initialTheme = ["light", "dark"].includes(savedTheme)
    ? savedTheme
    : html.getAttribute("data-bs-theme") || "light";

function updateThemeControl(theme) {
    const icon = themeToggle?.querySelector("i");

    if (icon) {
        icon.className = theme === "dark" ? "bi bi-sun" : "bi bi-moon";
    }

    themeToggle?.setAttribute(
        "aria-label",
        theme === "dark" ? "Switch to light theme" : "Switch to dark theme"
    );
}

html.setAttribute("data-bs-theme", initialTheme);
updateThemeControl(initialTheme);

themeToggle?.addEventListener("click", () => {
    const currentTheme = html.getAttribute("data-bs-theme");
    const newTheme = currentTheme === "dark" ? "light" : "dark";

    html.setAttribute("data-bs-theme", newTheme);
    try {
        localStorage.setItem("workbeam-theme", newTheme);
    } catch (_error) {
        // Theme still works for this page.
    }
    updateThemeControl(newTheme);
});


// Reliable loading feedback for long-running Workbeam actions.
// Use capture phase so the overlay is shown before other submit handlers run.
document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    if (event.defaultPrevented) return;
    if (form.dataset.loadingHandled === "true") return;

    const submitter = event.submitter || form.querySelector(
        'button[type="submit"], button:not([type]), input[type="submit"]'
    );
    const wantsOverlay = form.dataset.loadingOverlay === "true";
    const loadingText = form.dataset.loadingText || "Working...";

    if (!submitter && !wantsOverlay) return;
    form.dataset.loadingHandled = "true";

    if (submitter) {
        submitter.disabled = true;
        submitter.setAttribute("aria-busy", "true");
        if (submitter instanceof HTMLButtonElement) {
            submitter.dataset.originalContent = submitter.innerHTML;
            submitter.innerHTML = `
                <span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
                <span>${loadingText}</span>
            `;
        } else if (submitter instanceof HTMLInputElement) {
            submitter.dataset.originalValue = submitter.value;
            submitter.value = loadingText;
        }
    }

    if (wantsOverlay) {
        const overlay = document.getElementById("wbLoadingOverlay");
        const title = document.getElementById("wbLoadingTitle");
        const copy = document.getElementById("wbLoadingCopy");
        if (overlay) {
            if (title) title.textContent = form.dataset.loadingTitle || "Workbeam is working";
            if (copy) copy.textContent = form.dataset.loadingCopy || "Your request is being submitted. Please keep this page open.";
            overlay.hidden = false;
            overlay.removeAttribute("hidden");
            overlay.setAttribute("aria-hidden", "false");
            document.body.classList.add("wb-is-loading");
            // Force a paint before the browser starts the navigation/request.
            overlay.getBoundingClientRect();
        }
    }
}, true);


// Keep an authenticated Workbeam tab alive while it remains visible.
// The server refreshes the sliding session expiry; this request never redirects
// the browser and stops quietly if the session has genuinely expired.
(() => {
    const keepaliveUrl = document.body?.dataset.sessionKeepaliveUrl;
    if (!keepaliveUrl) return;

    let stopped = false;
    let inFlight = false;
    const intervalMs = 4 * 60 * 1000;

    async function refreshSession() {
        if (stopped || inFlight || document.visibilityState !== "visible") return;
        inFlight = true;
        try {
            const response = await fetch(keepaliveUrl, {
                method: "GET",
                credentials: "same-origin",
                cache: "no-store",
                redirect: "manual",
                headers: { "X-Requested-With": "XMLHttpRequest" },
            });
            if (response.status === 401 || response.type === "opaqueredirect") {
                stopped = true;
                document.dispatchEvent(new CustomEvent("workbeam:session-expired"));
            }
        } catch (_error) {
            // A transient network failure must not log the user out.
        } finally {
            inFlight = false;
        }
    }

    refreshSession();
    window.setInterval(refreshSession, intervalMs);
    document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible") refreshSession();
    });
    window.addEventListener("focus", refreshSession);
})();

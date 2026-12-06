const themeToggle = document.getElementById("themeToggle");
const html = document.documentElement;
const savedTheme = localStorage.getItem("workbeam-theme");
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
    localStorage.setItem("workbeam-theme", newTheme);
    updateThemeControl(newTheme);
});


// Reliable loading feedback for long-running Workbeam actions.
// Use capture phase so the overlay is shown before other submit handlers run.
document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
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

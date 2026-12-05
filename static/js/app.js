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


// Progressive loading feedback for longer-running form submissions.
// Forms opt in with data-loading-overlay or data-loading-text.
document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    if (form.dataset.loadingHandled === "true") return;

    const submitter = event.submitter || form.querySelector(
        'button[type="submit"], input[type="submit"]'
    );
    if (!submitter) return;

    form.dataset.loadingHandled = "true";
    submitter.disabled = true;

    if (submitter instanceof HTMLButtonElement) {
        submitter.dataset.originalContent = submitter.innerHTML;
        submitter.innerHTML = `
            <span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
            <span>${form.dataset.loadingText || "Working..."}</span>
        `;
    } else if (submitter instanceof HTMLInputElement) {
        submitter.dataset.originalValue = submitter.value;
        submitter.value = form.dataset.loadingText || "Working...";
    }

    if (form.dataset.loadingOverlay === "true") {
        const overlay = document.getElementById("wbLoadingOverlay");
        const title = document.getElementById("wbLoadingTitle");
        const copy = document.getElementById("wbLoadingCopy");

        if (overlay) {
            if (title) title.textContent = form.dataset.loadingTitle || "Working on your request";
            if (copy) copy.textContent = form.dataset.loadingCopy || "Please keep this page open. This may take a moment.";
            overlay.hidden = false;
            overlay.setAttribute("aria-hidden", "false");
            document.body.classList.add("wb-is-loading");
        }
    }
});

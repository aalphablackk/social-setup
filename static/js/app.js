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

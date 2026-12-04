(() => {
    const tabs = Array.from(document.querySelectorAll("[data-tour-tab]"));
    const panels = Array.from(document.querySelectorAll("[data-tour-panel]"));

    function activate(tab, moveFocus = false) {
        const selected = tab.dataset.tourTab;

        tabs.forEach((item) => {
            const active = item === tab;
            item.classList.toggle("active", active);
            item.setAttribute("aria-selected", String(active));
            item.tabIndex = active ? 0 : -1;
        });

        panels.forEach((panel) => {
            const active = panel.dataset.tourPanel === selected;
            panel.hidden = !active;
            panel.classList.toggle("active", active);
        });

        if (moveFocus) tab.focus();
    }

    tabs.forEach((tab, index) => {
        tab.addEventListener("click", () => activate(tab));
        tab.addEventListener("keydown", (event) => {
            let nextIndex = index;
            if (event.key === "ArrowRight") nextIndex = (index + 1) % tabs.length;
            else if (event.key === "ArrowLeft") nextIndex = (index - 1 + tabs.length) % tabs.length;
            else if (event.key === "Home") nextIndex = 0;
            else if (event.key === "End") nextIndex = tabs.length - 1;
            else return;

            event.preventDefault();
            activate(tabs[nextIndex], true);
        });
    });
})();

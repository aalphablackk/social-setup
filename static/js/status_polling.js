// Shared status polling for saved background jobs. Never send a second request
// while the first is outstanding; transient outages must not restart a job.
function pollJobStatus({ url, onStatus, onUnavailable, onReconnect, interval = 4000 }) {
    let stopped = false;
    let failures = 0;
    let timer;

    function stop() {
        stopped = true;
        window.clearTimeout(timer);
    }

    async function poll() {
        if (stopped) return;
        try {
            const response = await fetch(url, {
                credentials: "same-origin",
                headers: { "Accept": "application/json", "X-Requested-With": "XMLHttpRequest" },
                cache: "no-store",
            });
            if (stopped) return;
            if (response.redirected || [401, 403, 404].includes(response.status)) {
                stop();
                onUnavailable();
                return;
            }
            if (!response.ok) throw new Error("Status request failed");
            const data = await response.json();
            if (stopped) return;
            if (typeof data.status !== "string") throw new Error("Invalid status response");
            failures = 0;
            if (onStatus(data)) stop();
        } catch (_error) {
            if (stopped) return;
            failures += 1;
            onReconnect();
        }
        if (!stopped) {
            timer = window.setTimeout(poll, Math.min(interval + failures * 2000, 15000));
        }
    }

    poll();
    return stop;
}

function startVisualStatusPolling(job) {
    const status = job.querySelector("[data-visual-job-status]");
    const label = job.querySelector("[data-visual-job-label]");
    const spinner = job.querySelector("[data-visual-job-spinner]");
    const progress = job.querySelector("[data-visual-job-progress]");

    pollJobStatus({
        url: job.dataset.statusUrl,
        onStatus(data) {
            status.textContent = data.message || (data.status === "running"
                ? "Generating and composing your slide artwork…"
                : data.status);
            label.textContent = data.status.replaceAll("_", " ");
            job.dataset.state = data.status;
            if (!data.terminal) return false;
            window.location.reload();
            return true;
        },
        onUnavailable() {
            status.textContent = "Status unavailable. Sign in again or reopen this saved draft.";
            label.textContent = "Unavailable";
            job.dataset.state = "unavailable";
            spinner?.classList.add("d-none");
            progress?.classList.remove("progress-bar-animated", "progress-bar-striped");
        },
        onReconnect() {
            status.textContent = "Connection interrupted. Reconnecting to your saved visual job…";
        },
    });
}

document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-visual-job]").forEach(startVisualStatusPolling);
});

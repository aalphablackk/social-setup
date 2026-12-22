// Deterministic browser-logic tests with a fake fetch and scheduler.
const assert = require("node:assert/strict");
const { test } = require("node:test");
const { readFileSync } = require("node:fs");
const vm = require("node:vm");

function browser(fetch) {
    const timers = [];
    const context = vm.createContext({
        fetch,
        window: {
            setTimeout(callback, delay) {
                timers.push({ callback, delay });
                return timers.length;
            },
            clearTimeout() {
                timers.length = 0;
            },
        },
        document: { addEventListener() {} },
    });
    vm.runInContext(readFileSync("static/js/status_polling.js", "utf8"), context);
    return { poll: context.pollJobStatus, timers };
}

const tick = () => new Promise(resolve => setImmediate(resolve));
const response = (status, data, redirected = false) => ({
    status, redirected, ok: status >= 200 && status < 300,
    json: async () => data,
});

test("slow requests do not overlap", async () => {
    let resolveFetch;
    let calls = 0;
    const { poll, timers } = browser(() => {
        calls++;
        return new Promise(resolve => { resolveFetch = resolve; });
    });
    poll({ url: "/status/", onStatus: () => false,
        onUnavailable: assert.fail, onReconnect: assert.fail });
    await tick();
    assert.equal(calls, 1);
    assert.equal(timers.length, 0);
    resolveFetch(response(200, { status: "running" }));
    await tick();
    assert.equal(timers.length, 1);
});

test("expired session, access denial and missing job stop polling", async () => {
    for (const result of [response(200, null, true), response(401), response(403), response(404)]) {
        let unavailable = 0;
        const { poll, timers } = browser(async () => result);
        poll({ url: "/status/", onStatus: assert.fail,
            onUnavailable: () => unavailable++, onReconnect: assert.fail });
        await tick();
        assert.equal(unavailable, 1);
        assert.equal(timers.length, 0);
    }
});

test("outage displays reconnect, backs off, and resets on recovery", async () => {
    const results = [response(503), response(200, { status: "running" }),
        response(200, { status: "completed" })];
    let reconnect = 0;
    const received = [];
    const { poll, timers } = browser(async () => results.shift());
    poll({ url: "/status/", interval: 1000,
        onStatus: data => { received.push(data.status); return data.status === "completed"; },
        onUnavailable: assert.fail, onReconnect: () => reconnect++ });
    await tick();
    assert.equal(reconnect, 1);
    assert.equal(timers[0].delay, 3000);
    timers.shift().callback();
    await tick();
    assert.equal(timers[0].delay, 1000);
    timers.shift().callback();
    await tick();
    assert.deepEqual(received, ["running", "completed"]);
    assert.equal(timers.length, 0);
});

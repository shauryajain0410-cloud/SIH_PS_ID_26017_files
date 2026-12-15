import assert from "node:assert/strict";
import test from "node:test";
import { runProjectRequest } from "../lib/project-request.ts";
import { fetchProjects } from "../lib/api.ts";

function deferred() {
  let resolve, reject;
  const promise = new Promise((res, rej) => { resolve = res; reject = rej; });
  return { promise, resolve, reject };
}
const flush = () => new Promise((resolve) => setImmediate(resolve));

test("an obsolete response cannot overwrite a newer filtered page or its loading state", async () => {
  const slow = deferred();
  const fast = deferred();
  const events = [];
  const handlers = {
    success: (data) => events.push(data),
    failure: (error) => events.push(error.message),
    settled: () => events.push("settled"),
  };
  let oldSignal;
  const cancel = runProjectRequest((signal) => { oldSignal = signal; return slow.promise; }, handlers);
  cancel();
  assert.equal(oldSignal.aborted, true);
  runProjectRequest(() => fast.promise, handlers);
  fast.resolve("new page");
  await flush();
  slow.resolve("obsolete page");
  await flush();
  assert.deepEqual(events, ["new page", "settled"]);
});

test("aborted rejection is silent; active errors still settle", async () => {
  const old = deferred();
  const active = deferred();
  const events = [];
  const handlers = {
    success: () => events.push("unexpected result"),
    failure: (error) => events.push(error.message),
    settled: () => events.push("settled"),
  };
  const cancel = runProjectRequest(() => old.promise, handlers);
  cancel();
  old.reject(new Error("obsolete error"));
  runProjectRequest(() => active.promise, handlers);
  active.reject(new Error("active error"));
  await flush();
  assert.deepEqual(events, ["active error", "settled"]);
});

test("project API preserves evidence filtering, paging, sorting and cancellation", async (t) => {
  const controller = new AbortController();
  t.mock.method(globalThis, "fetch", async (url, options) => {
    const parsed = new URL(url);
    assert.equal(parsed.pathname, "/api/projects");
    assert.equal(parsed.searchParams.get("data_completeness"), "Partial Data");
    assert.equal(parsed.searchParams.get("region"), "North");
    assert.equal(parsed.searchParams.has("sector"), false);
    assert.equal(parsed.searchParams.get("page"), "2");
    assert.equal(parsed.searchParams.get("page_size"), "25");
    assert.equal(parsed.searchParams.get("sort_order"), "asc");
    assert.equal(options.signal, controller.signal);
    return new Response(JSON.stringify({
      total_count: 26, page: 2, page_size: 25, total_pages: 2,
      projects: [{ project_id: "P-26", data_completeness: "Partial Data", missing_field_count: 2 }],
    }));
  });
  const result = await fetchProjects({
    region: "North", sector: "All", data_completeness: "Partial Data",
    page: 2, page_size: 25, sort_order: "asc",
  }, controller.signal);
  assert.equal(result.page, 2);
  assert.equal(result.total_count, 26);
  assert.equal(result.total_pages, 2);
  assert.equal(result.projects[0].data_completeness, "Partial Data");
  assert.equal(result.projects[0].missing_field_count, 2);
});

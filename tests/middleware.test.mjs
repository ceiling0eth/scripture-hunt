/**
 * The wrong-host redirect must actually fire, and must not touch the canonical host.
 *
 * A regression here is silent and expensive: either both hosts get indexed, or every request on
 * the real domain starts redirecting to itself.
 */
import assert from "node:assert";
import { onRequest } from "../functions/_middleware.js";

let passed = 0;
async function test(name, fn) { await fn(); passed++; console.log(`  ok  ${name}`); }

const nextCalls = [];
const next = async () => {
  nextCalls.push(1);
  return new Response("static asset", { status: 200 });
};

await test("redirects the old pages.dev host with a permanent status", async () => {
  nextCalls.length = 0;
  const res = await onRequest({ request: new Request("https://scripture-hunt.pages.dev/v/psalms-23-1/"), next });
  assert.equal(res.status, 308);
  assert.equal(res.headers.get("Location"), "https://scripturehunt.com/v/psalms-23-1/");
  assert.equal(nextCalls.length, 0, "the asset must not be served on the old host");
});

await test("keeps the query string", async () => {
  const res = await onRequest({ request: new Request("https://scripture-hunt.pages.dev/?verse=psalms-23-1&ref=abc"), next });
  assert.equal(res.headers.get("Location"), "https://scripturehunt.com/?verse=psalms-23-1&ref=abc");
});

await test("redirects the API too, so tracking never lands on the old host", async () => {
  const res = await onRequest({ request: new Request("https://scripture-hunt.pages.dev/api/track"), next });
  assert.equal(res.status, 308);
  assert.equal(res.headers.get("Location"), "https://scripturehunt.com/api/track");
});

await test("serves the canonical host untouched", async () => {
  nextCalls.length = 0;
  const res = await onRequest({ request: new Request("https://scripturehunt.com/v/psalms-23-1/"), next });
  assert.equal(res.status, 200);
  assert.equal(await res.text(), "static asset");
  assert.equal(nextCalls.length, 1);
});

await test("leaves preview deployments alone", async () => {
  nextCalls.length = 0;
  const res = await onRequest({ request: new Request("https://abc123.scripture-hunt.pages.dev/"), next });
  assert.equal(res.status, 200, "only the production host redirects; previews must stay usable");
  assert.equal(nextCalls.length, 1);
});

console.log(`\n${passed} middleware checks passed`);

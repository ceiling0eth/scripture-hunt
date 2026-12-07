/**
 * The verse pages exist for search. Their only asset is that each one differs from the other 599 —
 * if they are one template with the text swapped, a search engine has no reason to keep them and a
 * reader has no reason to stay. These checks assert the differences are really there.
 */
import assert from "node:assert";
import { readFileSync, readdirSync, existsSync } from "node:fs";
import { join } from "node:path";

const ROOT = new URL("..", import.meta.url).pathname;
const V = join(ROOT, "v");

let passed = 0;
function test(name, fn) { fn(); passed++; console.log(`  ok  ${name}`); }

function page(slug) {
  return readFileSync(join(V, slug, "index.html"), "utf8");
}

test("every puzzle has a page", () => {
  const puzzles = JSON.parse(readFileSync(join(ROOT, "data/puzzles.json"), "utf8"));
  const dirs = readdirSync(V);
  assert.equal(dirs.length, puzzles.length, `expected ${puzzles.length} pages, found ${dirs.length}`);
  for (const p of puzzles.slice(0, 25)) {
    const slug = p.ref.toLowerCase().replace(/:/g, "-").replace(/\s+/g, "-").replace(/[^a-z0-9-]/g, "");
    assert.ok(existsSync(join(V, slug, "index.html")), `missing page for ${p.ref}`);
  }
});

test("a page names the puzzle, not the site, in its title and h1", () => {
  const html = page("psalms-131-1");
  assert.match(html, /<title>Psalms 131:1 Word Search/);
  assert.match(html, /<h1>Psalms 131:1 Word Search<\/h1>/);
});

test("a page carries facts that only it can have", () => {
  const html = page("psalms-131-1");
  assert.match(html, /About this puzzle/);
  assert.match(html, /Difficulty/);
  assert.match(html, /Hidden share/);
  assert.match(html, /Longest word/);
  assert.match(html, /First letters, in order/);
});

test("two pages do not share their fact block", () => {
  const a = page("psalms-131-1");
  const b = page("genesis-1-2");
  const block = (h) => h.slice(h.indexOf("About this puzzle"), h.indexOf("Play this verse"));
  assert.notEqual(block(a), block(b), "the facts must be computed per verse");
});

test("difficulty labels use every bucket", () => {
  const seen = new Set();
  for (const slug of readdirSync(V).slice(0, 200)) {
    const m = page(slug).match(/<dt>Difficulty<\/dt><dd>(\w+)<\/dd>/);
    if (m) seen.add(m[1]);
  }
  for (const label of ["Easy", "Medium", "Tricky"]) {
    assert.ok(seen.has(label), `no page used the ${label} bucket; the cut points are wrong`);
  }
});

test("a page links to other passages in the same book", () => {
  const html = page("1-chronicles-15-28");
  const more = html.match(/<nav class="more">[\s\S]*?<\/nav>/);
  assert.ok(more, "expected an in-book link block");
  const links = more[0].match(/href="\/v\/[^"]+"/g) || [];
  assert.ok(links.length >= 1, "the block should contain links");
  assert.ok(!more[0].includes('1-chronicles-15-28'), "a page must not link to itself");
  assert.match(more[0], /More from 1 Chronicles/);
});

test("the verse page never advertises the old host", () => {
  const html = page("psalms-131-1");
  const withoutRedirect = html.replace(/<script>[\s\S]*?<\/script>/g, "");
  assert.ok(!withoutRedirect.includes("scripture-hunt.pages.dev"),
    "only the redirect script may mention pages.dev");
});

console.log(`\n${passed} page checks passed`);

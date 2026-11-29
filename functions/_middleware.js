/**
 * Send the *.pages.dev host to the canonical domain with a real 301.
 *
 * Cloudflare Pages cannot do this in _redirects (no hostname matching) and pages.dev is not a zone
 * you can attach a rule to, so the only place with visibility of the Host header is a Function.
 * A Function runs before the static asset is served, which means a crawler gets an actual redirect
 * instead of a JavaScript jump it never executes.
 *
 * Scope: every request, including /api/*. The two hosts share one deployment, so a request that
 * arrives on the wrong host must not be served at all — otherwise both copies get indexed.
 */
const CANONICAL = "https://scripturehunt.com";
const OLD_HOSTS = new Set(["scripture-hunt.pages.dev"]);

export async function onRequest({ request, next }) {
  const url = new URL(request.url);
  if (!OLD_HOSTS.has(url.hostname)) return next();

  const target = CANONICAL + url.pathname + url.search;
  // 308 keeps the method and body for POSTs (/api/track); browsers and crawlers treat it like 301.
  return new Response(null, { status: 308, headers: { Location: target } });
}

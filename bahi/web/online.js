"use strict";
// The online demo: the same Python program runs inside this page (Pyodide). Nothing is sent anywhere; bills are made up and were read by Patram before.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.0/full/";
const boot = document.createElement("p");
boot.id = "boot";
boot.setAttribute("role", "status");
boot.textContent = "Loading the program into this page, about 20 MB. It then runs on your computer only.";
document.body.append(boot);

window.bahiReady = (async () => {
  await new Promise((ok, no) => document.head.append(Object.assign(document.createElement("script"), { src: PYODIDE + "pyodide.js", onload: ok, onerror: no })));
  const py = await loadPyodide({ indexURL: PYODIDE });
  await py.loadPackage(["numpy", "pillow"]);
  py.unpackArchive(await (await realFetch("bahi.zip")).arrayBuffer(), "zip", { extractDir: "/bahi" });
  py.runPython(`
import sys, json
sys.path.insert(0, "/bahi")
from bahi.shop import Shop, Problem, answer
from bahi.live import SavedReader
shop, reader = Shop("/bahi/demo/shop", None, True), SavedReader()
shop.status = "demo"
def call(method, path, name, body):
    try:
        got = answer(shop, method, path, name, bytes(body.to_py()) if body else b"")
        while not shop.waiting.empty():
            shop.read_next(reader)
    except Problem as e:
        return 400, "application/json", json.dumps({"error": str(e)}).encode()
    if got is None:
        return 404, "application/json", b'{"error": "There is nothing here."}'
    if isinstance(got, tuple):
        return 200, got[1], got[0]
    return 200, "application/json", json.dumps(got, default=str, ensure_ascii=False).encode()
`);
  const call = py.globals.get("call");
  window.bahiCall = (method, path, body) => {
    const url = new URL(path, "http://bahi"), r = call(method, decodeURIComponent(url.pathname), url.searchParams.get("name") || "file", body || null);
    const [status, type, data] = [r.get(0), r.get(1), r.get(2)], bytes = data.toJs();
    data.destroy(); r.destroy();
    return { status, type, bytes };
  };
  boot.remove();
})();
window.bahiReady.catch(e => { boot.textContent = "The program could not be loaded: " + e.message; });

const realFetch = window.fetch.bind(window);
window.fetch = async (path, o = {}) => {
  if (typeof path !== "string" || !path.startsWith("/")) return realFetch(path, o);
  await window.bahiReady;
  const body = o.body == null ? null : new Uint8Array(await new Response(o.body).arrayBuffer());
  const r = bahiCall(o.method || "GET", path, body);
  return new Response(r.bytes, { status: r.status, headers: { "Content-Type": r.type } });
};
window.bahiUrl = path => { const r = bahiCall("GET", path); return URL.createObjectURL(new Blob([r.bytes], { type: r.type })); };

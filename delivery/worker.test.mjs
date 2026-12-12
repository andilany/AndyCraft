import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import test from "node:test";

const installer = "#!/usr/bin/env bash\nprintf '%s\\n' 'Готово'\n";
const wheel = Buffer.from([0x50, 0x4b, 0x03, 0x04, 0x00, 0xff, 0x80, 0x0a]);
const sha256 = (data) => createHash("sha256").update(data).digest("hex");
const wheelPath = `/dist/${sha256(wheel)}/andycraft-0.4.0-py3-none-any.whl`;
const source = await readFile(new URL("./worker.mjs", import.meta.url), "utf8");
const moduleText = [
  `const INSTALLER = ${JSON.stringify(installer)};`,
  `const WHEEL_BASE64 = ${JSON.stringify(wheel.toString("base64"))};`,
  `const WHEEL_PATH = ${JSON.stringify(wheelPath)};`,
  source,
].join("\n");
const { default: worker } = await import(
  `data:text/javascript;base64,${Buffer.from(moduleText).toString("base64")}`
);

function request(path, method = "GET") {
  return worker.fetch(new Request(`https://test.invalid${path}`, { method }));
}

test("installer returns the exact UTF-8 bytes and a matching sha256sum file", async () => {
  const script = await request("/install");
  assert.equal(script.status, 200);
  assert.deepEqual(Buffer.from(await script.arrayBuffer()), Buffer.from(installer));
  const digest = await request("/install.sha256");
  assert.equal(await digest.text(), `${sha256(installer)}  install\n`);
});

test("help uses the published installer URL without reflecting the request host", async () => {
  const response = await request("/");
  const text = await response.text();
  assert.match(text, /AndyCraft/);
  assert.match(text, /[а-яё]/iu);
  assert.match(text, /https:\/\/andycraft\.andyforge\.com\/install/);
  assert.doesNotMatch(text, /test\.invalid/);
});

test("wheel response preserves binary bytes and can be cached immutably", async () => {
  const response = await request(wheelPath);
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("content-type"), "application/octet-stream");
  assert.equal(response.headers.get("cache-control"), "public, max-age=31536000, immutable");
  assert.deepEqual(Buffer.from(await response.arrayBuffer()), wheel);
});

test("HEAD matches GET headers without a body, including error responses", async () => {
  for (const path of ["/", "/install", "/install.sha256", wheelPath, "/not-found"]) {
    const get = await request(path);
    const head = await request(path, "HEAD");
    assert.equal(get.status, path === "/not-found" ? 404 : 200);
    assert.equal(head.status, get.status);
    assert.equal(head.body, null);
    assert.deepEqual([...head.headers], [...get.headers]);
    assert.equal(get.headers.get("x-content-type-options"), "nosniff");
    if (path !== wheelPath) {
      assert.equal(get.headers.get("content-type"), "text/plain; charset=utf-8");
      assert.equal(get.headers.get("cache-control"), "no-store");
    }
  }
});

test("unknown paths and lookalike wheel URLs are not served", async () => {
  for (const path of [
    "/install/",
    "/INSTALL",
    "/dist/",
    wheelPath.replace(sha256(wheel), "0".repeat(64)),
    wheelPath.replace("0.4.0", "0.4.1"),
    `${wheelPath}/extra`,
  ]) {
    assert.equal((await request(path)).status, 404);
  }
});

test("only GET and HEAD are accepted", async () => {
  for (const method of ["POST", "PUT", "DELETE", "OPTIONS"]) {
    const response = await request("/install", method);
    assert.equal(response.status, 405);
    assert.equal(response.headers.get("allow"), "GET, HEAD");
    assert.equal(response.headers.get("cache-control"), "no-store");
  }
});

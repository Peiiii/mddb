import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import {
  copyFileSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import * as sdk from "@peiiii/mddb";

const source = new URL("../mddb/assets/quickstart.md", import.meta.url);
const name = "notes space.md";

function notebook(t) {
  const cwd = mkdtempSync(join(tmpdir(), "mddb sdk "));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  const file = join(cwd, name);
  copyFileSync(source, file);
  // A consumer's working directory must never shadow the packaged engine.
  writeFileSync(join(cwd, "mddb.py"), "raise RuntimeError('wrong core')");
  return { cwd, file };
}

function trackWorker(cwd) {
  const python = join(cwd, "tracked python");
  const log = join(cwd, "worker.log");
  writeFileSync(python, `#!/bin/sh
log="$(dirname "$0")/worker.log"
echo "start $*" >> "$log"
python3 "$@"
status=$?
echo "exit $status" >> "$log"
exit "$status"
`, { mode: 0o755 });
  return { python, log };
}

test("one-shot exports inspect, preview, write and read the same notebook", async t => {
  const { file } = notebook(t);
  const before = readFileSync(file);
  assert.deepEqual(await sdk.tables(file), ["tasks"]);
  const entries = await sdk.inspect(file);
  assert.ok(entries.some(e => e.kind === "list" && e.path === "lists.signoff"));
  assert.equal(await sdk.get(file, "meta.status"), "DRAFT");
  const update = "UPDATE tasks SET title='完成' WHERE id=1";
  assert.match(await sdk.exec(file, update, { dryRun: true }), /完成/);
  assert.match(await sdk.set(file, "meta.status", "READY", { dryRun: true }), /READY/);
  assert.match(await sdk.list("check", file, "signoff", "Tests pass", { dryRun: true }), /\[x\]/);
  assert.deepEqual(readFileSync(file), before);

  assert.equal(await sdk.exec(file, update), "");
  assert.deepEqual(await sdk.query(file, "SELECT title FROM tasks WHERE id=1"), [{ title: "完成" }]);
  assert.equal(await sdk.set(file, "objects.goals.limits", { count: 7 }), "");
  assert.equal(await sdk.list("add", file, "signoff", "Deployed", { done: true }), "");
  const dump = await sdk.dump(file);
  assert.deepEqual(dump.objects.goals.limits, { count: 7 });
  assert.deepEqual(dump.lists.signoff.at(-1), { text: "Deployed", done: true });
  await assert.rejects(sdk.get(file, "meta.missing"), error =>
    error instanceof sdk.MddbError && error.code === "ValueError" && /missing/.test(error.message));
});

test("one lazy child serves concurrent IDs, observes external changes and drains on close", async t => {
  const { cwd, file } = notebook(t);
  const { python, log } = trackWorker(cwd);
  const client = sdk.createClient({ cwd, python });
  t.after(() => client.close());
  assert.equal(existsSync(log), false);

  const reads = Array.from({ length: 24 }, (_, i) => client.query(name, `SELECT ${i} AS n`));
  const bad = assert.rejects(client.query(name, "SELECT * FROM signoff"), sdk.MddbError);
  const tables = client.tables(name);
  assert.deepEqual(await Promise.all(reads), reads.map((_, n) => [{ n }]));
  await bad;
  assert.deepEqual(await tables, ["tasks"]);
  assert.equal(readFileSync(log, "utf8"), "start -m mddb worker\n");
  assert.ok((await client.inspect(name)).some(e => e.kind === "table"));
  writeFileSync(file, readFileSync(file, "utf8").replace("DRAFT", "EXTERNAL"));
  assert.equal(await client.get(name, "meta.status"), "EXTERNAL");

  const path = "objects.goals.limits.target_ms";
  await client.set(name, path, "42", { json: true });
  assert.equal(await client.get(name, path), 42);
  await client.list("check", name, "signoff", "Tests pass");
  assert.equal((await client.dump(name)).lists.signoff[0].done, true);
  await client.list("uncheck", name, "signoff", "Tests pass");
  assert.equal(await client.get(name, "lists.signoff.0.done"), false);
  const write = client.exec(name, "UPDATE tasks SET status='DONE' WHERE id=2");
  const read = client.query(name, "SELECT status FROM tasks WHERE id=2");
  const closing = client.close();
  assert.equal(await write, "");
  assert.deepEqual(await read, [{ status: "DONE" }]);
  await closing;
  await client.close();
  assert.equal(readFileSync(log, "utf8"), "start -m mddb worker\nexit 0\n");
  await assert.rejects(client.dump(name), { code: "CLIENT_CLOSED" });
});

test("invalid values, unused clients, missing Python and premature exits", async t => {
  const { cwd, file } = notebook(t);
  const unused = sdk.createClient({ python: "/missing/mddb-python" });
  await unused.close();
  await assert.rejects(unused.inspect(file), { code: "CLIENT_CLOSED" });
  const broken = sdk.createClient({ python: "/missing/mddb-python" });
  await assert.rejects(broken.tables(file), { code: "WORKER_ERROR" });
  await broken.close();

  const python = join(cwd, "broken");
  writeFileSync(python, "#!/bin/sh\necho 'worker failed' >&2\nexit 1\n", { mode: 0o755 });
  const client = sdk.createClient({ python });
  const results = await Promise.allSettled([client.get(file, "meta.status"), client.dump(file)]);
  for (const result of results) {
    assert.equal(result.status, "rejected");
    assert.ok(result.reason instanceof sdk.MddbError);
    assert.equal(result.reason.code, "WORKER_ERROR");
  }
  await client.close();

  const circular = {};
  circular.self = circular;
  for (const value of [undefined, NaN, Infinity, 1n, circular, { invalid: undefined }]) {
    await assert.rejects(sdk.set(file, "meta.status", value), { code: "INVALID_PARAMS" });
  }
  assert.deepEqual(readFileSync(file), readFileSync(source));
});

test("an idle worker follows parent exit without an explicit close", async t => {
  const { cwd, file } = notebook(t);
  const { python, log } = trackWorker(cwd);
  const parent = spawnSync(process.execPath, ["--input-type=module", "-e", `
    import { createClient } from "@peiiii/mddb";
    await createClient({ python: process.argv[1] }).tables(process.argv[2]);
  `, python, file], { cwd: new URL("../", import.meta.url), timeout: 10000, encoding: "utf8" });
  assert.equal(parent.status, 0, parent.error?.message || parent.stderr);
  for (let i = 0; i < 100 && !readFileSync(log, "utf8").includes("exit"); i++) await delay(20);
  assert.equal(readFileSync(log, "utf8"), "start -m mddb worker\nexit 0\n");
});

test("the client matches out-of-order replies by ID and rejects malformed replies", async t => {
  const { cwd } = notebook(t);
  const python = join(cwd, "reply fixture");
  writeFileSync(python, `#!/usr/bin/env node
const lines = require("node:readline").createInterface({ input: process.stdin });
const batch = [];
lines.on("line", line => {
  const { id, params } = JSON.parse(line);
  batch.push({ id, ok: true, result: params.path });
  if (batch.length === 2) {
    for (const reply of batch.slice().reverse()) console.log(JSON.stringify(reply));
  } else if (batch.length === 3) {
    console.log(JSON.stringify({ id, ok: true }));
  }
});
`, { mode: 0o755 });
  const client = sdk.createClient({ cwd, python });
  t.after(() => client.close());
  const first = client.get(name, "meta.owner");
  const second = client.get(name, "meta.status");
  assert.deepEqual(await Promise.all([first, second]), ["meta.owner", "meta.status"]);
  await assert.rejects(client.get(name, "meta.owner"), { code: "WORKER_ERROR" });
});

import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const cli = fileURLToPath(new URL("../bin/mddb.js", import.meta.url));
const run = (args, cwd, env = process.env) =>
  spawnSync(process.execPath, [cli, ...args], { cwd, env, encoding: "utf8" });

test("npm launcher keeps cwd, literal values, preview semantics and exit codes", () => {
  const cwd = mkdtempSync(join(tmpdir(), "mddb npm "));
  try {
    assert.equal(run(["init", "notes space.md"], cwd).status, 0);
    const original = readFileSync(join(cwd, "notes space.md"));
    const sql = "UPDATE tasks SET title='$(echo literal)' WHERE id=1";
    assert.equal(
      run(["exec", "notes space.md", sql, "--dry-run"], cwd).status,
      0,
    );
    assert.deepEqual(readFileSync(join(cwd, "notes space.md")), original);
    assert.equal(run(["exec", "notes space.md", sql], cwd).status, 0);
    const result = run(
      [
        "query",
        "notes space.md",
        "SELECT title FROM tasks WHERE id=1",
        "--format",
        "json",
      ],
      cwd,
    );
    assert.equal(result.status, 0);
    assert.deepEqual(JSON.parse(result.stdout), [{ title: "$(echo literal)" }]);
    assert.equal(run(["init", "notes space.md"], cwd).status, 1);
    assert.equal(run(["unknown-command"], cwd).status, 2);
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
});

test("an invalid explicit Python executable produces an actionable error", () => {
  const result = run(["--version"], tmpdir(), {
    ...process.env,
    MDDB_PYTHON: "/missing/mddb-python",
  });
  assert.equal(result.status, 1);
  assert.match(result.stderr, /Python 3\.10\+/);
});

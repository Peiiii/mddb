import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));

export class MddbError extends Error {
  constructor(code, message) {
    super(message);
    this.name = "MddbError";
    this.code = code;
  }
}

// JSON.stringify would silently drop unsupported values or convert them to null.
function jsonValue(key, value) {
  if (Number.isFinite(value) || ["string", "boolean", "object"].includes(typeof value)) {
    return value;
  }
  throw new TypeError("Expected a JSON value");
}

function startWorker(python) {
  // Run -m from the package, never from a directory containing user documents.
  const child = spawn(python, ["-m", "mddb", "worker"], {
    cwd: root,
    env: { ...process.env, PYTHONPATH: root, PYTHONNOUSERSITE: "1" },
    stdio: "pipe",
  });
  const pending = new Map();
  const handles = [child, child.stdin, child.stdout, child.stderr];
  const lines = createInterface({ input: child.stdout, crlfDelay: Infinity });
  let stderr = "";
  let failure;
  let closing = false;

  // Idle workers must not keep Node alive. Parent exit closes the pipe, so
  // Python sees EOF even when the caller never explicitly closes the client.
  function keepAlive(active) {
    for (const handle of handles) {
      if (active) handle.ref();
      else handle.unref();
    }
  }

  function fail(error) {
    failure ??= new MddbError("WORKER_ERROR", error.message);
    for (const { reject } of pending.values()) reject(failure);
    pending.clear();
    child.stdin.destroy();
  }

  for (const handle of handles) handle.on("error", fail);
  lines.on("error", fail);
  child.stderr.setEncoding("utf8").on("data", chunk => {
    stderr = (stderr + chunk).slice(-4096);
  });
  const closed = new Promise(resolveClose => {
    child.once("close", (code, signal) => {
      if (!closing || pending.size || code !== 0) {
        fail(new Error(stderr.trim() || `Worker exited unexpectedly (${signal ?? code})`));
      }
      resolveClose();
    });
  });

  lines.on("line", line => {
    try {
      const response = JSON.parse(line);
      const request = pending.get(response.id);
      if (request && response.ok === true && Object.hasOwn(response, "result")) {
        request.resolve(response.result);
      } else if (request && response.ok === false &&
                 typeof response.error?.code === "string" &&
                 typeof response.error.message === "string") {
        request.reject(new MddbError(response.error.code, response.error.message));
      } else {
        throw new Error("Invalid MDDB worker response");
      }
      pending.delete(response.id);
      if (!pending.size && !closing) keepAlive(false);
    } catch (error) {
      fail(error);
    }
  });

  return {
    send(id, line) {
      if (failure) return Promise.reject(failure);
      if (!pending.size) keepAlive(true);
      return new Promise((resolve, reject) => {
        pending.set(id, { resolve, reject });
        child.stdin.write(line);
      });
    },
    close() {
      if (!closing) {
        closing = true;
        keepAlive(true);
        child.stdin.end();
      }
      return closed;
    },
  };
}

function methods(call) {
  return {
    inspect: file => call("inspect", file),
    tables: file => call("tables", file),
    query: (file, sql) => call("query", file, { sql }),
    get: (file, path) => call("get", file, { path }),
    dump: file => call("dump", file),
    set: (file, path, value, { dryRun = false, json = false } = {}) =>
      call("set", file, { path, value, dryRun, json }),
    exec: (file, sql, { dryRun = false } = {}) =>
      call("exec", file, { sql, dryRun }),
    list: (action, file, name, text, { done = false, dryRun = false } = {}) =>
      call("list", file, { action, name, text, done, dryRun }),
  };
}

function session({ python = process.env.MDDB_PYTHON || "python3", cwd = process.cwd() } = {}) {
  let worker;
  let nextId = 0;
  let closed = false;
  const base = resolve(cwd);
  const command = python.includes("/") ? resolve(base, python) : python;

  async function call(op, file, args) {
    if (closed) throw new MddbError("CLIENT_CLOSED", "MDDB client is closed");
    const id = ++nextId;
    let line;
    try {
      const params = { filePath: resolve(base, file), ...args };
      line = JSON.stringify({ id, op, params }, jsonValue) + "\n";
    } catch (error) {
      throw new MddbError("INVALID_PARAMS", error.message);
    }
    try {
      worker ??= startWorker(command);
    } catch (error) {
      throw new MddbError("WORKER_ERROR", error.message);
    }
    return worker.send(id, line);
  }

  async function close() {
    closed = true;
    await worker?.close();
  }
  return { call, close };
}

export function createClient(options) {
  const { call, close } = session(options);
  return { ...methods(call), close };
}

export const { inspect, tables, query, get, dump, set, exec, list } = methods(
  async (...args) => {
    const client = session();
    try {
      return await client.call(...args);
    } finally {
      await client.close();
    }
  },
);

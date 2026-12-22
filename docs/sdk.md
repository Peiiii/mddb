# Node.js and TypeScript SDK

Install `@peiiii/mddb` locally with `npm install @peiiii/mddb`. Use Node.js 18+ with ES modules and Python 3.10+ on macOS, Linux or WSL. The package includes TypeScript declarations and the same Python core as the CLI. It needs no other npm or Python runtime packages.

Create a sample file with `npx mddb init notebook.md`. Each standalone function runs one short-lived worker.

```js
import { inspect, query, set } from "@peiiii/mddb";

const file = "notebook.md";
console.log(await inspect(file));
console.log(await query(file, "SELECT id, title FROM tasks"));
console.log(await set(file, "meta.status", "READY", { dryRun: true }));
```

For repeated calls, reuse one client. It starts one worker on the first request, processes calls in order and reads the file afresh each time.

```js
import { createClient, MddbError } from "@peiiii/mddb";

const db = createClient({ cwd: "." });
try {
  const file = "notebook.md";
  const [names, status] = await Promise.all([db.tables(file), db.get(file, "meta.status")]);
  console.log(names, status);
  await db.list("check", file, "signoff", "Tests pass");
  console.log(await db.get(file, "lists.signoff.0.done"));
} catch (error) {
  if (error instanceof MddbError) console.error(error.code, error.message);
  throw error;
} finally {
  await db.close();
}
```

Both APIs return promises and accept the same arguments.

| Method | Result |
| --- | --- |
| `inspect(file)` | Array of `{ path, kind, detail }` entries (`InspectResult`) |
| `tables(file)` | Table names, excluding checklists |
| `query(file, sql)` | Array of row objects |
| `get(file, path)` | Value at a dotted path |
| `dump(file)` | Namespace object with metadata, sections, objects, tables and lists |
| `set(file, path, value, opts?)` | Set a JSON-compatible value. Strings stay literal unless `json: true` parses JSON text |
| `exec(file, sql, opts?)` | Apply one writable SQL statement |
| `list(action, file, name, text, opts?)` | `check`, `uncheck` or `add` a checklist entry. Use `done: true` to add a checked entry |

Writes return a unified diff with `{ dryRun: true }` and an empty string on commit. A preview reserves no revision. Each commit checks for concurrent edits and raises `ConflictError` in `error.code` if the source changed during the operation. Reread before deciding whether to retry.

`createClient({ python, cwd })` resolves document paths against `cwd` (default current directory). Python defaults to `MDDB_PYTHON` or `python3`. A request error leaves the client usable. A transport failure rejects pending calls with `WORKER_ERROR`. Create a new client after a failure of this kind. `close()` drains queued work, waits for exit and is safe to repeat. Later calls reject with `CLIENT_CLOSED`.

## Worker protocol

`mddb worker` reads one UTF-8 JSON object per line and flushes one reply per request. Use the method name as `op` and pass named arguments in `params`, with `filePath` for the file and options directly in `params`.

```json
{"id":1,"op":"tables","params":{"filePath":"notebook.md"}}
{"id":1,"ok":true,"result":["tasks"]}
```

Failures return `{ "id": 1, "ok": false, "error": { "code": "...", "message": "..." } }`. Closing stdin ends the worker. It opens no network port.

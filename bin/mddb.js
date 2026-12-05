#!/usr/bin/env node
import { spawn, spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { constants } from "node:os";

class PythonCLI {
  root = resolve(dirname(fileURLToPath(import.meta.url)), "..");

  python = () => {
    if (!["darwin", "linux"].includes(process.platform))
      throw new Error(
        "This Alpha supports macOS and Linux. Windows users can use WSL.",
      );
    const candidates = process.env.MDDB_PYTHON
      ? [process.env.MDDB_PYTHON]
      : ["python3", "python"];
    for (const command of candidates) {
      const check = spawnSync(
        command,
        [
          "-I",
          "-c",
          "import sys;sys.exit(0 if sys.version_info >= (3,10) else 1)",
        ],
        { stdio: "ignore" },
      );
      if (!check.error && check.status === 0) return command;
    }
    throw new Error(
      "Python 3.10+ is required. Install Python or set MDDB_PYTHON to its executable path.",
    );
  };

  run = () => {
    const command = this.python();
    const bootstrap =
      "import sys;sys.path.insert(0,sys.argv.pop(1));from mddb.cli import main;sys.exit(main())";
    const child = spawn(
      command,
      ["-I", "-c", bootstrap, this.root, ...process.argv.slice(2)],
      { stdio: "inherit" },
    );
    for (const signal of ["SIGINT", "SIGTERM"])
      process.on(signal, () => child.kill(signal));
    child.on("error", (error) => {
      console.error(`mddb: ${error.message}`);
      process.exitCode = 1;
    });
    child.on("exit", (code, signal) => {
      process.exitCode = code ?? 128 + (constants.signals[signal] ?? 1);
    });
  };
}

try {
  new PythonCLI().run();
} catch (error) {
  console.error(`mddb: ${error.message}`);
  process.exitCode = 1;
}

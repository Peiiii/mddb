# Examples

All data is synthetic.

- `project-board/`: join tasks and owners, filter a project board.
- `expense-report/`: typed amounts, reimbursement state, category totals.
- `retrieval-lab/`: preview and save a simulated evaluation result. Scores are fixtures.

From the repository root, run `python3 examples/serve.py`. The workspace is on port 8772, the example directory at http://127.0.0.1:8768/examples, and the three examples on ports 8769–8771. This development launcher copies sample data into the ignored `.local/` directory and never changes the fixtures. Installed users can run `mddb workspace --directory ./notes --seed` without cloning the repository.

### Attention

Use [studio.md](attention/studio.md) with the built-in attention view or [the print brief](attention/brief.html). See the [commands](../docs/cli.md#composable-read-only-views).

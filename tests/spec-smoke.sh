set -eu
cli="$(pwd)/bin/mddb"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
doc="$work/work.md"
cat > "$doc" <<'MARKDOWN'
---
status: DRAFT
---
前文必须保留。
<!-- mddb:section name=summary -->
有一项待复核。
<!-- /mddb:section -->
<!-- mddb:object name=goals format=json -->
```json
{"limits":{"target_ms":300}}
```
<!-- mddb:table name=tasks pk=id schema="id:int,owner_id:int,status:text" -->
| id | owner_id | status |
| --- | --- | --- |
| 1 | 7 | TODO |
| 2 | 7 | DONE |
<!-- mddb:table name=owners pk=id schema="id:int,name:text" -->
| id | name |
| --- | --- |
| 7 | 小林 |
<!-- mddb:list name=signoff -->
- [ ] 评审通过
后文必须保留。
MARKDOWN
cat > "$work/template.html" <<'HTML'
<!doctype html>
<meta charset="utf-8">
<output id="state"></output>
<script id="mddb-data" type="application/json"></script>
<script>
  const data = JSON.parse(document.querySelector("#mddb-data").textContent);
  document.querySelector("#state").textContent = data.meta.status;
</script>
HTML
cp "$doc" "$work/original.md"
"$cli" tables "$doc"
"$cli" query "$doc" "SELECT t.id, o.name FROM tasks AS t JOIN owners AS o ON o.id=t.owner_id WHERE t.status='TODO'" --format json > "$work/query.json"
"$cli" render "$doc" --template "$work/template.html" -o "$work/before.html"
"$cli" exec "$doc" "UPDATE tasks SET status='DONE' WHERE id=1" --dry-run > "$work/change.diff"
cmp "$doc" "$work/original.md"
"$cli" exec "$doc" "UPDATE tasks SET status='DONE' WHERE id=1"
cp "$doc" "$work/table-only.md"
"$cli" set "$doc" meta.status READY
"$cli" set "$doc" sections.summary '全部已复核。'
"$cli" set "$doc" objects.goals.limits.target_ms 250 --json
"$cli" list check "$doc" signoff '评审通过'
"$cli" render "$doc" --template "$work/template.html" -o "$work/after.html"
"$cli" dump "$doc" > "$work/dump.json"
python3 - "$work" <<'PY'
import json
import re
import sys
from pathlib import Path
work = Path(sys.argv[1])
def read(name):
    return (work / name).read_text(encoding="utf-8")
def snapshot(name):
    match = re.search(r'<script id="mddb-data" type="application/json">(.*?)</script>',
                      read(name), re.S)
    return json.loads(match.group(1))
assert json.loads(read("query.json")) == [{"id": 1, "name": "小林"}]
assert "TODO" in read("change.diff") and "DONE" in read("change.diff")
def outside_table(data):
    start = data.index(b"\n", data.index(b"<!-- mddb:table name=tasks")) + 1
    end = data.index(b"\n<!-- mddb:table name=owners", start)
    return data[:start], data[end:]
original, updated = [(work / name).read_bytes() for name in ("original.md", "table-only.md")]
assert outside_table(original) == outside_table(updated)
before = snapshot("before.html")
after = snapshot("after.html")
assert before["meta"]["status"] == "DRAFT" and after["meta"]["status"] == "READY"
assert before["tables"]["tasks"]["rows"][0]["status"] == "TODO"
assert [row["status"] for row in after["tables"]["tasks"]["rows"]] == ["DONE", "DONE"]
assert after["sections"]["summary"] == "全部已复核。"
assert after["objects"]["goals"]["limits"]["target_ms"] == 250
assert after["lists"]["signoff"] == [{"text": "评审通过", "done": True}]
assert after == json.loads(read("dump.json"))
print("核心冒烟通过")
PY
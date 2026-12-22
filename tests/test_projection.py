import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mddb import view
from mddb.projection import Projection

EXAMPLE = Path(__file__).resolve().parents[1] / 'tests/fixtures/studio'
DOC = """# NOTES
Do not share this line.

## 展品

| 展品名 | 类别 | 材质 | 展馆 | 私密 |
| --- | --- | --- | --- | --- |
| 春山 | 绘画 | 纸本 | G1 | SECRET |
| 飞鸟 | 雕塑 | 青铜 | | SECRET |

## 展馆

| 编号 | 馆名 | 城市 |
| --- | --- | --- |
| G1 | 一号馆 | 上海 |
"""


class ViewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.doc = self.root / 'input.md'
        self.doc.write_text(DOC)
        self.bind = Projection(EXAMPLE, 'zh')

    def test_combinations_and_privacy(self):
        for source, binding, count in [(self.doc, self.bind, 2),
                                       (EXAMPLE/'studio.md', Projection(EXAMPLE), 4)]:
            original = source.read_bytes()
            data = view.payload(source, binding)
            self.assertEqual(list(data), ['tables'])
            rows = data['tables']['items']['rows']
            self.assertEqual(len(rows), count)
            self.assertEqual(rows[0]['medium'], 'painting')
            self.assertIsNone(rows[-1]['venue'])
            for template in [binding.template, EXAMPLE.parents[2]/'mddb/assets/starter/index.html']:
                out = self.root/'snapshot.html'
                view.export(source, template, out, projection=binding)
                page = out.read_text()
                self.assertNotIn('SECRET', page)
                self.assertNotIn('Do not share', page)
                self.assertIn(rows[0]['title'], page)
            self.assertEqual(source.read_bytes(), original)

    def test_bad_rows_and_schema(self):
        for old, new in [('展品名 |','名字 |'), ('绘画','未知'), ('## 展馆','## X'), ('纸本','')]:
            with self.subTest(old=old):
                self.doc.write_text(DOC.replace(old,new))
                with self.assertRaises(ValueError):
                    view.payload(self.doc, self.bind)

    def test_custom_contract_and_output_protection(self):
        config = self.root/'contract.json'
        config.write_text('{"version":1,"tables":{"things":{"name":"text"}}}')
        mapping = self.root/'binding.json'
        mapping.write_text('{"things":{"table":"展品","fields":{"name":"展品名"}}}')
        projection = Projection(config, mapping)
        rows = view.payload(self.doc, projection)['tables']['things']['rows']
        self.assertEqual(rows, [{'name':'春山'}, {'name':'飞鸟'}])
        for original in [config, mapping, self.doc]:
            with self.assertRaises(ValueError):
                view.export(self.doc, self.bind.template, original, projection=projection)
        for bad in ['{"things":{"field":{}}}', '{"other":{}}', '{"things":{},"things":{}}']:
            mapping.write_text(bad)
            with self.assertRaises(ValueError):
                Projection(config, mapping)

    def test_reload_error_recovery_and_no_writes(self):
        http = view.server(self.doc, self.bind.template, port=0, projection=self.bind)
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(http.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(http.shutdown)
        url = f'http://127.0.0.1:{http.server_port}/api/data'
        def read():
            with urlopen(url, timeout=3) as res:
                return json.load(res)
        self.assertEqual(read(), view.payload(self.doc, self.bind))
        self.doc.write_text(DOC.replace('绘画','unknown'))
        with self.assertRaises(HTTPError) as e:
            read()
        self.assertEqual(e.exception.code, 422)
        e.exception.close()
        self.doc.write_text(DOC.replace('绘画','摄影'))
        self.assertEqual(read()['tables']['items']['rows'][0]['medium'], 'photo')
        for method in ('POST','PATCH','DELETE','PUT'):
            with self.assertRaises(HTTPError) as e:
                urlopen(Request(url, method=method), timeout=3)
            self.assertEqual(e.exception.code, 405)
            e.exception.close()
        self.assertEqual(self.doc.read_text(), DOC.replace('绘画','摄影'))

    def test_cli_options_and_embedded_text(self):
        from contextlib import redirect_stderr
        from io import StringIO
        from mddb.cli import main
        out = self.root/'snapshot.html'
        self.doc.write_text(DOC.replace('春山', '</script><em>literal</em>'))
        args = ['render', str(self.doc), '--view', str(EXAMPLE), '--bind', 'zh', '-o', str(out)]
        self.assertEqual(main(args), 0)
        before = out.read_bytes()
        self.assertNotIn(b'</script><em>', before)
        self.assertIn(b'\\u003c/script', before)
        with redirect_stderr(StringIO()):
            self.assertEqual(main(['serve', str(self.doc), '--view', str(EXAMPLE), '--host', '0.0.0.0']), 1)
            self.assertEqual(main(['render', str(self.doc), '--bind', 'zh', '-o', str(out)]), 1)
            self.doc.write_text(DOC.replace('绘画', 'unknown'))
            self.assertEqual(main(args), 1)
        self.assertEqual(out.read_bytes(), before)

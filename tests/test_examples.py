import json
from pathlib import Path
import tempfile
import unittest
from mddb import sql,view
from mddb.namespace import Namespace
ROOT=Path(__file__).resolve().parents[1]
class Examples(unittest.TestCase):
    def test_EXAMPLE_01_project_join_and_render(self):
        file=ROOT/'examples/project-board/project.md'; source=file.read_text()
        names,rows=sql.query(source,file.name,'SELECT t.title,o.name FROM tasks t JOIN owners o ON t.owner_id=o.id WHERE t.status=\'BLOCKED\'')
        self.assertEqual(rows,[('API 限流问题定位','阿川')])
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/'project.html';view.export(file,file.with_name('index.html'),output)
            start,end=view.Placeholder(output.read_text()).matches[0]
            self.assertEqual(json.loads(output.read_text()[start:end]),Namespace(source,file.name).dump())
    def test_EXAMPLE_02_expense_types_totals(self):
        file=ROOT/'examples/expense-report/expenses.md';d=Namespace(file.read_text(),file.name).dump()
        rows=d['tables']['expenses']['rows']; self.assertEqual(sum(r['amount'] for r in rows),2525.5)
        self.assertEqual(sum(r['amount'] for r in rows if not r['reimbursed']),1397)
        self.assertTrue(all(type(r['reimbursed']) is bool for r in rows))
        self.assertEqual(d['objects']['budget']['limit'],5000)
        with tempfile.TemporaryDirectory() as folder:
            for name,source in [('project-board','project.md'),('expense-report','expenses.md'),('retrieval-lab','evaluation.md')]:
                output=Path(folder)/(name+'.html'); view.export(ROOT/'examples'/name/source,ROOT/'examples'/name/'index.html',output)
                html=output.read_text(); start,end=view.Placeholder(html).matches[0]
                self.assertTrue(json.loads(html[start:end])['namespace'])
                self.assertNotIn('<script src=',html);self.assertNotIn('<link rel="stylesheet"',html)

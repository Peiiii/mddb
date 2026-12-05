"""Conservative Markdown block projection; unsupported syntax stays read-only.

The ranges form a complete partition of the source. IDs only have meaning in
one Snapshot revision. All edits use those ranges, never reconstructed prose.
"""
from dataclasses import dataclass, field
import re
import uuid
from . import markdown

TASK = re.compile(r' {0,3}([-*+]) \[([ xX])\] (.*)')
LIST = re.compile(r' {0,3}([-*+]|\d+[.)]) +(.*)')
FENCE = re.compile(r' {0,3}(`{3,}|~{3,})(.*)')
HEADING = re.compile(r' {0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$')

@dataclass
class Block:
    kind: str
    start: int
    end: int
    raw: str
    editable: bool = False
    data: dict = field(default_factory=dict)
    table: object = None
    id: str = ''

    def dump(self):
        return {'id': self.id, 'kind': self.kind, 'raw': self.raw,
                'editable': self.editable, **self.data}

class BlockDocument:
    def __init__(self, text, filename='document.md'):
        self.text = text
        self.filename = filename
        self.blocks = []
        self.table_error = None
        try:
            tables = markdown.parse(text)
        except ValueError as error:
            tables = []
            self.table_error = str(error)
        by_start = {table.start: table for table in tables}
        rows = markdown.lines(text)
        if text.startswith('\ufeff'):
            self.add('bom', 0, 1)
            if rows:
                row = rows[0]
                rows[0] = markdown.Line(row.text[1:], 1, row.end, row.newline)
        i = 0
        while i < len(rows):
            row = rows[i]
            s = row.text
            start = row.start
            j = i + 1
            kind, editable, data, table = 'text', True, {}, None
            if not s.strip():
                kind, editable = 'blank', False
                while j < len(rows) and not rows[j].text.strip():
                    j += 1
            elif i == 0 and s == '---' and any(r.text == '---' for r in rows[1:]):
                kind, editable = 'frontmatter', False
                j = next(k + 1 for k in range(1, len(rows)) if rows[k].text == '---')
                data['reason'] = '文档属性保留为只读原文'
            elif start in by_start:
                kind, table = 'table', by_start[start]
                while j < len(rows) and rows[j].start < table.end:
                    j += 1
                data = {'name': table.name, 'pk': table.pk,
                        'columns': [{'name': c.name, 'type': c.kind, 'explicit': c.explicit} for c in table.columns],
                        'rows': table.rows}
            elif FENCE.match(s):
                kind, editable = 'code', False
                fence = FENCE.fullmatch(s)
                data['language'] = fence[2].strip()
                while j < len(rows):
                    if re.fullmatch(r' {0,3}' + re.escape(fence[1][0]) + '{' + str(len(fence[1])) + r',}\s*', rows[j].text):
                        j += 1
                        break
                    j += 1
                data['code'] = text[row.end:rows[j-1].start] if j > i+1 and re.fullmatch(r' {0,3}' + re.escape(fence[1][0]) + '{' + str(len(fence[1])) + r',}\s*', rows[j-1].text) else text[row.end:rows[j-1].end]
                data['closed'] = j > i+1 and bool(re.fullmatch(r' {0,3}' + re.escape(fence[1][0]) + '{' + str(len(fence[1])) + r',}\s*', rows[j-1].text))
                data['reason'] = '代码只读，不执行'
            elif s.startswith(('    ', '\t')):
                kind, editable = 'code', False
                while j < len(rows) and (rows[j].text.startswith(('    ', '\t')) or not rows[j].text.strip()):
                    j += 1
                data = {'language': '', 'code': text[start:rows[j-1].end], 'reason': '缩进代码只读'}
            elif re.fullmatch(r' {0,3}<!-- mddb:empty-list(?: kind=(list|tasks))? -->', s):
                kind, editable = ('tasks' if 'kind=tasks' in s else 'list'), True
                data = {'items': [], '_offsets': [], '_ranges': [], '_indent': 0}
            elif re.fullmatch(r' {0,3}<!-- mddb:block id=[a-f0-9]{32} -->', s):
                kind, editable = 'anchor', False
                data = {'value': re.search(r'id=([a-f0-9]{32})', s)[1]}
            elif s.lstrip().startswith('<!--'):
                kind, editable = 'comment', False
                if '-->' not in s:
                    while j < len(rows):
                        closed = '-->' in rows[j].text
                        j += 1
                        if closed:
                            break
                data['closed'] = '-->' in text[start:rows[j-1].end]
                data['reason'] = '注释与管理标记保留原文'
            elif s.lstrip().startswith(('<', '>', '![', '[^', '$$', '\\[')):
                kind, editable = 'unsupported', False
                while j < len(rows) and rows[j].text.strip():
                    j += 1
                data['reason'] = '此语法保留为只读原文'
            elif HEADING.fullmatch(s):
                match = HEADING.fullmatch(s)
                kind, data = 'heading', {'level': len(match[1]), 'text': match[2]}
            elif j < len(rows) and re.fullmatch(r' {0,3}(=+|-+)\s*', rows[j].text) and s.strip() and '|' not in s:
                kind, data = 'heading', {'level': 1 if rows[j].text.lstrip().startswith('=') else 2, 'text': s.strip()}
                j += 1
            elif LIST.fullmatch(s):
                base = len(s) - len(s.lstrip(' '))
                while j < len(rows) and (LIST.fullmatch(rows[j].text) or rows[j].text.startswith(' ' * (base + 2))):
                    j += 1
                items, ranges, offsets = [], [], []
                valid = True
                for line in rows[i:j]:
                    indent = len(line.text) - len(line.text.lstrip(' '))
                    item = LIST.fullmatch(line.text)
                    task = TASK.fullmatch(line.text)
                    if item and indent == base:
                        if ranges: ranges[-1][1] = line.start
                        items.append({'text': task[3] if task else item[2], 'body': '',
                                      'done': task[2].lower() == 'x' if task else None, 'marker': item[1]})
                        ranges.append([line.start, line.end])
                        offsets.append(line.start + task.start(2) if task else None)
                    elif items and indent >= base + 2 and item is None:
                        items[-1]['body'] += line.text[base+2:] + '\n'
                        ranges[-1][1] = line.end
                    else:
                        valid = False
                for item in items: item['body'] = item['body'].rstrip('\n')
                kind = 'tasks' if items and all(item['done'] is not None for item in items) else 'list'
                editable = valid
                data = {'items': items, '_offsets': offsets, '_ranges': ranges, '_indent': base}
                if not valid:
                    kind, data = 'unsupported', {'reason': '嵌套列表保留为只读原文'}
            elif re.fullmatch(r' {0,3}(?:(?:\*\s*){3,}|(?:-\s*){3,}|(?:_\s*){3,})', s):
                kind, editable = 'divider', False
            elif self.possible_table(rows, i):
                kind, editable = 'unsupported', False
                while j < len(rows) and rows[j].text.strip() and '|' in rows[j].text:
                    j += 1
                # A malformed table must not disable valid neighboring tables.
                prefix = rows[i-1].text + (rows[i-1].newline or '\n') if i and re.match(r' {0,3}<!--\s*mddb:table\b', rows[i-1].text) else ''
                try:
                    local = markdown.parse(prefix + text[start:rows[j-1].end])
                    if len(local) != 1:
                        raise ValueError('unrecognized table')
                    table = local[0]
                    table.start += start - len(prefix)
                    table.end += start - len(prefix)
                    if table.source != 'anchor':
                        headings = [b.data['text'] for b in self.blocks if b.kind == 'heading']
                        table.name = headings[-1] if headings else 'table'
                    used = {markdown.key(b.table.name) for b in self.blocks if b.table}
                    natural = table.name
                    suffix = 1
                    while markdown.key(table.name) in used:
                        table.name = natural + '_' + str(suffix)
                        suffix += 1
                    j = i + 1
                    while j < len(rows) and rows[j].start < table.end:
                        j += 1
                    kind, editable = 'table', True
                    data = {'name': table.name, 'pk': table.pk,
                            'columns': [{'name': c.name, 'type': c.kind, 'explicit': c.explicit} for c in table.columns],
                            'rows': table.rows}
                except ValueError as error:
                    table = None
                    data['reason'] = '表格无法安全编辑：' + str(error)
            else:
                while j < len(rows) and rows[j].text.strip() and not self.starts_block(rows, j, by_start):
                    j += 1
                content = text[start:rows[j-1].end]
                if '<' in content or '![' in content or re.search(r'\[[^\]]+\]:', content):
                    kind, editable, data = 'unsupported', False, {'reason': '含 HTML、图片或引用定义的段落保留原文'}
            block = self.add(kind, start, rows[j-1].end, editable, data, table)
            i = j
        for index, block in enumerate(self.blocks):
            if block.kind == 'anchor':
                target = index + 1
                if target < len(self.blocks) and self.blocks[target].kind == 'comment' and re.match(r' *<!--\s*mddb:(?:table|list)\b', self.blocks[target].raw):
                    target += 1
                if target < len(self.blocks) and self.blocks[target].kind in ('list', 'tasks', 'table'):
                    self.blocks[target].data['resource_id'] = block.data['value']
        assert ''.join(b.raw for b in self.blocks) == text

    @staticmethod
    def possible_table(rows, i):
        if i+1 >= len(rows) or '|' not in rows[i].text:
            return False
        cells = markdown.split(rows[i+1].text)
        return bool(cells) and all(re.fullmatch(r':?-+:?', cell) for cell in cells)

    def starts_block(self, rows, i, by_start):
        s = rows[i].text
        return (rows[i].start in by_start or HEADING.fullmatch(s) or FENCE.match(s)
                or LIST.fullmatch(s) or s.startswith(('    ', '\t'))
                or s.lstrip().startswith(('<', '>', '![', '$$'))
                or self.possible_table(rows, i)
                or i+1 < len(rows) and re.fullmatch(r' {0,3}(=+|-+)\s*', rows[i+1].text))

    def add(self, kind, start, end, editable=False, data=None, table=None):
        block = Block(kind, start, end, self.text[start:end], editable, data or {}, table, f'b{len(self.blocks)}')
        self.blocks.append(block)
        return block

    def dump(self):
        result=[]
        for block in self.blocks:
            data=block.dump()
            for key in list(data):
                if key.startswith('_'): data.pop(key)
            result.append(data)
        return {'filename': self.filename, 'blocks': result}

    def find(self, identifier):
        found = next((b for b in self.blocks if b.id == identifier), None)
        if found is None:
            raise ValueError('块已变化，请重新读取')
        return found

    def replace(self, block, replacement):
        return self.text[:block.start] + replacement + self.text[block.end:]

    def edit(self, identifier, content):
        block = self.find(identifier)
        if not block.editable:
            raise ValueError('此块为只读')
        if not isinstance(content, str) or '\0' in content or len(content) > 100000:
            raise ValueError('内容应为不含 NUL 的文本，最长 100000 字符')
        nl = '\r\n' if '\r\n' in block.raw else '\r' if '\r' in block.raw else '\n'
        content = content.replace('\r\n', '\n').replace('\r', '\n').replace('\n', nl)
        if block.raw.endswith(('\r', '\n')) and content and not content.endswith(('\r', '\n')):
            content += nl
        candidate = self.replace(block, content)
        BlockDocument(candidate, self.filename)
        return candidate

    def toggle(self, identifier, index, done):
        block = self.find(identifier)
        if not block.editable or block.kind not in ('tasks', 'list'):
            raise ValueError('此块不含可编辑待办')
        if type(index) is not int or not 0 <= index < len(block.data['items']) or type(done) is not bool:
            raise ValueError('无效待办项')
        offset = block.data['_offsets'][index]
        if offset is None:
            raise ValueError('此列表项不是待办')
        if block.data['items'][index]['done'] == done:
            return self.text
        return self.text[:offset] + ('x' if done else ' ') + self.text[offset+1:]

    def list_change(self, identifier, operation, index=None, title=None, body='', done=None):
        block = self.find(identifier)
        if not block.editable or block.kind not in ('list', 'tasks'):
            raise ValueError('不是可管理列表')
        items = block.data['items']
        if operation != 'item_add' and (type(index) is not int or not 0 <= index < len(items)):
            raise ValueError('条目已变化')
        nl = '\r\n' if '\r\n' in block.raw else '\r' if '\r' in block.raw else '\n'
        if operation == 'item_delete':
            if len(items) == 1:
                return self.replace(block, '<!-- mddb:empty-list kind=' + block.kind + ' -->' + (nl if block.raw.endswith(('\n', '\r')) else ''))
            start, end = block.data['_ranges'][index]
            return self.text[:start] + self.text[end:]
        if operation not in ('item_add', 'item_set'):
            raise ValueError('未知列表动作')
        if not isinstance(title, str) or not title.strip() or len(title) > 300 or re.search(r'[\r\n\0]', title):
            raise ValueError('标题为1–300字符，不能包含换行或NUL')
        if not isinstance(body, str) or len(body) > 20000 or '\0' in body or (done is not None and type(done) is not bool):
            raise ValueError('无效正文或待办状态')
        body = body.replace('\r\n', '\n').replace('\r', '\n').rstrip('\n')
        if any(LIST.fullmatch(line) for line in body.split('\n')):
            raise ValueError('条目正文暂不支持嵌套列表，请使用普通段落')
        if operation == 'item_set':
            start, end = block.data['_ranges'][index]
            marker = items[index]['marker']
            terminated = self.text[start:end].endswith(('\n', '\r'))
        else:
            start = end = block.end
            marker = items[-1]['marker'] if items else '-'
            if re.match(r'\d', marker): marker = str(int(re.match(r'\d+', marker)[0]) + 1) + marker[-1]
            terminated = block.raw.endswith(('\n', '\r'))
        if done is not None and re.match(r'\d', marker): marker = '-'
        indent = ' ' * block.data['_indent']
        replacement = indent + marker + ' ' + (('[x] ' if done else '[ ] ') if done is not None else '') + title.strip()
        if body: replacement += nl + nl.join(indent + '  ' + line for line in body.split('\n'))
        if terminated: replacement += nl
        if operation == 'item_add':
            if not items: start, end = block.start, block.end
            elif not terminated: replacement = nl + replacement
        candidate = self.text[:start] + replacement + self.text[end:]
        parsed = BlockDocument(candidate, self.filename).find(identifier)
        if parsed.kind not in ('list', 'tasks') or not parsed.editable:
            raise ValueError('条目内容改变了列表结构')
        target = parsed.data['items'][index if operation == 'item_set' else -1]
        if (target['text'],target['body'],target['done']) != (title.strip(),body,done):
            raise ValueError('标题或正文改变了列表结构，请调整内容')
        return candidate

    def register(self, identifiers=None):
        selected = [self.find(i) for i in identifiers] if identifiers is not None else [b for b in self.blocks if b.editable and b.kind in ('list', 'tasks', 'table')]
        edits, ids = [], []
        for block in selected:
            if block.kind not in ('list', 'tasks', 'table') or not block.editable:
                raise ValueError('只有可管理列表和表格可以开放资源地址')
            resource = block.data.get('resource_id') or uuid.uuid4().hex
            ids.append(resource)
            if not block.data.get('resource_id'):
                position = block.start
                previous = self.blocks[self.blocks.index(block)-1] if self.blocks.index(block) else None
                if previous and previous.kind == 'comment' and re.match(r' *<!--\s*mddb:(?:table|list)\b', previous.raw): position = previous.start
                nl = '\r\n' if '\r\n' in block.raw else '\r' if '\r' in block.raw else '\n'
                edits.append((position, '<!-- mddb:block id=' + resource + ' -->' + nl))
        candidate = self.text
        for position, addition in sorted(edits, reverse=True): candidate = candidate[:position] + addition + candidate[position:]
        return candidate, ids

    def table_change(self, identifier, operation, values=None, index=None, name=None):
        block = self.find(identifier)
        table = block.table
        if not table or not block.editable:
            raise ValueError('此块不是可编辑表格')
        columns = [c.name for c in table.columns]
        rows = [list(row) for row in table.rows]
        if operation in ('row_add', 'row_set'):
            if not isinstance(values, list) or len(values) != len(columns):
                raise ValueError('记录字段数量不匹配')
            if any(v is not None and type(v) not in (str, int, float, bool) for v in values):
                raise ValueError('单元格必须是标量')
            values = [None if v == '' else v for v in values]
            if operation == 'row_add':
                rows.append(values)
            else:
                if type(index) is not int or not 0 <= index < len(rows):
                    raise ValueError('记录已变化')
                rows[index] = values
        elif operation == 'row_delete':
            if type(index) is not int or not 0 <= index < len(rows):
                raise ValueError('记录已变化')
            rows.pop(index)
        elif operation == 'column_add':
            if not isinstance(name, str) or not name.strip() or len(name) > 80 or re.search(r'[\r\n|\\\0]', name):
                raise ValueError('字段名为1–80字符，不能包含管道、换行或反斜杠')
            name = name.strip()
            if markdown.key(name) in {markdown.key(c) for c in columns}:
                raise ValueError('字段名已存在')
            columns.append(name)
            for row in rows:
                row.append(None)
        else:
            raise ValueError('未知表格操作')
        replacement = table.render(columns, rows)
        candidate = self.replace(block, replacement)
        before = self.text[:block.start].splitlines()
        prefix = before[-1] + table.newline if before and re.match(r' {0,3}<!--\s*mddb:table\b', before[-1]) else ''
        markdown.parse(prefix + replacement)
        BlockDocument(candidate, self.filename)
        return candidate

    def append(self, kind):
        visible = [b for b in self.blocks if b.kind not in ('blank', 'bom')]
        if visible and visible[-1].data.get('closed') is False:
            raise ValueError('文档末尾的代码围栏或注释尚未闭合，请先在原编辑器中闭合后重读')
        nl = '\r\n' if '\r\n' in self.text else '\r' if '\r' in self.text else '\n'
        presets = {'text': '写下你的想法。', 'heading': '## 新章节', 'tasks': '<!-- mddb:empty-list kind=tasks -->',
                   'list': '<!-- mddb:empty-list kind=list -->', 'table': '| 名称 | 状态 |\n| --- | --- |\n| 新事项 | 待开始 |'}
        if kind not in presets:
            raise ValueError('不支持新增此块类型')
        addition = presets[kind].replace('\n', nl)
        if kind in ('list','tasks','table'):
            addition = '<!-- mddb:block id=' + uuid.uuid4().hex + ' -->' + nl + addition
        return self.text + ('' if not self.text or self.text.endswith(nl+nl) else nl if self.text.endswith(nl) else nl+nl) + addition + nl

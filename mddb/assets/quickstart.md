---
status: DRAFT
owner: Example team
---

# Project notebook

This paragraph stays readable and editable in any text editor.

<!-- mddb:section name=summary -->
Ship a small, verifiable first release.
<!-- /mddb:section -->

<!-- mddb:object name=goals format=json -->
```json
{"limits":{"target_ms":300},"release":"alpha"}
```

## Tasks

<!-- mddb:table name=tasks pk=id schema="id:int,title:text,status:text" -->
| id | title | status |
| --- | --- | --- |
| 1 | Test the CLI | TODO |
| 2 | Review the changes | TODO |

## Sign-off

<!-- mddb:list name=signoff -->
- [ ] Tests pass
- [ ] Review complete

Keep this final paragraph unchanged when updating a table or checklist.

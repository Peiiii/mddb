# Acceptance cases

1. Capture the original Markdown and existing view hashes. Work in an unused directory. Run `mddb views list "$VIEWS"` and `mddb views check "$FILE" --view "$DIR"` with the same binding as serve. Compare the reported row counts with the source.
2. Use synthetic files for destructive tests. Verify at least two non-identical sources. Include long strings and text such as <b>literal</b>, an empty category, and missing references where relevant. Verify visible content, not just HTTP 200. A missing required column must fail rather than display guessed data.
3. Serve on a free loopback port. Check the primary action and interaction, empty results, reload after a synthetic edit and recovery after an invalid source. No silent stale results. Test a desktop width and a narrow width such as 390 px. Check wrapping, horizontal overflow and keyboard access.
4. Render one snapshot to an unused local output. Open it without the live API and verify equivalent information. Check which fields appear in the payload. No private examples in shared code.
5. Recheck original hashes. Reopen or check the existing view. Report separately what passed mechanically, what was browser-tested, and what still needs real user judgment.

Minimal synthetic canonical source for an attention view:

```md
## items

| title | focus | action | goal |
| --- | --- | --- | --- |
| Visit studio | now | Confirm the address | G1 |
| Call courier | waiting | After pickup | |

## goals

| id | title | measure |
| --- | --- | --- |
| G1 | Inspect samples | Signed report |
```

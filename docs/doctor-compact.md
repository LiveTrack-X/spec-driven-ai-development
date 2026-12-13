# Read repeated Doctor findings compactly

Use a Protocol checkout with compact output support. Check
`python scripts/sdad.py doctor --help` in your checkout for `--compact-json`.
Use it when a person or agent needs to inspect many repeated findings.

```sh
python scripts/sdad.py doctor /path/to/project --strict --compact-json
```

Choose one output format. Keep `--json` for Inspector and existing report
consumers. Supplying both options produces a regular JSON invocation error.
Both modes run the same checks once, with the same version guard, severity
and exit rules. A completed diagnosis exits 1 for errors or strict warnings
and 0 otherwise. An incomplete diagnosis exits 2. Inspect
`report.diagnostic_error` before interpreting an empty list of groups.

## Reading the compact document

The CLI emits one JSON object on one line. Its `format` is
`sdad.doctor.compact.v1`. The `report` object holds every field of the
regular JSON report except `findings`. Its `schema_version` describes the
original Doctor report. The compact format has its own identifier.

Each entry of `finding_groups` holds one `finding` and a nonempty `lines`
list. Only consecutive findings with identical fields apart from `line`
share a group. For example, `"lines":[10,10,null,21]` records four
observations, including a duplicate location and one unknown location.
The summary counts observations. Paths, severity, evidence, messages and
remediation remain available in each group.

To reconstruct the original JSON object in Python, read the compact document
as `data` and expand each group in order.

```python
if data["format"] != "sdad.doctor.compact.v1":
    raise ValueError("Unsupported compact report")
report = dict(data["report"], findings=[
    dict(group["finding"], line=line)
    for group in data["finding_groups"]
    for line in group["lines"]
])
```

The compact representation preserves all observations and applies no
truncation. Reports with many distinct findings can still be large.
The underlying [Doctor limits](known-limitations.md#doctor-diagnostic-boundary)
still apply. A clean report establishes only the structural checks performed.

# Runbook: revenue by status

You run one command. It reads `orders.csv` from an input directory and writes
`summary.json` into an output directory.

## Normal run

```sh
bash run.sh /srv/orders/in /srv/orders/out
```

The export lands in `/srv/orders/in` and the summary goes to `/srv/orders/out`.
Change both paths if yours are somewhere else; nothing else in the command
changes.

Safe to run twice: it overwrites `summary.json` rather than appending, so a
re-run after a failure gives the same numbers, not double.

## When it fails

It exits non-zero and prints one line. The three you will see:

- `orders.csv: file is missing` - the input directory is wrong or the export did
  not land.
- `orders.csv: amount_paise is missing` - the export was truncated or a column
  was dropped upstream. The row number follows in brackets. Ask for the file
  again; do not edit it.
- `orders.csv: a value is not a number` - the same, with a value that arrived
  as text.

Nothing else should appear. If you see a Python traceback, that is a bug in the
pipeline and not a data problem: send the traceback and the input file.

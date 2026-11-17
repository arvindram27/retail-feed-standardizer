# Business basics

This project is about turning messy retail sales files into one dependable table.
It is written for someone who has never worked with retail data.
Technical terms are explained after the business idea.

## What retail sales data is

A retailer sells products in shops and online.
Every sale produces records that say what was sold, where, when, in what quantity and for how much.

Examples of a single sale line:
- A shop sells 2 units of one product for 100.00 on 30 October 2026.
- An online order contains 3 units of one product for 900.00 on 31 October 2026.

A data team collects these sale lines so analysts can answer questions like:
- How much did we sell this week?
- Which products moved?
- Do the totals we report match the files we received?

## Why feeds differ

Different systems describe the same sale in different ways.
One system calls the receipt line id `receipt_line_id`, another calls it `order_line_id`.
One writes dates as `2026-10-30`, another writes a full timestamp in UTC.
One sends comma separated CSV, another sends one JSON object per line.
One sends amounts in whole currency units, another may send minor units such as paise.

The project does not ask every source to change.
It reads each source with a mapping config and writes all of them into one standard shape.
A new feed in a supported format (CSV or JSON lines) is meant to be a new config. That is untested. A new file format needs code.

## The standard table

The standard table holds one row per source record, not one row per product per day.
Two genuine orders for the same product on the same day stay as two rows.
Collapsing them would hide real sales and would break the promise that every input row is accounted for.
Daily totals are not built in G2. When added, they belong in a downstream view, not in ingestion.

## Quarantine

A quarantine is a holding area for rows that fail a rule.
The row is not deleted and it is not silently fixed.
It is kept with a reason code so someone can explain what happened.

Example: a row says units are `two` instead of `2`.
That row cannot be turned into a number, so it is quarantined as BAD_TYPE.
Nothing is guessed and nothing is set to null.

Quarantine matters because bad rows that vanish make totals impossible to explain.
With quarantine, every row is either in the standard table or in quarantine with a reason.

## Ledger and control record

A ledger is a record of what was received and what was done with it.
In this project each file gets a control record.
It records the file name, who sent it, the mapping version, the file fingerprint, the run id, the status, and the counts:
rows in, rows loaded, rows quarantined, blank lines, and value totals per currency.

Example control line in plain words:
"File feed_a_store_pos_2026-10-30.csv arrived. 14 data rows. 4 loaded. 10 quarantined. One blank line.
INR value in 1050.50, loaded 575.50, quarantined 475.00. Status COMPLETED."

## Reconciliation

Reconciliation means checking that the numbers add up.
Two checks are used here.

1. Row check: rows in equals rows loaded plus rows quarantined.
2. Value check: for each currency, the parseable value in equals the value loaded plus the parseable value quarantined.

Example from the fixture: 4 loaded plus 10 quarantined equals 14 rows in.
If a check fails, the run stops and says which check failed.
It does not adjust numbers to make them look right.

## Idempotent

Idempotent means running the same completed input twice does not change the result.
Sending the same file again should not double the sales.

Example: a file with 4 loaded rows is completed.
The same bytes arrive again with the same source and the same mapping version.
The job skips the file, writes a SKIPPED_REPLAY control record, and leaves row counts and totals unchanged.

G2 does not implement replay. A completed file is not yet skipped. Replay and the SKIPPED_REPLAY control row are planned for G3.

This is why the control record stores the file fingerprint and the mapping version.
Identity of a file is not just its name.

## What the project does not claim

- The data is synthetic and tiny. It is not a production system.
- There is no crash recovery. A run that fails after the STARTED row and before the COMPLETED row is written can leave a STARTED row with no COMPLETED row, and partial table writes. Detection of that state is planned for G3.
- There are no corrections, refunds or currency conversion.
- Order independence is narrow: only files with non-overlapping record ids behave the same in either order.

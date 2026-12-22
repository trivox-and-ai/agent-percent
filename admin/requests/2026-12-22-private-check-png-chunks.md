---
title: May the privacy check read only a PNG's text chunks, not every printable run of its bytes?
status: open
kind: rule-loosening
raised_by: the supervisor (`runs/AP-60/retro.md`, proposal 3)
blocks:
created: 2026-12-22
answered:
---

## What is needed

Say yes or no: may `tools/check_private.py` scan a PNG file by its text chunks (`tEXt`, `iTXt`, `zTXt` after
decompression) and its `eXIf` chunk, instead of every run of printable bytes in the whole file?

## Why

AP-60 commits screenshots. The check read an `@` inside the compressed pixel data of one of them as part of an email
address and refused it. The builder recompressed the image, with the same pixels, until the scan passed. That is noise,
and it invites working around the guard. A PNG carries text only in those chunks, so scanning them would read everything
a PNG can say in words.

It is a loosening in one sense: bytes outside those chunks would no longer be scanned, so text hidden in pixel data, which
no viewer shows as text, would not be read. A screenshot that shows private text in its pixels is not caught today either;
only a person or the compliance agent reading the picture catches that.

## Cost

No money. One answer.

## Cheapest alternative

If the answer is no, the check stays as it is, and a refused screenshot is recompressed or taken again, as in AP-60.

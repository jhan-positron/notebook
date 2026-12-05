**Purpose**

This file defines the record that the ingest tools of tron (the inference program under test) use to describe the shape of one softmax-attention operation (the step of a transformer model that combines the tokens with weights from the softmax function). It also holds the check that a list of these records must pass before the export writes the list into `metadata.json` (the model description file that tron's ingest pipeline reads) [Ref1].

**What it provides**

The file is a library. It has no entry point, and loading it runs nothing. Other files import two names from it.

- `SoftmaxAttentionGeometry` is the record for one shape. It is a dictionary with exactly three integer fields:
  - `query_heads`: the number of heads on the query side. An attention operation is split into parallel parts called heads. The query side is the token that looks up the other tokens.
  - `kv_heads`: the number of heads on the key/value side, which is the stored data of the tokens that are looked up.
  - `head_size`: the number of vector elements in one head.

- `normalize_softmax_attention_geometries(geometries)` takes a list of these records (the candidate shapes of one model) and returns a checked copy. The copy holds each distinct shape once, in the original order, with only the three fields and with every value as a plain integer.

  It stops with a `ValueError` (Python's error for a bad value) in these cases:
  - The list is empty.
  - A record lacks one of the three fields.
  - A value is not an integer. `True`, `False` and every decimal number (`256.5`, and also `256.0`) are refused. An object that can act as an integer, for example a NumPy integer, is accepted.
  - A value is zero or negative.
  - `query_heads` is not a whole multiple of `kv_heads`. The rule exists because several query heads may share one key/value head (grouped-query attention).

**References**

- [Ref1] `/home/jhan/workspace/tron/ingest/runtime/tron_ingest_tools/export.py`: lines 699-702 put the checked list into the `config` part of the metadata, lines 789-792 run the check before the output folder is created, and lines 813-814 write `metadata.json`.

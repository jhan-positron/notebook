## Purpose

This file defines the "geometry" of a softmax-attention operation, and one function that checks and cleans a list of geometries. Softmax attention is the step of a language model where each token (word piece) gives a weight to every other token, and a geometry is the three size numbers of that step. The model export code of tron (the inference program under test) calls the function before it writes the list into the `metadata.json` file of an exported model [Ref1].

## What it provides

The file is a library. It has no entry point, so nothing runs when the file is loaded. Other files import these two names:

- **`SoftmaxAttentionGeometry`** is a dictionary type (a table of named values) that holds one geometry in three whole-number fields:
  - `query_heads`: the number of query heads (attention runs as several parallel parts, called heads)
  - `kv_heads`: the number of key/value heads, which several query heads can share
  - `head_size`: the number of values in the vector of one head

  It only describes the data for type-checking tools, and Python does not enforce it while the program runs.

- **`normalize_softmax_attention_geometries(geometries)`** takes a list of geometries and returns a new list, in the original order, where every value is a plain Python integer and every repeated geometry appears once. The input list is not changed. The function stops with an error (`ValueError`) at the first of these problems:
  - the list is empty
  - a geometry lacks one of the three fields
  - a value is not a whole number (`256.5` is rejected, and so are `True` and `False`)
  - a value is zero or negative
  - `query_heads` is not a multiple of `kv_heads` (each key/value head must serve the same number of query heads)

## References

- [Ref1] `/home/jhan/workspace/tron/ingest/runtime/tron_ingest_tools/export.py`, lines 699-702 and 789-792: the two calls of the function.

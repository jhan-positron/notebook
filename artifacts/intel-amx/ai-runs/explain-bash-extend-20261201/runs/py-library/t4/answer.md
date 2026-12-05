**Purpose**

`attention_geometry.py` is a library file of the tron ingest tools (the Python code that helps to turn a PyTorch model into a plugin for tron, the inference program) [Ref1]. It defines a record of three integers that gives the size of one softmax-attention operation, and a function that checks a list of such records.

Softmax attention is the step of a transformer model that computes, for each token, how much every other token contributes. The file has no entry point. Other files import it.

**What it provides**

- `SoftmaxAttentionGeometry`: a dictionary type (a set of named values) with exactly three integer fields [Ref2]. Python does not check these types when the program runs, and the function below does that check.
  - `query_heads`: the number of query heads. A head is one of the parallel computations inside an attention operation, and the query side belongs to the token that reads.
  - `kv_heads`: the number of key/value heads. The key/value side belongs to the tokens that are read.
  - `head_size`: the number of values in the vector of one head.

- `normalize_softmax_attention_geometries(geometries)`: takes a list of such dictionaries and returns a new list of new dictionaries [Ref3]. In the result, every value is a built-in Python integer, and an entry that repeats an earlier one is dropped. The function stops with a `ValueError` (Python's error for a bad value) at the first of these problems:
  - The list is empty.
  - An entry lacks one of the three fields.
  - A value is not an integer. `True`, `False` and every float, 256.0 included, count as "not an integer". An integer-like object, for example a NumPy integer, is accepted and converted.
  - A value is zero or negative.
  - `query_heads` is not a whole multiple of `kv_heads`. In grouped-query attention, several query heads share one key/value head, and each key/value head must serve the same number of query heads.

  The export code calls this function before it writes the list into the model's `metadata.json` file, under the key `softmax_attention_geometries` [Ref4].

**References**

- [Ref1] `/home/jhan/workspace/tron/ingest/README.md:3` (what the ingest pipeline does)
- [Ref2] `/home/jhan/workspace/tron/ingest/runtime/tron_ingest_tools/attention_geometry.py:7-12`
- [Ref3] `/home/jhan/workspace/tron/ingest/runtime/tron_ingest_tools/attention_geometry.py:15-76`
- [Ref4] `/home/jhan/workspace/tron/ingest/runtime/tron_ingest_tools/export.py:699-702` and `:789-792`

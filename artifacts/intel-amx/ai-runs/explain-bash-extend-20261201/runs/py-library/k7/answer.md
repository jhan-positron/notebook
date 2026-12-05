## Purpose

`attention_geometry.py` is a small Python library file in `tron_ingest_tools`, the package that exports a traced PyTorch model to the folder that the ingest pipeline of tron (the inference program) reads. It defines a record for the sizes of one attention operation, and one function that checks a list of such records and removes duplicates [Ref1].

The file runs nothing by itself. Other files import it and call the function.

Words used here:

- **Softmax attention**: the attention step of a transformer model. It splits its work into parallel parts named heads.
- **Geometry**: three whole numbers that give the sizes of one attention operation. The file stores them as a dictionary named `SoftmaxAttentionGeometry`:
  - `query_heads`: the number of query heads.
  - `kv_heads`: the number of key/value heads.
  - `head_size`: the number of elements in the vector of one head.

Example: `{"query_heads": 8, "kv_heads": 1, "head_size": 512}`.

## Main flow

The file has no top-level execution path. So this section walks its one function, `normalize_softmax_attention_geometries`, in the order it runs. The function takes a list of geometries and returns a new, cleaned list.

1. Stop with an error if the list is empty.
2. For each geometry, read the three fields. Stop with an error that names the field if one is missing.
3. Convert each of the three values to a plain Python integer. Stop with an error if a value is not an exact integer. This rejects text and every floating-point number, even `256.0`. It also rejects `True` and `False`, which Python would otherwise count as 1 and 0.
4. Stop with an error if any of the three numbers is zero or negative.
5. Stop with an error if `query_heads` is not a whole multiple of `kv_heads`.
6. Skip the geometry if the same three numbers were already accepted. Otherwise add a fresh copy to the output list.
7. Return the output list. It keeps the order of first appearance. The input list is not changed.

Every error is a `ValueError` (Python's standard error for a bad argument value). Its message states the bad field or the bad values. The function returns no partial result.

Who calls it:

- `export.py` calls the function in two places [Ref2].
- `build_ingest_metadata` stores the cleaned list in `metadata.json` under `config.softmax_attention_geometries`. A model can hold attention operations of different sizes, and this list records each distinct one.
- `export_to_ingest_directory` calls the function before it creates the output folder. So a bad geometry leaves no folder behind [Ref3].
- When the caller passes no geometry list, the function is not called, and the key is left out of `metadata.json` [Ref3].

## References

- [Ref1] `/home/jhan/workspace/tron/ingest/runtime/tron_ingest_tools/attention_geometry.py`, lines 7-12 (the record) and lines 15-76 (the function).
- [Ref2] `/home/jhan/workspace/tron/ingest/runtime/tron_ingest_tools/export.py`, lines 511-512 (purpose of the list), lines 699-702 and 789-792 (the two calls).
- [Ref3] `/home/jhan/workspace/tron/ingest/runtime/tests/test_attention_mask_metadata.py`, lines 110-117 (key left out by default) and lines 197-213 (no folder after a bad geometry).

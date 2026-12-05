**Purpose**

`safetensors_info.py` prints a table of the tensors (named arrays of numbers) in a safetensors file (a file format that stores model weights). For each tensor it shows the number type, the shape (the size of each dimension), and how many layers have a tensor of that name. It reads and prints only, and writes no file.

Usage: `safetensors_info.py [--tensor NAME] <file-or-folder>...`

**Main flow**

1. **Read the command line.** The script takes one or more paths and an optional `--tensor NAME`. With no path, it prints a usage line and exits with status 1 [Ref1].

2. **Process each path in turn.** If a path raises an error, the script prints the error message and continues with the next path. The exit status stays 0 in that case [Ref2].

3. **Collect the type and shape of every tensor** [Ref3]. The handling depends on the path:
   - A folder: the script opens the index file `model.safetensors.index.json` in that folder.
   - A `.json` index file: the script reads its `weight_map` entry, which names the shard that holds each tensor. A shard is one file of a model that is split over several files. The script then reads every shard named there, once each.
   - A `.safetensors` file: the script records the number type and shape of each tensor.
   - Any other file ending: the script raises the error "Unknown file extension".

4. **Print one tensor's values, if asked.** When a tensor's name equals the `--tensor` value, the script prints all its values as a nested list. This output appears before the table [Ref4].

5. **Merge the rows of repeated layers** [Ref5]. The script replaces every number between two dots in a tensor name with `*`. For example, `layers.0.wq` and `layers.1.wq` both become `layers.*.wq`. It counts how many names merge into each row.

6. **Print the table**, sorted by name, with the columns Dtype, Shape, Count and Key [Ref6]. An illustrative row, not from a real file:

```
Dtype           Shape Count Key
 BF16    (4096, 4096)    32 model.layers.*.attn.wq.weight
```

**One defect, found by reading the code (the file was not run)**

- When two merged tensors differ in type or shape, the merge step prints "Warning: heterogeneous shapes" and returns one value [Ref7].
- The caller expects two values (the table and the counts) [Ref8].
- So Python raises an error on that line or the next one, and step 2 prints the error message. No table is printed for that path.

**References**

- [Ref1] `/home/jhan/workspace/tron/bin/safetensors_info.py:63` to line 70
- [Ref2] `/home/jhan/workspace/tron/bin/safetensors_info.py:72` to line 77
- [Ref3] `/home/jhan/workspace/tron/bin/safetensors_info.py:17` to line 37
- [Ref4] `/home/jhan/workspace/tron/bin/safetensors_info.py:33`
- [Ref5] `/home/jhan/workspace/tron/bin/safetensors_info.py:40` to line 51
- [Ref6] `/home/jhan/workspace/tron/bin/safetensors_info.py:57` to line 60
- [Ref7] `/home/jhan/workspace/tron/bin/safetensors_info.py:48` to line 50
- [Ref8] `/home/jhan/workspace/tron/bin/safetensors_info.py:56`
**Short version:** This header defines how the proxy scheduler of tron (the inference program under test) receives output tokens (word-piece IDs of type `token_t`) from a producer. It defines two callback types, one working producer that replays a fixed token list, one placeholder producer that always throws, and a one-line driver function. I read only this file, so I did not check who calls it.

```
run_source(src, sink)  -->  src(sink)  -->  sink(token) per token
                                            returns false = stop
```

**What it declares** (all in namespace `tron::proxy`, all `inline`, so the header has no .cpp file):

- **`token_sink`** is a callback that takes one token and returns a `bool`. A return value of `false` tells the producer to stop, which is how a stream is cancelled [Ref1].
- **`token_source`** is a callback that takes a sink and pushes tokens into it until it has no more tokens or the sink returns `false` [Ref2].
  - The contract is synchronous. The source must finish every sink call before it returns.
  - The source must not keep a reference to the sink after it returns.
- **`make_scripted_source(tokens)`** builds a source that replays a fixed vector of tokens in order. It stops early when the sink returns `false` [Ref3]. The comment calls it the basis for "golden-token replay", which I read as replaying a recorded token sequence in a test.
- **`make_engine_source(url)`** is a placeholder for a future source that streams tokens from an external engine. It is not implemented in v0. It ignores its argument and always throws `std::runtime_error`, and it is marked `[[noreturn]]` [Ref4].
- **`run_source(src, sink)`** calls `src(sink)` and does nothing else. The comment gives the reason: the scheduler calls one named function and never branches on the kind of source [Ref5].

**Design intent:** the scheduler depends only on the `token_source` type. A new kind of producer can be added later without a change to `run_source` or to the scheduler [Ref4].

**References**

- [Ref1] `/home/jhan/workspace/tron/h/tron/scheduler/token_source.hpp:13-14`
- [Ref2] `/home/jhan/workspace/tron/h/tron/scheduler/token_source.hpp:16-19`
- [Ref3] `/home/jhan/workspace/tron/h/tron/scheduler/token_source.hpp:21-28`
- [Ref4] `/home/jhan/workspace/tron/h/tron/scheduler/token_source.hpp:30-36`
- [Ref5] `/home/jhan/workspace/tron/h/tron/scheduler/token_source.hpp:38-42`
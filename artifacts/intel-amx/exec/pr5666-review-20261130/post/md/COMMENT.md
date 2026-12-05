Correct. We do not know yet why the place of the array changes the speed.

What is measured:

- One binary gives both speeds. So the instructions are equal, and only data addresses differ.
- `s_pages` at offset 512 against 2304 costs 4.60 us (microseconds) per layer, with a 97.5 % interval of 3.55 to 5.65 us. The place of `dot_q` does not count.

One lead, from stored samples of the base build. It decides nothing yet:

- At a slow offset, 8.1 % and 8.9 % of the sampled reads of key vectors miss the first-level cache (two machines). At a fast offset it is 4.4 % and 4.3 %.
- The extra misses are served from memory or from the L3 cache. So these lines were not fetched in time. This fits a hardware prefetcher that follows the key vectors less well at the slow offsets. What links that to the array is not known.

A plan for the investigation is written. It has three parts: counters in rinzler (the production server) at a slow and at a fast offset, a stand-alone test program of the loop that separates the candidate causes, and one test build that confirms the result in tron. It needs runs on the AMD test machine. The result goes into the description.

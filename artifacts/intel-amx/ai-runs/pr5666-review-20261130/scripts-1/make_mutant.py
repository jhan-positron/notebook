#!/usr/bin/env python3
"""pr5666-review-20261130: write one mutant of h/tron/models/self_attention.hpp.

Words: tron = the inference program under test. Mutant = a copy of the source with one planted defect. A test is
good when it fails on the mutant. s_pages and dot_q = the two work arrays of the dotter loop of the attention
kernel (apply_page_tok). page_placed = the wrapper that gives a local a constant offset inside a memory page.

Usage: make_mutant.py <name> <source header> <output header>
The script stops with exit code 2 when the text of a mutant is not found exactly once in the source. So a mutant
can never be a silent copy of the source.

Mutants:
  none     no change (the control: the test must pass)
  s_plain  s_pages is a plain local again (the declaration of the base commit)
  q_plain  dot_q is a plain local again (the declaration of the base commit)
  both     both arrays are plain locals again, and the offset constant is gone (the kernel of the base commit)
  noalign  page_placed loses its alignment to a memory page
  nolead   page_placed loses the unused bytes in front of its value
  noentry  the table has no entry for the Muse Glimmer kernel (its entry names kv_mul 8)
"""
import sys

S_PLACED = """      page_placed<tensor<operation_kv_mul, page::page_size>, array_offset> s_placed;
      auto& s_pages = s_placed.value;
"""
S_PLAIN = """      tensor<operation_kv_mul, page::page_size> s_pages;
"""
Q_PLACED = """        using dot_q_t =
            std::array<dotter<scalar_t, operation_head_size>, operation_kv_mul>;
        page_placed<dot_q_t, array_offset> dot_q_placed{[&] {
          return [&]<size_t... I>(std::index_sequence<I...>) {
            return std::array{
                dotter<scalar_t, operation_head_size>(slice<operation_head_size>()(
                    q, (kv_head * operation_kv_mul + I) * operation_head_size))...};
          }(std::make_index_sequence<operation_kv_mul>{});
        }};
        dot_q_t& dot_q = dot_q_placed.value;
"""
Q_PLAIN = """        std::array<dotter<scalar_t, operation_head_size>, operation_kv_mul> dot_q =
            [&]<size_t... I>(std::index_sequence<I...>) {
              return std::array{
                  dotter<scalar_t, operation_head_size>(slice<operation_head_size>()(
                      q, (kv_head * operation_kv_mul + I) * operation_head_size))...};
            }(std::make_index_sequence<operation_kv_mul>{});
"""
OFFSET_CONSTANT = """      constexpr size_t array_offset =
          work_array_offset<typename btensor_t<operation_head_size>::element>(
              operation_kv_mul, operation_head_size);
"""
ALIGNED = "struct alignas(MEMORY_PAGE_BYTES_4096) page_placed {"
NOT_ALIGNED = "struct page_placed {"
LEAD = "  std::byte lead[offset];\n"
ENTRY = "{.kv_mul = 16, .head_size = 128, .offset = 2304},"
OTHER_ENTRY = "{.kv_mul = 8, .head_size = 128, .offset = 2304},"

MUTANTS = {
    "none": [],
    "s_plain": [(S_PLACED, S_PLAIN)],
    "q_plain": [(Q_PLACED, Q_PLAIN)],
    "both": [(S_PLACED, S_PLAIN), (Q_PLACED, Q_PLAIN), (OFFSET_CONSTANT, "")],
    "noalign": [(ALIGNED, NOT_ALIGNED)],
    "nolead": [(LEAD, "")],
    "noentry": [(ENTRY, OTHER_ENTRY)],
}


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in MUTANTS:
        print(__doc__)
        return 2
    name, source, output = sys.argv[1:]
    text = open(source).read()
    for old, new in MUTANTS[name]:
        if text.count(old) != 1:
            print("mutant %s: the text below occurs %d times in %s (need 1)\n%s" % (name, text.count(old), source, old))
            return 2
        text = text.replace(old, new)
    open(output, "w").write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

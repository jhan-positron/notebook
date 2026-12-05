"""Texts of the report page of jhan's five-item prompt of 2026-12-03 (the prose of gen_report.py).

Rules of this file:
- No measured number is typed here. A text names a number as {name}; gen_report.build_numbers declares the names
  and reads the values from the stored read-outs. A name that is not declared stops the generator.
- A number whose read-out does not exist yet prints as "pending".
- A heading that states a result is chosen from the state of its read-out (pending, complete), so a later run of the
  generator changes the heading without an edit here.
- Offsets of settings (512, 2,304) and names of files are part of the definitions. They are not measurements.
"""
import re

TITLE = "Intel AMD Follow-up Tests"
H1 = "Intel against AMD: answers to the five follow-up items of 2026-12-03"

# The first words of the first block of every item of the prompt (the items are cut at these marks).
MARKS = [("item1", "As of exec/results"), ("item2", "the test behind this finding is exploring"), ("item3", "Not tested. AMX"),
         ("item4", "If not done yet, we need to run perf"), ("item5", "A hello-world experiment"), ("closing", "When report result")]
# Long quotes of the old page inside a subtitle are shortened by [...] between these parts.
KEEP1 = [("The narrowest supported finding:", "finding:"), ("a prefetch request in software", "software"), ("takes the layer time loss", "less).")]
KEEP3 = [("Not tested. AMX", "AMX"), ("is off in every Intel run", "run"), ("The production runs have AMX on.", "on.")]

WORDS = [
    ("tron, rinzler, build", "tron is the inference program under test. rinzler is its production server. A build is a compiled tron program."),
    ("AMD CPU, Intel CPU", "AMD EPYC 9654 (machines andoria-07, andoria-11, andoria-b1a3) and Intel Xeon 6962P (machine delphi-3b35)."),
    ("AMX, AMX on, AMX off", "AMX is an instruction set of the Intel CPU for matrix work. tron uses it (on) or not (off, set with TRON_AMX_DISABLE)."),
    ("kv block, K row, V row", "A kv block holds the stored keys and values of 64 tokens in 32 KiB. A K row is the key of one token (256 bytes). "
                               "A V row is its value (256 bytes). The design note and some lines of this page call a kv block a KV page or a page, and a "
                               "visit of one a page visit."),
    ("key token", "One stored token whose K row the attention kernel reads in a visit. A full kv block has 64 of them."),
    ("kernel", "The function that handles one kv block: a row loop (16 dot products for each K row), then the softmax step, then the V sums."),
    ("layer time, decode rate", "Layer time: the time of one attention layer in one decode step, in us (microseconds). Decode rate: generated tokens "
                                "for each second and user."),
    ("S, Q, W", "Small work arrays of each worker thread, 4,096 bytes each. S is the score array (s_pages in tron). Q holds the query copies (dot_q). "
                "W exists in the test program only: it receives the exp results of the softmax step when they are not written in place into S."),
    ("offset", "The start address of an array modulo 4,096 bytes. tron on the AMD CPU is slow at offset 512 and fast at 2,304 and 3,968."),
    ("prefetch request, the fix", "A prefetch request is an instruction that asks the CPU to load data ahead. The fix adds 4 requests for each key token, "
                                  "for the K row 8 tokens ahead. It is a proposal and is not merged."),
    ("base build, fix build, probe build, nightly build", "tron main without and with the fix; a test build whose array offsets and prefetch request are set "
                                                          "by environment variables; the build of the nightly test."),
    ("pair, round, interval, yardstick", "A pair is one run of each of two builds or of two placements of one build, back to back. A round is one run of each setting of the probe build. "
                                         "The interval is the 97.5 % interval of the mean difference. The yardstick is the size of a loss that counts."),
    ("case, comparison", "A case is AMX on or off with 4 or 16 users ({p9_fq_cases} cases). Each case gives 2 comparisons: one of the layer time and one of the "
                         "decode rate."),
    ("no loss of the size that counts, no difference of the size that counts, undecided",
     "The words of the read-out rule for the tron runs. No loss: the whole interval of the difference stays on the good side of the yardstick ({t_layer} of the layer "
     "time, {t_rate} of the decode rate). No difference: the same rule for two offsets of one build, with the whole interval inside the yardstick on both sides. "
     "Undecided: the interval reaches across the yardstick. Every run is complete in all three cases. (The record writes \"no loss of the yardstick size\", \"same\" "
     "and \"open\" for these words.)"),
    ("offset effect", "A difference of tron's layer time between two offsets of its work arrays."),
    ("users", "Requests that run at the same time (4 or 16), each with a prompt of 2,048 tokens and 1,024 generated tokens."),
    ("first-level, second-level, third-level cache", "The three data caches of a core, from the smallest and fastest to the largest."),
    ("TLB, page walk", "The TLB is the table of the CPU that translates addresses. It has two levels. A page walk is the search in the page tables "
                       "after a miss of both levels."),
    ("IBS, sample", "IBS is the sampling of AMD CPUs: the CPU picks one operation in a fixed count and reports its cache result, TLB result and waits."),
    ("kvhello, visit, level", "kvhello is the test program of item 5, in C. A visit is the work on one kv block. The Short version calls a kv block "
                              "\"a data block\". The levels 0 to 3 add steps: level 0 "
                              "is one sum for each row, level 3 has the row loop, the softmax step and the V sums."),
    ("long C program", "kvhello ({p9_hello_lines} lines), the program before the short forms. The AMD capture ran it at level {p9_cap_level}, with the memory read "
                       "test membw as its reading threads. The Intel capture ran it at level 4 and at level 3 with no load threads on other cores."),
    ("kvmini", "The short form of kvhello: one C file. It runs the visit of level 3 with W at two offsets, in the order slow, fast, fast, slow for 30 rounds, "
               "and prints the difference of the visit time."),
    ("V sums, scratch row", "The V sums are 8 running sums of 16 numbers each for one query row, built from the V rows. The scratch row is the small array that "
                            "receives them."),
    ("scan, setting, slow setting", "A scan is a row of steps over many settings of one array: 64 offsets in the scans of the short programs, {sc_amd_R_n} offsets "
                                    "of W in the scans under load, {q_places_n} places of the query row source in Figure 2. The rule for the scans of the short "
                                    "programs, fixed before the runs: a setting is slow when its whole 97.5 % interval lies above +1.0 % of the median visit time."),
    ("far walk", "The next visit goes to a kv block that lies 211 blocks away, so the data of a visit come from memory."),
    ("cache group, loaded cache group", "A cache group is 8 neighbouring cores of the AMD CPU that share one third-level cache of 32 MiB. A socket of andoria-07 has 12. "
                                        "A loaded cache group is a cache group with 2 lab threads and 4 load threads of any kind."),
    ("lab thread, reading thread", "A lab thread is a thread of the C program that repeats tron's attention visit. A reading thread is a thread of the same C program (or of "
                                   "the memory read test membw) that reads 48 MiB of its own memory again and again. It makes memory traffic and nothing else."),
    ("memory path", "The way from the cores to the memory modules that all cores of a socket share."),
    ("slow place, fast place", "The place of the moved work array where the visit is slow or fast. In the C program: the softmax array W at offset {ld_slow_w} "
                               "and at offset {ld_fast_w}. In finding 2 and in the capture under the copy load: W at 2,560 and at 1,088, unless the text names another place. In tron (the "
                               "captures and item 3): its work arrays at offset {p9_kc_slow_off} and at offset "
                               "{p9_kc_fast_off}, also written slow offset and fast offset."),
    ("first form of the program", "The C program with lab threads and reading threads before a reviewer's change: its thread records share cache lines "
                                  "(kvmini4_load.c). The form that part 1 shows gives every thread record two cache lines of its own (kvmini4_load2.c)."),
    ("us, GB/s", "us: microseconds. GB/s: gigabytes for each second that a thread reads from memory."),
    ("block", "16 rows of the row loop. A visit has 4 blocks."),
    ("1 GiB pages, 4 KiB pages", "Two page sizes of the memory. A larger page needs fewer entries of the TLB."),
    ("hardware prefetcher, stride, stream", "A part of the CPU that loads data ahead without a request of the program. The AMD core has several. The L1 stride "
                                            "prefetcher follows the constant distance between the accesses of one instruction. The L1 stream prefetcher follows "
                                            "accesses to lines in sequence."),
    ("MSR", "A model-specific register of the CPU. Only the Linux kernel can write it, so a change needs root."),
    ("kvmini4", "kvmini4 is the short form of kvhello at level 4: one C file. It runs W at two offsets in the order slow, fast, fast, slow and prints the "
                "difference of the visit time."),
    ("lab copy", "A copy of a C test program that changes one thing or adds one switch for one test: kvmini4_load3.c, kvmini4_load4.c, kvmini4_load5.c and "
                 "kvmini4_load6.c for the program with lab threads, and the variants of the short programs kvmini and kvmini4. Part 2 also writes \"lab build\" and "
                 "\"lab program\" for it."),
    ("level 4, level 5, level 6", "Level 4 of kvhello makes tron's exact memory accesses in the step after the row loop. Level 5 adds tron's code for each row. Level 6 runs "
                                  "the visits as jobs with a pause between them."),
    ("softmax array", "The small array that the softmax step writes. In the test programs it is W."),
    ("correlation", "The Pearson correlation of two curves over the same offsets: 1 means the same shape, 0 means no relation. The rank correlation uses the order of the "
                    "values in place of the values."),
    ("capture", "A run under the perf tool that records counters and samples: IBS samples on the AMD CPU, load samples on the Intel CPU."),
    ("load sample, precise sample (Intel CPU)", "For a sampled read the Intel CPU stores the address of the instruction, the address of the data, the source of the "
                                                "data (cache level, TLB result) and two latencies. A precise sample is a sample of one counted event with the exact "
                                                "instruction that caused it."),
    ("cache latency, instruction latency", "Two wait times of a sampled read on the Intel CPU, in clock cycles. The cache latency runs from the cache access to the "
                                           "arrival of the data. The instruction latency runs from the dispatch of the read to its completion."),
    ("fill buffer", "The buffer of the Intel core that holds a cache line on its way into the first-level cache."),
    ("main measure, verdict line, counting error (capture on the Intel CPU)",
     "Words of the rule of that capture. A main measure is one of the measures that decide the verdict line. The verdict line is the line of a read-out that gives "
     "the result by the rule. In that rule the yardstick is the size that a difference must reach before the rule calls it a difference. The counting error is the "
     "statistical error of a number that rests on samples (est., 1 standard deviation)."),
    ("K-row read, K rows read (capture on the Intel CPU)",
     "The loop reads a K row with 4 loads of 64 bytes. On this page a K-row read is one of these loads. The counters of that capture are given for each 1,000 K rows "
     "read, which is 4,000 K-row reads. The capture record calls the 4 loads together one K-row read."),
    ("engine, worker thread, session", "An engine is one server process of tron with its FPGA cards. A worker thread is a thread of the engine that runs the "
                                       "dot-product loop. A session is one run of the coding agent with its own record."),
    ("window, work counter, pair run, stock program, throttle event (capture on the Intel CPU)",
     "A window is the part of a run that the capture tool (perf, the Linux tool that counts events and takes samples) measures. The work counter counts the 512-bit arithmetic instructions of a thread. Their number for each "
     "visit is fixed, so it turns a count into a value for each K row read. A pair run has both W places inside one process. The stock program is the C program "
     "without a change: it has both W places inside one process. A throttle event: the kernel stops the sampling for a moment when samples come faster than its limit."),
    ("prefetcher class", "One of the 8 kinds of requests of the hardware prefetcher that the AMD counters tell apart."),
    ("decoy test", "A test of kvmini with a second softmax pass on another array, before or after the real pass."),
    ("positive control", "A run in which the event that is looked for is known to occur. It shows that the read-out can see the event."),
    ("query row", "One row of the query. tron has 16 of them for each K row, and the row loop makes one dot product for each."),
    ("read rate, rate test", "The read rate is the rate at which the row loop reads K rows. A rate test slows the row loop with work in registers that touches no memory."),
    ("CPU half", "The first or the last 48 cores of a socket of andoria-07 (6 cache groups each), for example the CPUs 96 to 143 and 144 to 191."),
    ("memory read test (membw)", "A program whose threads only read memory. It gives GB/s for each thread."),
    ("exploring", "A class label of the records for a small test whose result is an observation."),
    ("load thread, stream thread, copy thread", "A load thread (in the program: stream thread) is a thread on another core that reads, writes or copies its "
                                                "own 48 MiB again and again while the lab threads are measured. A copy thread is a load thread that copies. "
                                                "\"Its own rate\" is the rate of one such thread when it runs alone."),
    ("ordinary store, non-temporal store", "An ordinary store goes through the caches: the CPU reads the target line before it writes it. A non-temporal store "
                                           "does not read the target line first and does not keep it in the caches."),
    ("copy load, memcpy, rep movsb", "A copy load is a set of copy threads beside the lab threads. memcpy is the copy function of the C library. The library "
                                     "chooses its copy instructions at run time from the CPU type and the cache sizes. rep movsb is one CPU instruction that "
                                     "copies a block of bytes. The CPU itself chooses how."),
    ("the four copy codes", "The newest lab copy sets three copy codes in the program itself: load 64 bytes and store them with a non-temporal "
                            "store, load 64 bytes and store them with an ordinary store, and rep movsb. The fourth copy code is the call of memcpy."),
    ("copy threads and write threads", "Four loads carry similar names. Threads that copy with non-temporal stores (stream mode cpnt, and what memcpy ran on the AMD "
                                       "machine). Threads that copy with ordinary stores (stream mode cploop). Threads that only write with ordinary stores (stream "
                                       "mode fill). Threads that only write with non-temporal stores (stream mode nt)."),
    ("step, start", "A step is one start of the program with one setting (30 rounds). Two starts of one setting are two steps. In finding 4 and in the "
                    "section on the slow starts ([[P2:5|Slow starts with 4 users]]) a start is one start of the tron engine with one run of the load."),
    ("standard error", "The standard error of the mean pair value over the 30 rounds of one step. It does not hold the spread between two starts of the program."),
    ("swapped pair", "The same two places of W with the two sides exchanged. The sign of the difference must turn."),
    ("malloc", "The memory function of the C library. It chooses the place of a heap array."),
    ("place effect", "A difference of the visit time between two places (offsets) of the softmax array W. Here: W at 2,560 against W at 1,088, unless the text "
                     "names other places."),
    ("query row source (code name qsrc), second array", "A 4 KiB array on the heap of each lab thread with the 16 query rows. The prepare step of every visit "
                                                        "copies it into the array Q. Its place is where it starts inside a 4 KiB page."),
    ("first timer interval", "The time from the start of the prepare step to the end of the row loop. The run files label it \"row loop\"."),
    ("KV_QSRC", "The setting of the lab copy kvmini4.load6 that puts the query row source of every lab thread at one place of a 4 KiB page."),
    ("instruction sample", "A read of the instruction pointer of a running thread (tool spsample, through the ptrace call of the system)."),
    ("pair value, control", "The pair value is the visit time with W at the first offset minus the visit time with W at the second offset, in percent of the "
                            "second. In findings 1 and 2 \"pair\" means two places of W in one step. In finding 4 a pair is one run of each of two builds or of two placements of one build. A control is a pair with W at 1,088 on both sides. "
                            "It shows the zero point of the measurement."),
    ("M1, M2", "Two measures of a load (part 2). M1: the visit of the lab threads with W at 1,088 under the load, divided by their visit without stream threads. "
               "M2: the rate of a stream thread under the load, divided by the rate of one stream thread alone."),
    ("prefetch request in the C program", "Before the dot products of a K row the program asks the CPU for the K row 8 rows ahead."),
    ("way of a cache", "One of the places of a cache set that can hold a line. Lines whose addresses differ by a multiple of 4 KiB share a set of the first-level data cache."),
    ("run 5 to run 16, perf6 to perf8", "Names of the run blocks in the record. The runs are blocks of the C programs. perf6 is a capture with IBS samples. perf7 "
                                        "and perf8 are blocks of CPU counters. Part 2 gives the name beside the plain words."),
    ("state row", "One dated row of the record of this task. A design row is written before a run, a result row after it."),
    ("est.", "An estimate. Every other number is read from a stored read-out."),
    # update 10: the words of the second test of item 3
    ("AMX code", "The code path of tron that handles a full and fully visible KV page with AMX: two AMX kernels and the softmax step between them. Every other page "
                 "visit goes to the dot-product loop."),
    ("tile", "A register of AMX that holds a small matrix (16 rows of 64 bytes). A tile load reads it from memory, and a tile store writes it to memory."),
    ("switch build", "The probe build (commit 8ea3868a3f) plus a patch that gives each of the five work arrays of the AMX code a switch for its offset. The patch is "
                     "not committed. Its runs carry the arm name YB."),
    ("placement", "One offset for each of the five work arrays of the AMX code."),
    ("stack position", "The place of the stack of a worker thread inside a 4 KiB page. In the nightly build three of the five work arrays of the AMX code lie "
                       "on this stack at fixed distances, the score array among them. Another stack position moves the three together."),
    ("layout of the nightly build (nightly layout)", "Four of the five work arrays at the places that samples of the nightly build show. The fifth, the "
                                                      "packed query, has one place for all workers. The nightly build gives each worker its own. Second stack position: the same with the three stack arrays moved together by "
                                                      "1,792 bytes, so the score array stands at 2,304 in place of 512."),
    ("kernel time", "The time inside the attention kernel for each key token, in ticks of the CPU clock, from tron's own timers. It covers both code paths "
                    "(the AMX code and the dot-product loop), summed over all worker threads."),
    ("sd", "The standard deviation, in the form that divides by n - 1."),
]


def li(items):
    return "<ul>%s</ul>" % "".join("<li>%s</li>" % x for x in items if x)


def mini(head, rows, widths):
    """A compact table of part 1: cells are HTML, widths are percent of the table width, head may be None."""
    return '<table class="mini"><colgroup>%s</colgroup>%s<tbody>%s</tbody></table>' % (
        "".join('<col style="width:%d%%">' % w for w in widths), ("<thead><tr>%s</tr></thead>" % "".join("<th>%s</th>" % c for c in head)) if head else "",
        "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r) for r in rows))


def record_remarks(rows, pattern, title=None):
    """Sentences of the state rows of the record that match the pattern (upper and lower case alike):
    [(time, title, sentence)]. title limits the search to the rows whose title holds that phrase."""
    out = []
    for when, what, detail in rows:
        if title and title not in what:
            continue
        for sent in re.split(r"(?<=[.!?])\s+", detail):
            if re.search(pattern, sent, re.I):
                out.append((when, what, sent.strip()))
    return out


def files_left_intel(rows, G, rr):
    """Section 11: the files left on the Intel machine. The record row of the release of the machine slot when it exists, the earlier sentence
    of the record otherwise."""
    title = "State of delphi-3b35 at the release of the machine slot"
    left = rr(rows, r"^Left on delphi-3b35 at the release", title)
    if not left:
        return "On delphi-3b35, word for word from the record: " + (" ".join("<q>%s</q>" % G.md_inline(x[2]) for x in rr(
            rows, r"^Left on the local disk", "Intel capture not run, cleanup done")) or "no sentence found in the record.")
    read = rr(rows, r"^Read on the machine at", title)
    m = re.search(r"at \d{4}-\d\d-\d\d (\d\d:\d\d:\d\d) UTC", read[0][2]) if read else None
    other = rr(rows, r"^The session muse-glimmer-9d wrote in the slot file that its run script removes the four huge page files", title)
    return ("On delphi-3b35, word for word from the record row of %s UTC, which gives the state at the release of the machine slot%s: %s%s" % (
        left[0][0], (" (read on the machine at %s UTC)" % m.group(1)) if m else "", " ".join("<q>%s</q>" % G.md_inline(x[2]) for x in left),
        " The same row says that another session of this project (muse-glimmer-9d, the session that works on the pull request of the prefetch fix) wrote in "
        "the slot file that its run script removes the four huge page files after its runs when no process maps them. The slot file is the file in which "
        "the sessions of this project write who holds the Intel test machine." if other else ""))


def fix_state(D):
    """State of the answer of item 1: pending, noisy, noloss, loss, open."""
    fq = D["fq"] or {}
    keys = ("T_on", "X_on", "T_off", "X_off")
    if D["fq_state"] == "complete" and D["fq_noisy"]:
        return "noisy"
    if not D["fq_valid"] or not all(fq.get("part1", {}).get(k, {}).get("complete") for k in keys):
        return "pending"
    words = {fq["part1"][k][q].get("word") for k in keys for q in ("layer", "rate")}
    if words == {"no loss of the yardstick size"}:
        return "noloss"
    return "loss" if "loss" in words else "open"


def probe_state(D):
    """State of the new runs with AMX on (item 3): pending, noisy, same, other."""
    fq = D["fq"] or {}
    if D["fq_state"] == "complete" and D["fq_noisy"]:
        return "noisy"
    if not D["fq_valid"] or not all(fq.get("part2", {}).get(c, {}).get("complete") for c in ("T", "X")):
        return "pending"
    words = {fq["part2"][c]["contrasts"]["A0-B0"]["layer"].get("word") for c in ("T", "X")}
    return "same" if words == {"same"} else "other"


def build(I, N, D, G, used1, used2):
    f1 = lambda s: G.fill(s, N, used1)
    f2 = lambda s: G.fill(s, N, used2)
    rows = D["record_rows"]
    head, blocks = G.prompt_blocks(D["record_md"])
    items = G.prompt_items(blocks, MARKS)
    when = lambda phrase: G.esc(G.row_time(rows, phrase) or "time not found in the record")

    # numbers that this file derives from the data of the generator
    kr = D["krow"]
    for side in ("slow", "fast"):
        s = kr.get(("andoria-07", side))
        N.put("a07_tlb_" + side, ("%s of %s" % (G.f_int(s["l2tlb"] + s["walks"]), G.f_int(s["n"]))) if s else None, "krow",
              "andoria-07 %s: loads with TLB \"L2 hit\" or \"L2 miss\", and all loads" % side)
    n_checks = [0]

    st1, st3 = fix_state(D), probe_state(D)
    ref = lambda n: " [Ref%d]" % n

    # ================================================= part 1 =======================================================
    p1 = ['<div class="part1">']
    head_at = len(p1)
    p1.append("")  # the header: filled after part 1, when the warnings are known
    p1.append(G.prompt_html(head, blocks))

    kc = D.get("kc_a")
    intel_km = (D.get("km") or {}).get("intel")
    H = D.get("h4") or {}
    h4i = D.get("h4i")
    kci = D.get("kc_i")
    km4 = D.get("km4")
    like = bool(H.get("l4")) and G.PENDING not in (N["h4_corr"], N["h4_rule_like"]) and float(N["h4_corr"]) >= float(N["h4_rule_like"])
    # item 1: the comparisons of the queue by the word of the rule
    fq1 = (D["fq"] or {}).get("part1") or {}
    cond = {"T_on": "AMX on, 4 users", "X_on": "AMX on, 16 users", "T_off": "AMX off, 4 users", "X_off": "AMX off, 16 users"}
    qn = {"layer": "layer time", "rate": "decode rate"}
    NOLOSS = "no loss of the yardstick size"
    comp = [(k, q, fq1[k][q].get("word")) for k in cond for q in ("layer", "rate")] if st1 in ("noloss", "loss", "open") else []
    opens = [(k, q) for k, q, w in comp if w not in (NOLOSS, "loss")]
    losses = [(k, q) for k, q, w in comp if w == "loss"]
    N.put("fq_cmp_n", G.f_int(len(comp)) if comp else None, D["fq_key"], "part1: count of the comparisons (4 conditions, layer time and decode rate)")
    N.put("fq_noloss_n", G.f_int(sum(1 for _, _, w in comp if w == NOLOSS)) if comp else None, D["fq_key"],
          "part1: comparisons with the word \"no loss of the yardstick size\"")
    N.put("fq_open_n", G.f_int(len(opens)) if comp else None, D["fq_key"], "part1: comparisons with another word than \"no loss of the yardstick size\" and \"loss\"")
    for q in ("layer", "rate"):
        N.put("fq_%s_n" % q, G.f_int(sum(1 for _, x, _ in comp if x == q)) if comp else None, D["fq_key"], "part1: count of the comparisons of the %s" % qn[q])
        N.put("fq_%s_noloss_n" % q, G.f_int(sum(1 for _, x, w in comp if x == q and w == NOLOSS)) if comp else None, D["fq_key"],
              "part1: comparisons of the %s with the word \"no loss of the yardstick size\"" % qn[q])
    for k, q, _ in comp:
        N.put("fq_%s_%s_mean" % (k, q), G.f_pct(fq1[k][q]["mean"]), D["fq_key"], "part1.%s.%s.mean" % (k, q))
    N.put("fq_layer_hi_max", G.f_pct(max(fq1[k]["layer"]["hi"] for k in cond)) if comp else None, D["fq_key"], "part1: the highest upper end (hi) of the 4 layer time intervals")
    for k in ("T_on", "X_on"):
        N.put("fq_%s_rate_lo" % k, G.f_pct(fq1[k]["rate"]["lo"]) if comp and k in fq1 else None, D["fq_key"], "part1.%s.rate.lo: the lower end of the decode rate interval" % k)
    cmp_short = lambda pairs: ", ".join("%s, %s: {fq_%s_%s_mean}" % (qn[q], cond[k], k, q) for k, q in pairs)
    cmp_words = lambda pairs: " and ".join("%s (%s) {fq_%s_%s}" % (qn[q], cond[k], k, q) for k, q in pairs)
    open_zero = bool(opens) and all(not fq1[k][q].get("excludes_zero") for k, q in opens)
    # item 3: the words of the contrasts of the new runs with AMX on
    fq2 = (D["fq"] or {}).get("part2") or {}
    con2 = [(c, n, fq2[c]["contrasts"][n]) for c in ("T", "X") for n in ("A0-B0", "A8-A0", "B8-B0")] if st3 in ("same", "other") else []
    w2 = lambda q, word: sum(1 for _, _, v in con2 if (v.get(q) or {}).get("word") == word)
    N.put("fq2_n", G.f_int(len(con2)) if con2 else None, D["fq_key"], "part2: count of the contrasts (2 user counts, 3 contrasts)")
    N.put("fq2_layer_same_n", G.f_int(w2("layer", "same")) if con2 else None, D["fq_key"], "part2: contrasts whose layer time has the word \"same\"")
    N.put("fq2_rate_same_n", G.f_int(w2("rate", "same")) if con2 else None, D["fq_key"], "part2: contrasts whose decode rate has the word \"same\"")
    N.put("fq2_rate_open_n", G.f_int(w2("rate", "open")) if con2 else None, D["fq_key"], "part2: contrasts whose decode rate has the word \"open\"")
    N.put("fq2_verdicts_n", G.f_int(2 * len(con2)) if con2 else None, D["fq_key"], "part2: count of the verdicts (layer time and decode rate of every contrast)")
    rate_open_zero = all(not v["rate"].get("excludes_zero") for _, _, v in con2 if (v.get("rate") or {}).get("word") == "open") if con2 else False
    rate_other = len(con2) - w2("rate", "same") - w2("rate", "open")
    if rate_other:
        G.warn("Item 3: %d decode rate contrasts have another word than \"same\" and \"open\". The text of item 3 names only these two words." % rate_other)

    # the short program of the level 4 form and the test at the matched read rate
    QR = D.get("qrows") or {"amd": {}, "intel": {}}
    mean = lambda v: sum(v) / len(v)
    d4 = [x for x in (km4 or {}).get("sections", []) if x["kind"] == "pair" and "default pair" in x["title"] and re.search(r"run \d+", x["title"])]
    rq4 = [x for x in (km4 or {}).get("sections", []) if x["kind"] == "request"]
    N.put("km4_req_cut", ("%.0f %%" % (100.0 * (1.0 - rq4[0]["diff_pct"] / mean([x["diff_pct"] for x in d4])))) if d4 and rq4 else None, "kvmini4_amd",
          "1 minus the difference of the visit time with the prefetch request, divided by the mean difference of the sections \"run n: default pair\"")
    a16 = (QR["amd"].get(16) or {}).get("pairs") or []
    near = sorted((abs(mean([x["fast"]["row"] for x in e["pairs"]]) - mean([x["fast"]["row"] for x in a16])), n) for n, e in QR["intel"].items() if e["pairs"]) if a16 else []
    N.put("qr_match_rows", G.f_int(near[0][1]) if near else None, "kvmini4_heads_intel",
          "the number of query rows whose row loop time (W at the fast place, mean of the runs) on the Intel CPU is nearest to the time of the AMD CPU with 16 query rows")
    N.put("qr_match_row", ("%s ns" % G.f_int(mean([x["fast"]["row"] for x in QR["intel"][near[0][1]]["pairs"]]))) if near else None, "kvmini4_heads_intel",
          "row loop time of that build on the Intel CPU, W at the fast place, mean of the runs")
    faster = sorted((n for n, e in QR["intel"].items() if a16 and e["pairs"] and mean([x["fast"]["row"] for x in e["pairs"]]) < mean([x["fast"]["row"] for x in a16])), reverse=True)
    N.put("qr_faster_rows", (", ".join(str(n) for n in faster[:-1]) + " and %d" % faster[-1]) if len(faster) > 1 else (str(faster[0]) if faster else None), "kvmini4_heads_intel",
          "the numbers of query rows whose row loop time on the Intel CPU is below the time of the AMD CPU with 16 query rows")
    runs_q = sorted({len(e["pairs"]) for m in ("amd", "intel") for e in QR[m].values() if e["pairs"]})
    N.put("qr_runs", G.f_int(runs_q[0]) if len(runs_q) == 1 else None, "kvmini4_heads_intel", "runs of the default pair with 24 threads for each build and machine (the same count everywhere)")
    matched = D.get("qr_verdict") == "none" and bool(D.get("qr_valid"))

    lead3 = {"pending": "The run of the prefetch fix on the Intel CPU is not complete ({fq_runs_done} of {fq_runs_total} runs, item 1)",
             "noisy": "The queue for the prefetch fix on the Intel CPU gave no valid result (item 1)",
             "noloss": "On the Intel CPU the prefetch fix shows no loss (item 1)",
             "loss": "On the Intel CPU the prefetch fix shows a loss in one or more conditions (item 1)",
             "open": "On the Intel CPU the prefetch fix shows no proved loss ({fq_noloss_n} of {fq_cmp_n} comparisons say \"no loss\", item 1)"}[st1]
    tail3 = {"same": ", and AMX on shows no offset effect in the layer time (item 3).", "other": ", and the runs with AMX on do not all say \"same\" (item 3).",
             "pending": ", and the runs with AMX on are pending (item 3).", "noisy": ", and the runs with AMX on gave no valid result (item 3)."}[st3]
    # What part 1 holds beside its fixed blocks. Part 1 must fit on two printed pages. A piece that is switched off here
    # is shown in part 2 (the section is named in the text).
    FIT = {"f1_curves": False, "f1_beside": 2, "f1_usual": False, "f1_limits": False, "f2_limits": False, "f3_fig": False, "f3_full": False, "f4_full": False,
           "break_before": "f2"}
    D["fit"] = FIT
    LDD = D.get("ld") or {}
    L3 = D.get("l3") or {}
    ld_ok = bool(G.pt_sec(LDD.get("r10"), (D.get("ld_titles") or {}).get("hl", "")))
    if not ld_ok:
        G.warn("The headline run of the C program with lab threads and reading threads has no read-out. Its numbers in the Short version and in finding 1 print as pending.")
    for k3, what3 in (("a11", "the kinds of stream load on the AMD CPU"), ("a12", "the scans under load on the AMD CPU"), ("i7", "the Intel CPU under the copy load"),
                      ("i8", "the control run on the Intel CPU"), ("a13", "the control run on the AMD CPU")):
        if not L3.get(k3):
            G.warn("The run for %s has no read-out. Its numbers in finding 2 print as pending." % what3)
    if L3.get("i7") and L3.get("i8") and not D.get("i_all_slower"):
        G.warn("Finding 2 says that every lab thread is slower on the Intel CPU under the copy load. The thread values do not all show it: {i_slower}.".replace(
            "{i_slower}", str(N.get("i_slower"))))
    cap1 = (", and the AMD captures show stored key rows (K rows) that arrive late at the slow place and no TLB miss (item 4)." if kc else
            ", and the capture on tron is pending (item 4).")
    short = ["A C program of {ld_lines} lines without tron code reproduces tron's delay on the AMD CPU: with the softmax array at one of tron's slow places a visit of one "
             "data block takes {ld_slow_us} (microseconds) in place of {ld_fast_us} ({ld_pct}) while other cores of the socket read memory (item 5)" + cap1,
             "A lab copy of the program shows a place effect on the Intel CPU too while other cores copy memory, but a small one: at most {q_i_max_us} for each visit "
             "against {q_a_us_rng} on the AMD machine under the same copy instructions, and it is absent at some places of a second array, where the AMD delay stays "
             "whole.",
             "What makes the AMD effect larger is not named, so a proved difference between the two systems is not covered, and " + lead3[0].lower() + lead3[1:] + tail3]
    i0_8, u0_8 = len(p1), list(used1)     # update 8 replaces everything of part 1 from here on (see part8.part1)
    p1.append('<section class="short"><h2>Short version</h2><p>%s</p></section>' % " ".join(f1(s) for s in short))
    p1.append('<details><summary>Words used here (click to open)</summary><ul>%s</ul></details>' % "".join(
        "<li><b>%s</b>: %s</li>" % (G.esc(a), G.esc(b)) for a, b in WORDS))

    # ---- what waits for jhan (near the top: this line is the anchor of the patch scripts; the block is at the end of part 1)
    # ---- the answer for each item of the prompt (short quotes of the prompt, checked against the record) -----------
    norm = lambda s: re.sub(r"[`*\s]+", " ", s.replace("– ", "")).strip()
    ptext = norm(" ".join(s for _, _, s in blocks))
    def quote(*parts):
        for q in parts:
            if norm(q) not in ptext:
                G.warn("Part 1 quotes words that are not in the prompt of the record: %r" % q)
        return " ".join("“%s”" % G.esc(q) for q in parts)
    def ask_cut(label, parts, lead=False, tail=False):
        """One item of the prompt as a subtitle, shortened: the parts are word for word, [...] marks what is left out."""
        for q in parts:
            if norm(q) not in ptext:
                G.warn("Part 1 quotes words that are not in the prompt of the record: %r" % q)
        return '<blockquote class="ask"><span class="pt">%s</span> “%s%s%s”</blockquote>' % (G.esc(label), "[…] " if lead else "", " […] ".join(G.esc(q) for q in parts),
                                                                                         " […]" if tail else "")
    a1 = {"pending": "Not complete: {fq_runs_done} of {fq_runs_total} runs done.",
          "noisy": "No valid result: the reference runs of the queue span more than the yardstick.",
          "noloss": "Measured: no loss in all {fq_cmp_n} comparisons (finding 4).",
          "loss": "Measured: a loss by the rule in " + cmp_words(losses) + " (finding 4).",
          "open": "Measured: {fq_noloss_n} of {fq_cmp_n} comparisons say \"no loss of the yardstick size\", {fq_open_n} " + ("is" if len(opens) < 2 else "are") +
                  " open (" + cmp_short(opens) + "). A smaller loss is not excluded: the decode rate intervals with AMX on reach down to {fq_T_on_rate_lo} and "
                  "{fq_X_on_rate_lo} (finding 4)."}[st1]
    a3 = {"pending": "The runs with AMX on are pending.", "noisy": "The runs with AMX on gave no valid result.",
          "same": "Tested with AMX on: no offset effect in the layer time (\"same\" in {fq2_layer_same_n} of {fq2_n} contrasts). Decode rate: {fq2_rate_same_n} \"same\", "
                  "{fq2_rate_open_n} \"open\" (finding 4).",
          "other": "Tested with AMX on: the layer time is not \"same\" in every contrast (finding 4)."}[st3]
    if st1 in ("noloss", "open"):
        a1 += (" In the C program the request costs no time on the Intel CPU either: while other cores copy memory it shortens the visit by {c_i_pf_less} and "
               "removes {q_i_pf_cut_lo} or more of the place effect (finding 2, C program only).")
    a4 = ("AMD CPU: done on tron and on the C program. The K rows are not yet in the first-level cache when the loop reads them at the slow place. TLB misses are equal "
          "and rare in tron and absent in the C program (finding 3). " if kc else "AMD CPU: pending. ") + (
        "Intel CPU: done (finding 3)." if kci else "Intel CPU: not run, the counter access is closed there (waits for you, first open point).")
    a5 = ("Reproduced. One C program ({ld_lines} lines): {ld6_rng} for each visit while other cores read memory. The first program ({km4_lines} lines): "
          "{km4_all_rng} as a mean of {km4_threads} threads, slow at tron's own places (finding 1).")
    tron6 = {"noloss": "tron on the Intel CPU shows no loss (items 1 and 3).",
             "open": "tron on the Intel CPU shows no loss in {fq_noloss_n} of {fq_cmp_n} comparisons, and {fq_open_n} " + ("is" if len(opens) < 2 else "are") +
                     " open (items 1 and 3).",
             "loss": "tron on the Intel CPU shows a loss in one comparison or more (item 1).",
             "pending": "The tron runs on the Intel CPU are not complete (item 1).", "noisy": "The tron runs on the Intel CPU gave no valid result (item 1)."}[st1]
    a6 = ("Answered in part. In the C lab program a place effect shows on the Intel machine too, but only under a heavy copy load, and only at some places of a "
          "second array: from none to {q_i_max_us} for each visit ({q_i_max_pct}). Under the same copy instructions the AMD machine loses {q_a_us_rng}, at every "
          "tried place of that array. Under reading threads and without added threads the AMD machine shows the delay and the Intel machine shows none "
          "({q_i_quiet_all}). " + tron6 + " A proved difference between the two systems: NOT covered. No part and no setting of either system is named and tested as "
          "the cause. One candidate, the number of ways of the first-level data cache, was tested and does not explain the size. Not decided: whether the Intel effect "
          "and the AMD delay are one effect. The second array is a mark against it (finding 2).")
    rows_a = [("<b>1.</b> " + quote("please measure this prefetch fix on Intel"), a1),
              ("<b>2.</b> " + quote("on-going tasks?"),
               "No task was running. The sentence reads as you picked it, and the skill holds both sentences" + ref(9) + "."),
              ("<b>3.</b> " + quote("Not tested. AMX", "this is a worthy test"), a3),
              ("<b>4.</b> " + quote("we need to run perf", "I lean to TLB miss"), a4),
              ("<b>5.</b> " + quote("A hello-world experiment"), a5),
              ("<b>Why only on the AMD CPU</b> (the question behind the items)", a6)]
    p1.append('<section class="item"><h2>The answer for each item of your prompt</h2>%s</section>' % mini(None, [(a, f1(b)) for a, b in rows_a], (21, 79)))

    # ---- finding 1: the C program with lab threads and reading threads (item 5) --------------------------------------
    h = ("Finding 1. A C program of {ld_lines} lines reproduces the delay on the AMD CPU: a visit takes {ld_slow_us} against {ld_fast_us} ({ld_pct}) when other cores of "
         "the socket read memory, at tron's own slow places")
    prog1 = ("The program (kvmini4_load2.c, {ld_lines} lines) runs two kinds of threads. {ld_lab_n} lab threads repeat tron's attention visit: a row loop over {h4_rows} K "
             "rows with 16 dot products each, then the softmax step and the V sums%s. {ld_stream_n} reading threads read their own memory again and again on other cores "
             "of the same cache groups" + ref(13) + ".")
    b = [prog1 % "",
         "With the softmax array W at offset {ld_slow_w} against {ld_fast_w} a visit takes {ld_pct} and {ld_rep_pct} longer (two runs). The loss is in the first timer interval "
         "(prepare step and row loop: {ld_row_us} of {ld_diff_us}). It holds in the second CPU half ({ld_halfB_pct}) and, with the first form of the program, on the other socket ({ld1_s0a_pct} and "
         "{ld1_s0b_pct}). W at 2,560 is slow too ({ld1_w2560_pct}). W at 1,600 is not ({ld1_w1600_pct})."]
    usual1 = ("Without reading threads, {km4_threads} lab threads lose {ld_usual_pcts} as a mean of all threads (first program: {km4_all_rng}), and the curve over "
              "{km4_scan_n} offsets follows tron's (correlation {km4_corr}, %s). That mean is made of two groups: the {ld_usual_nB} threads on the second CPU half lose "
              "{ld_usual_B}, the other {ld_usual_nA} lose nothing ({ld_usual_A}).")
    limits1 = ("Limits: one AMD machine (andoria-07). Its memory system is the weakest of the AMD machines in our records ({mb07_both} for each socket against "
               "{mb11_both} on andoria-11) and shares the throughput unevenly between the two CPU halves" + ref(16) + ". So the number of reading threads that the "
               "delay needs, and the split of the CPU halves, can belong to this machine. tron itself shows the offset delay on the nightly machine too" + ref(5) + ".")
    kinds1 = ("The delay does not need reading threads. The values of this paragraph come from lab copies of the program (runs 11 to 15), not from the program "
              "of {ld_lines} lines. Threads that write memory with ordinary stores (the CPU reads each line before it writes it: the total "
              "rate of such threads is half the rate of reading threads, {q_a11_fill_rate} against {q_a11_read_rate} on the AMD machine) give {c_a11_fill_rng} in the four states with 3 to 6 loaded "
              "cache groups ({c_a11_fill_all}). Threads that copy memory with memcpy give {c_a11_copy_rng} in the same four states of run 11 ({c_a11_copy_all}). Over all {p9_copy64_n} starts of the "
              "runs 11 to 15 under a copy with non-temporal stores (memcpy, and the copy code that a lab copy sets itself), with W at 64 against 1,088, the range is "
              "{p9_copy64_rng}. The values do not rise with the number "
              "of groups. In {c_a11_quiet_n} of these {c_a11_states_n} states the lab threads of one or two cache groups show no delay, so such a value is a mean "
              "over cache groups with and without the delay. Threads that only write with non-temporal stores (stores that do not read the line first) give no delay "
              "in {c_a11_nt_n} steps. Their pair value is slightly negative ({a11_nt_rng}). This is not explained, and there is no control step under this load. So "
              "on andoria-07 the delay showed under every load in which the other cores read memory, but reading is not enough: reading threads on 4 cache groups "
              "give {a11_read4_1}, and the copy with non-temporal stores gives the full delay in that same 4-group state. What else it needs is not known.")
    kinds1s = ("The delay does not need reading threads: ordinary stores ({c_a11_fill_rng}) and memcpy copies ({c_a11_copy_rng}) give it too, writes "
               "with non-temporal stores do not. Reading is not enough (reading threads on 4 cache groups: {a11_read4_1}), and what else it needs is not known "
               "(part 2, section 7).")
    if FIT["f1_usual"]:
        b.append(usual1 % ("right panel" if FIT["f1_curves"] else "Figure 6 in part 2"))
    b.append(kinds1 if FIT.get("f1_kinds") else kinds1s)
    if FIT["f1_limits"]:
        b.append(limits1)
    # what part 1 does not show in full goes to part 2, section 7
    D["f1_moved"] = [prog1 % " with tron's exact memory accesses"] + ([] if FIT["f1_usual"] else [usual1 % "Figure 6"]) + ([] if FIT.get("f1_kinds") else [kinds1]) + ([] if FIT["f1_limits"] else [limits1])
    take = "Only the row with the reading threads and the slow place is slow. A prefetch request removes {ld_pf_cut} of the loss."
    quote5 = ask_cut("Item 5.", ["A hello-world experiment: – write a simple C code almost like hello-world, and move a thread local variable between fast and slow "
                                 "locations."], tail=True)
    if FIT["f1_curves"]:
        fig = G.figure(G.chart_fig1(D), f1(take), f1(
            "Figure 1. Left: the C program on andoria-07, one row for each condition. Right: {km4_threads} lab threads without reading threads (tron: row loop time, scan "
            "of {es_day} on {es_machine}; C programs: visit time on andoria-07). Sources" + ref(5) + ref(13) + "."), inline=True)
        p1.append('<section class="item">%s<h2>%s</h2>%s%s</section>' % (quote5, f1(h), fig, li(f1(x) for x in b)))
    else:
        fig = G.figure(G.chart_fig1(D, curves=False), f1(take), f1("Figure 1. Machine andoria-07" + ref(13) + "."), inline=True)
        k = FIT["f1_beside"]
        p1.append('<section class="item">%s<h2>%s</h2><div class="split">%s%s</div>%s</section>' % (quote5, f1(h), fig, li(f1(x) for x in b[:k]),
                                                                                                   li(f1(x) for x in b[k:]) if b[k:] else ""))

    # ---- item 4 (starts page 2 of the print): this line is the anchor of the patch scripts ---------------------------
    # ---- finding 2: the Intel CPU shows the same kind of delay (the question behind the items) ----------------------
    RT = D.get("rate") or {}
    P7 = G.load_text("part7c")
    C7 = D.get("c7") or {}
    Q7 = C7.get("q") or {}
    if not C7.get("ok"):
        G.warn("The control of the copy load (run 10 on delphi-3b35, run 15 on andoria-07) lacks a pair step. Its numbers in finding 2 print as pending.")
    elif not C7.get("ip_amd_nt"):
        G.warn("Finding 2 says that memcpy ran non-temporal stores on the AMD machine. The listing of the instruction samples does not show it.")
    if not Q7.get("ok"):
        G.warn("The test of the place of the query row source (run 11 on delphi-3b35, run 16 on andoria-07) has no complete read-out. Figure 2 and its numbers "
               "print as pending.")
    h = ("Finding 2. In the C lab program the Intel CPU shows a place effect too, but a small and conditional one: at most {q_i_max_us} for each visit while other "
         "cores copy memory, and none at some places of a second array. The AMD machine loses {q_a_us_rng} under the same copy instructions, at every tried place of "
         "that array. A prefetch request in software removes {q_i_pf_cut_lo} or more of it on the Intel CPU and {c_pf_cut_rng} on the AMD machine. Not answered: "
         "whether both are one effect, and why the AMD effect is larger")
    take = "Only the Intel curve reaches zero. Where it does, the AMD machine still loses {q_a_at_zero}."
    D["f2_takeA"] = ("With the same copy instructions the Intel dots stay at {c_i10_us_about}. The AMD dots lie further right: {c_x_cpnt}, {c_x_cploop} and {c_x_movsb}. In "
                     "these runs the source of the query rows lay where malloc put it: {q_i_malloc_span} on the Intel machine. Figure 2 in part 1 shows what that "
                     "place does.")
    D["f2_capA"] = ("Lab program with the copy instructions set in the program itself (runs 10 and 15), W at 2,560 against 1,088. Intel machine: {c_i10_lab} lab threads "
                    "beside {c_i10_str} copy threads. AMD machine: {c_a15_lab} beside {c_a15_str}. The AMD values of rows 2 and 3 are means of {c_a15_lab} lab "
                    "threads, of which {c_a15_carry} carry the delay")
    timer = "the first timer interval (the prepare step and the row loop)"
    full = ["What \"copy load\" means. In the runs before this version the copy threads called the C library function memcpy. Instruction samples show what it ran: "
            "non-temporal stores on the AMD machine (" + (
                "the sampler read the {p8_ip_amd_thr} copy threads {p8_ip_amd_n} times, and all {p8_ip_amd_n} readings lie in one loop of the C library that stores "
                "with the non-temporal instruction vmovntdq" if (D.get("p8") or {}).get("ip_amd_ok") else "{c_ip_amd} samples") +
            ") and the instruction rep movsb (the block copy of the CPU itself) on the Intel machine "
            "({c_ip_intel} readings of the copy threads). So those runs compared two different copy codes. A later lab copy (kvmini4.load5) sets the copy instructions in the program "
            "itself. Figure 20 shows its result: with the same instructions the AMD loss is {c_x_cpnt} the Intel loss while other cores copy with non-temporal "
            "stores, {c_x_cploop} while they copy with ordinary stores and {c_x_movsb} while they copy with rep movsb, with the source of the query rows where "
            "malloc put it.",
            "Intel machine, {c_i10_lab} lab threads and {c_i10_str} copy threads: W at 2,560 against 1,088 gives {c_i10_pct_rng2} in {c_i10_n} starts, two for each of "
            "the four copy codes ({c_i10_us_rng} for each visit). {c_i10_thr_in} of the {c_i10_thr_n} thread values lie between {c_thr_mark} and {c_i10_thr_max}. The "
            "control with W at 1,088 on both sides gives {c_i10_ctl}. With the pair swapped the sign turns ({c_i10_swap}" +
            (", every thread" if C7.get("i10_swap_all") else "") + "). Without the copy threads the pairs give {c_i_none_rng} (W at 2,560, 64 and 0). All of the "
            "difference lies in " + timer + ", which never touches W ({c_i10_row_share}). The earlier lab copy (kvmini4.load3) gives {c_ie_pct_rng} in the same state "
            "({c_ie_n} starts, {c_ie_us_rng}). These values are means over {c_i10_lab} lab threads. Their sources of the query rows lay at different places, "
            "{q_i_malloc_span} (next point).",
            "The Intel effect depends on the place of a second array. Each lab thread has a 4 KiB array on the heap with the 16 query rows (code name qsrc), and the prepare step of "
            "every visit copies it. Until this test malloc chose its place, thread by thread, and no run printed it. A lab copy of the program prints the addresses "
            "and can set that place for all threads. Intel machine, {c_i10_lab} lab threads, {c_i10_str} copy threads, W at 2,560 against 1,088: with the source at "
            "{q_i_hi_span} the effect is {q_i_hi_us} ({q_i_hi_pct}). With the source at {q_i_zero_span} it lies inside {q_i_zero_us} and changes its sign. Two starts at one place agree "
            "within {q_i_rep_max}. With the place left to malloc, the values of the {c_i10_lab} threads follow their places (rank correlation {q_i_rank}). AMD "
            "machine, {c_a15_lab} lab threads, {c_a15_str} copy threads: the delay is {q_a_scan_us} at all {q_places_n} places, and {q_a_at_zero} at the places where "
            "the Intel effect lies inside {q_i_zero_us}. Two starts at one AMD place differ by up to {q_a_rep_max}, and the {q_places_n} places span {q_a_span}, so a small influence "
            "of the place is not excluded there. So the place of this array moves the Intel effect between a value inside {q_i_zero_us} and its largest value, and no place takes the AMD "
            "delay away. Why it matters on the Intel CPU is not known.",
            "AMD machine, {c_a15_lab} lab threads and {c_a15_str} copy threads in 4 cache groups: the copy with non-temporal stores gives {c_a_cpnt_pct}" +
            (", and every lab thread shows it ({c_a15_cpnt_thr})" if C7.get("a15_cpnt_all") else " (thread values {c_a15_cpnt_thr})") + ". The copy with ordinary "
            "stores gives {c_a_cploop_pct} as a mean. That mean hides two groups of threads: the 2 lab threads of one cache group show {c_a15_g1}, the 2 of a second "
            "group {c_a15_g2}, and the 4 of the other two groups nothing ({c_a15_rest}). The cause of this split is not known. rep movsb behaves like the copy with "
            "ordinary stores on this CPU. About {c_a15_row_mean} of the AMD difference lies in " + timer + " ({c_a15_row_share}), and the softmax step is "
            "{c_a15_soft} slower at the slow place as well. The Intel CPU shows no such second part. The newer run (run 16) repeats the split under the copy with "
            "ordinary stores in {q_a16_cploop_n} steps: the 2 lab threads of one cache group show {q_a16_g1_us} ({q_a16_g1_pct}), and the other {q_a16_rest_n} show "
            "nothing ({q_a16_rest_us}). By the correction row of 06:13 UTC in the record, the visit time and the copy rate of that cache group lie inside the range "
            "of the other three. So the load measures of the program do not tell which group gets the delay.",
            "The prefetch request in software, 8 rows ahead. Intel machine: the request removes {q_i_pf_cut_lo} or more of the effect under each copy code that was "
            "tried (what stays lies between {q_i_pf_lo_hi} in {q_i_pf_n} steps, and at the place of the second array with the largest effect {q_i_pf_stay} stays" +
            (", in every thread" if Q7.get("pf_all_thr") else "") + "). AMD machine: under the memcpy copy (non-temporal stores there) the request takes "
            "{a13_w2560_1} down to {a13_pf_w2560_1} at W 2,560 ({c_cut_a13_2560} less) and {c_a13_w64} down to {c_a13_pf_w64} at W 64 ({c_cut_a13_64} less), and "
            "{c_a13_pf_w0} stay at W 0 ({c_cut_a13_0} less). Under the copy with ordinary stores {c_a15_pf_cploop} stay ({c_cut_a15_cploop} less), under rep movsb "
            "{c_a15_pf_movsb} ({c_cut_a15_movsb} less), under reading threads {c_rd_pf} ({c_cut_read} less). In the newer run {q_a16_pf_pct} stay under the copy "
            "with non-temporal stores ({q_a16_pf_cut} less, {q_a16_pf_us}).",
            "Cache ways, tested. Extra 4 KiB arrays that every lab thread keeps in its first-level data cache make every place of W slow on both machines. AMD "
            "machine: one extra array makes the visit at the fast place {c_a14_v1} longer, two or four make it {c_a14_v24} longer, and the place effect shrinks from "
            "{c_a14_p0} to {c_a14_p1} (one array), {c_a14_p2} (two) and {c_a14_p4} (four). Intel machine: one extra array removes the place effect ({c_i9_p1}), and "
            "the visit grows by {c_i9_v1} with one array and by {c_i9_v8} with eight. So the place effect fits lines that compete for the ways of the first-level "
            "data cache ({geo_ways} ways on the AMD core, {geo_ways_intel} on the Intel core). This is a reading of timings, not a counter measurement. The number of "
            "ways does not explain the size difference: with the ways taken on both machines the AMD row loop takes {c_a14_row} its time at the fast place, the Intel "
            "row loop {c_i9_row}. These runs used the memcpy copy.",
            "NOT answered. (a) Whether the Intel effect and the AMD delay are one effect is not decided. Arguments for one effect: the sign, " + timer + ", the answer "
            "to the prefetch request, no effect under threads that only write with non-temporal stores, and no effect without added threads in the layouts with 8 "
            "or 12 lab threads (AMD machine: {p8_a8_none_rng} with 8 lab threads and {ld_no_pct} with 12. Intel machine: {p8_i12_none_rng} with 12). Arguments "
            "against one effect: at some places of a second array the Intel effect lies inside {q_i_zero_us}, and no place of that array takes the AMD delay away. "
            "The curve over {sc_intel_C_n} offsets of W agrees in part only (rank correlation {cor_amd_C_intel_C_rank}, measured under two different copy codes, "
            "and with the second array of the Intel threads at places that were not set). The softmax step is slower on the AMD machine only. With 24 lab threads "
            "and no added threads the AMD machine shows the delay in its second CPU half ({ld_usual_pcts} as a mean of 24 threads), and the Intel machine shows no "
            "delay ({p8_i24_none}). The kinds of load are not an argument: under reading threads and under threads that only write with ordinary stores the Intel "
            "machine was not tried at the AMD load. (b) What makes the AMD effect larger is not "
            "known ({q_x_rng} where the Intel effect shows, with the same copy instructions). No part and no setting of either system is named and tested as the "
            "cause. Two hypotheses are not tested: a memory read under this load takes longer on andoria-07, or the hardware prefetch of the two CPUs reacts "
            "differently when the place disturbs it. (c) Why the place of the second array matters on the Intel CPU is not known.",
            "Limits. One machine of each CPU type, and the comparison was chosen after I saw the results (the rule fixed before the runs was not met). andoria-07 "
            "reads {mb07_both} of memory for each socket. A second machine with the same CPU model (andoria-11) reads {mb11_both} and was not tried with this "
            "program. The two load measures of the program (how much the load slows the visit, and the share of its own rate that a copy thread keeps) do not decide "
            "the delay on the AMD machine: reading threads on 4 and on 6 cache groups have nearly equal measures and give {a11_read4_1} and {c_a11_read6_0}. The "
            "Intel state has two copy threads on each core, the AMD state one. The pair W 2,560 against 1,088 changes the memory page of W as well as its offset, in "
            "the same way on both machines (the printed addresses give the same place of the thread-local pool, {q_pool}, on both). At the offsets that keep the "
            "page the largest Intel value is {c_i_keep_max} (W at {c_i_keep_at}, one start). The version of the lab program changes the Intel value ({c_i10_load3} "
            "with the earlier lab copy against {c_i10_memcpy1} with the newer lab copy, both under the memcpy copy). Starts with the earlier lab copy on the Intel machine: "
            "{c_ie_starts}. The test of the second array ran with two places of W only. How the place of W and the place of the second array act together is not measured. On the AMD machine "
            "the standard error inside one step understates the spread between starts: two starts of one lab copy differ by up to {q_a15_cpnt_pts} of the pair value "
            "({c_a_cpnt_pct})."]
    D["f2_full"] = full
    b1s = ("What \"copy load\" means. Before this version the copy threads called the C library function memcpy. Instruction samples show that it ran non-temporal "
           "stores on the AMD machine ({c_ip_amd} samples) and the instruction rep movsb on the Intel machine ({c_ip_intel} samples). A newer build fixes the copy "
           "instructions in the program. With the same instructions the AMD loss is {c_x_cpnt} the Intel loss under non-temporal stores, {c_x_cploop} under "
           "ordinary stores and {c_x_movsb} under rep movsb, with the second array where malloc put it (part 2, Figure 20).")
    b2s = ("Intel machine, {c_i10_lab} lab threads and {c_i10_str} copy threads: W at 2,560 against 1,088 gives {c_i10_pct_rng2} in {c_i10_n} starts, two for each "
           "of the four copy codes ({c_i10_us_rng} for each visit). The control (W at 1,088 on both sides) gives {c_i10_ctl}, the swapped pair {c_i10_swap}, the "
           "pairs without copy threads {c_i_none_rng}. All of the difference lies in " + timer + ", which never touches W. These values are means over lab threads "
           "whose sources of the query rows lay at different places.")
    b3s = ("A second array decides the Intel effect (Figure 2). Each lab thread copies a 4 KiB array with the 16 query rows (code name qsrc) in the prepare step "
           "of every visit. malloc chose its place until this test. With the place set for all threads, the Intel effect is {q_i_hi_us} with the source at "
           "{q_i_hi_span} and absent at {q_i_zero_span} ({q_i_zero_us}). The AMD delay is {q_a_scan_us} ({q_a_scan_pct}) at all {q_places_n} places. Two starts at "
           "one AMD place differ by up to {q_a_rep_max}, so a small influence of the place is not excluded. Why the place matters on the Intel CPU is not known.")
    b5s = ("The prefetch request in software, 8 rows ahead, removes {q_i_pf_cut_lo} or more of the Intel effect under each copy code that was tried (what stays: "
           "{q_i_pf_lo_hi} in {q_i_pf_n} steps) and {c_pf_cut_rng} of the AMD delay over three places of W and several kinds of load (part 2, section 7).")
    b7s = ("NOT answered. (a) Whether the Intel effect and the AMD delay are one effect. For it: the sign, the first timer interval, no effect without the load, "
           "the answer to the prefetch request. Against it: the second array matters on the Intel CPU only, the curves over {sc_intel_C_n} offsets of W agree in "
           "part (rank correlation {cor_amd_C_intel_C_rank}), the softmax step is slower on the AMD machine only, and the kinds of load differ. (b) What makes the "
           "AMD effect larger ({q_x_rng} where the Intel effect shows, with the same copy instructions). Not tested: a longer memory read under this load on "
           "andoria-07, or a different reaction of the hardware prefetch. (c) Why the place of the second array matters on the Intel CPU.")
    b8s = "Limits: one machine of each CPU type, a comparison chosen after the results, two places of W in the test of the second array (part 2, section 7)."
    b = full if FIT["f2_limits"] else [b1s, b2s, b3s, b5s, b7s, b8s]
    k2 = FIT.get("f2_beside", 2)
    fig = G.figure(P7.chart_qsrc(G, D), f1(take), f1(
        "Figure 2. Mean of the lab threads, W at 2,560 against 1,088. Intel machine: {c_i10_lab} lab threads, {c_i10_str} copy threads, copy with ordinary stores. "
        "AMD machine: {c_a15_lab} lab threads, {c_a15_str} copy threads, copy with non-temporal stores (another copy code: the AMD state in which every lab thread "
        "shows the delay). Open circles: second starts. Squares: rep movsb. Shaded: no Intel effect" + ref(13) + "."), inline=True)
    p1.append('<section class="item%s"><h2>%s</h2><div class="split s2">%s%s</div>%s</section>' % (
        " pagebreak" if FIT["break_before"] == "f2" else "", f1(h), fig, li(f1(x) for x in b[:k2]), li(f1(x) for x in b[k2:])))

    # ---- finding 3: the captures (item 4) --------------------------------------------------------------------------
    i5 = D.get("i5") or {}
    if kc:
        tests = kc.get("tlb_tests") or []
        if tests:
            G.warn("The capture on tron on andoria-07: the TLB test %s of its rule holds. The texts of finding 3 are written for the case that none holds." % ", ".join(tests))
        if not kc.get("rate_lower"):
            G.warn("The capture on tron on andoria-07: the decode rate is not lower at the slow side. The rule of the capture needs that difference.")
    h = ("Finding 3. The captures on the AMD CPU show K rows that arrive late from memory, not a page-map delay: in the C program a K-row read waits {i6_wait_slow} at "
         "the slow place against {i6_wait_fast}, and {i6_tlb_n} of {i6_k_n} K-row samples missed the TLB")
    take = ("The K rows are late at the slow place while other cores read memory or write it with ordinary stores. Under threads that only write with non-temporal stores the visit and the demand reads do not change with the place (ratios {s4_nt_visit} and {s4_nt_dem}), although that load slows the visit {a11_nt_m1}. The TLB miss share is zero or too small to see.")
    # The full bullets (part 2, section 6 shows them when part 1 holds the short forms).
    full = ["You expected a TLB miss. The captures show no extra TLB misses at the measured reads of the K rows. In tron the K-row reads missed the first-level TLB in {kc_a_slow_tlb} "
            "of the samples at the slow place against {kc_a_fast_tlb} at the fast place" + ref(12) + ". In the C program with the reading threads {i6_tlb_n} of {i6_k_n} "
            "K-row samples missed it. One small TLB difference exists at stores: the stores that fill the score array missed the first-level TLB in {kc_a_t2} of the "
            "samples (at most {kc_tlbtime_slow} against {kc_tlbtime_fast} of the cycles of the kernel function, est. upper bound). Not measured: the instruction TLB and "
            "the page handling of the prefetchers.",
            "What the captures show: the K rows are not in the first-level cache when the loop reads them. tron: {kc_a_slow_runs_miss} of the K-row reads against "
            "{kc_a_fast_runs_miss}, in both CPU halves. C program with the reading threads: {i6_miss1_slow} against {i6_miss1_fast}. A late K-row read waits about as "
            "long as the read of the first row of a visit ({i6_lat_slow} against {i6_lat_b0} for a miss in the first block), so for these rows the hardware prefetch "
            "gives no lead. In the C program the late rows come from memory. In tron they come from the third-level cache and from memory. Without the reading threads "
            "the K rows are in time at both places ({i6n_miss1_slow} against {i6n_miss1_fast}).",
            "Without the reading threads the stores outside the K and V rows still miss the first-level cache {i6n_store_x} as often at the slow place ({i6n_store_slow} "
            "against {i6n_store_fast}). So the place changes the cache state at any load, and the load decides whether the K rows get late."]
    D["f3_full"] = full
    s4 = D.get("states4") or []
    s4ok = bool(s4) and all(x["ok"] for x in s4)
    if not s4ok:
        G.warn("The table of the four load states in finding 3 has a state without a read-out.")
    lead4 = ("In four load states the delay comes together with a drop of the requests that the hardware prefetcher sends to memory" + ref(13))
    tail4 = ("The two counter columns are for each 1,000 stores of the lab program. The slow place has {p7a_stores_pct} and {p8f_stores_pct} more stores for each "
             "visit under the reading threads and under the ordinary stores (spin wait). For each visit the request ratios are {c_s4_read_req_visit} and "
             "{c_s4_fill_req_visit}, and the demand reads {c_s4_read_dem_visit} and {c_s4_fill_dem_visit}. The rows without load threads, with non-temporal stores "
             "and with reading threads have 12 lab threads on 6 cache groups, the row of the ordinary stores 6 lab threads on 3. A heavy load without the delay "
             "(non-temporal stores slow the visit {a11_nt_m1} at both places) shows no drop. This is an association in four states. It does not say why the requests "
             "are not issued.")
    D["f3_states_text"] = (lead4 + ". The table gives the slow place against the fast place.", tail4)
    intel3 = ("Intel CPU: no capture (kernel.perf_event_paranoid = {paranoid} closes the counter access). The state to capture: other cores copy memory (any of the "
              "four copy codes), W at 2,560 against 1,088.")
    if (D.get("p11") or {}).get("state") in ("done", "problems", "one-side"):
        intel3 = G.load_text("part11").states_line(D["p11"])
    if FIT["f3_full"]:
        b = full[:2] + [lead4 + ": reading threads {s4_read_req} times the requests at {s4_read_visit} times the visit time, threads that only write with ordinary stores {s4_fill_req} at "
                        "{s4_fill_visit}, threads that only write with non-temporal stores {s4_nt_req} at {s4_nt_visit}, no load {s4_none_req} at {s4_none_visit}. " + tail4, intel3]
    else:
        b = ["You expected a TLB miss. The captures show none at the measured reads of the K rows: tron {kc_a_slow_tlb} of the samples at the slow place against "
             "{kc_a_fast_tlb}" + ref(12) + ", C program {i6_tlb_n} of {i6_k_n} samples. A small difference exists at the stores that fill the score array ({kc_a_t2} "
             "of their samples, est. at most {kc_tlbtime_slow} of the kernel's cycles). Not measured: the instruction TLB and the page handling of the prefetchers.",
             "The K rows are not in the first-level cache when the loop reads them: tron {kc_a_slow_runs_miss} of the K-row reads against {kc_a_fast_runs_miss}, C "
             "program {i6_miss1_slow} against {i6_miss1_fast} (without the reading threads {i6n_miss1_slow} against {i6n_miss1_fast}).",
             "Four load states: fewer requests of the hardware prefetcher to memory come with the delay" + ref(13) + ", {s4_read_req} and {s4_fill_req} times at the "
             "slow place under reading threads and ordinary stores, {s4_nt_req} and {s4_none_req} times under non-temporal stores and without load (an association, "
             "part 2 section 6)."]
        D["f3_intel"] = intel3
    if kci:
        G.warn("The capture on the Intel CPU has a read-out. Finding 3 prints its two shares, and the other texts do not use it yet.")
        b.append("The same capture on the Intel CPU: {kc_i_slow_miss} against {kc_i_fast_miss} of the K-row loads missed the first-level cache" + ref(12) + ".")
    quote4 = ask_cut("Item 4.", ["If not done yet, we need to run perf and target the code reading the K row.", "I lean to TLB miss is the primary culprit."])
    if FIT["f3_fig"]:
        fig = G.figure(G.chart_late(D), f1(take), f1(
            "Figure 3. tron: one mark for each run (left) and for each engine and CPU half (right). C program: one mark for each capture. Sources" + ref(12) + ref(13) + "."),
            inline=True)
    else:
        fig = ""
    p1.append('<section class="item%s">%s<h2>%s</h2>%s%s</section>' % (" pagebreak" if FIT["break_before"] == "f3" else "", quote4, f1(h), fig, li(f1(x) for x in b)))

    # ---- finding 4: the Intel queue (items 1 and 3) -----------------------------------------------------------------
    h = {"pending": "Finding 4. The prefetch fix on the Intel CPU: {fq_runs_done} of {fq_runs_total} runs done",
         "noisy": "Finding 4. The queue on the Intel CPU gave no valid result: its reference runs span {fq_ref_span} of their mean layer time",
         "noloss": "Finding 4. On the Intel CPU the prefetch fix shows no loss of the yardstick size",
         "loss": "Finding 4. On the Intel CPU the prefetch fix shows a loss: " + (cmp_short(losses) or "see part 2, section 3"),
         "open": "Finding 4. Intel CPU: no loss from the prefetch fix in {fq_noloss_n} of {fq_cmp_n} comparisons ({fq_open_n} open)"}[st1] + {
         "same": ", and no offset effect with AMX on (layer time)", "other": ". The runs with AMX on do not all say \"same\"",
         "pending": ". The runs with AMX on are pending", "noisy": ""}[st3]
    b = []
    if st1 in ("noloss", "loss", "open"):
        b.append("Prefetch fix, fix build minus base build ({fq_pairs} pairs for each case). Layer time: {fq_T_on_layer_mean} and {fq_X_on_layer_mean} with AMX on (4 and 16 "
                 "users), {fq_T_off_layer_mean} and {fq_X_off_layer_mean} with AMX off. No interval ends above {fq_layer_hi_max}, and a loss counts from {t_layer}. " +
                 ("Open: " + cmp_words(opens) + ", where a loss counts from {t_rate}" if opens else "Decode rate: no loss in all cases") + ref(2) + ".")
    if st3 in ("same", "other"):
        b.append("AMX on, slow against fast offset: layer time {fq2_T_A0_B0_layer} with 4 users and {fq2_X_A0_B0_layer} with 16. Decode rate: {fq2_rate_same_n} "
                 "\"same\", {fq2_rate_open_n} \"open\"" + (", and each open interval includes 0" if rate_open_zero else "") + ".")
    if (D.get("p10") or {}).get("state") == "done":
        b.append("Limits: with AMX on, the loop of this comparison works on about {amx_loop_share} of the key tokens. The second test of item 3 moved the five work "
                 "arrays of the AMX code. tron's timers were on.")
    else:
        b.append("Limits: with AMX on the moved loop works on about {amx_loop_share} of the key tokens (arrays of the AMX code path: not moved). tron's timers were on.")
    D["f4_bullets"] = list(b)
    pf_c = ("In the C program, while other cores copy memory, the prefetch request shortens the visit on the Intel machine by {c_i_pf_less} ({c_i_pf_us} against "
            "{c_i_nopf_us} with W at 1,088) and on the AMD machine by {c_a_pf_less} ({c_a13_pf_us} against {c_a13_nopf_us} under the memcpy copy, which ran "
            "non-temporal stores there, and {c_a15_pf_us} against {c_a15_nopf_us} under the copy with ordinary stores and under rep movsb). This is the C program "
            "under a heavy load. It is not a tron measurement.")
    D["f4_pf_c"] = pf_c
    if not FIT["f4_full"]:
        b = ["Every comparison: part 2, sections 3 and 5" + ref(2) + ". Limit: with AMX on the moved loop works on about {amx_loop_share} of the key tokens."]
    else:
        b.append(pf_c)
    q1 = ask_cut("Item 1.", ["please measure this prefetch fix on Intel."], lead=True, tail=True)
    q3 = G.ask_html("Item 3.", items["item3"], [KEEP3[0], KEEP3[2]])
    # the two subtitles on one line
    q13 = q1.replace("</blockquote>", " ") + q3.replace('<blockquote class="ask">', "")
    p1.append('<section class="item">%s<h2>%s</h2>%s</section>' % (q13, f1(h), li(f1(x) for x in b)))

    # ---- wrong predictions ----------------------------------------------------------------------------------------
    w = []
    if RT.get("rate"):
        w.append("Rate test: one control value ({rt1_ctl_above}) lies above my stated range ({rt1_ctl_rule}).")
    if con2 and w2("rate", "open"):
        w.append("Intel queue: \"all {fq2_verdicts_n} verdicts with AMX on say same\" failed by its text, {fq2_rate_open_n} decode rate comparisons are undecided (the record writes \"open\").")
    if kc:
        w.append("Capture on tron: {kc_pred_fail} of {kc_pred_n} predictions failed.")
    if like:
        w.append("C programs: two rules fail for the long program, three predictions failed for the earlier short one.")
    w.append("Five predictions on the load failed: \"the second CPU half alone still shows the delay\" ({r6_halfB_alone}), \"reading threads in the other CPU half "
             "bring the delay\" ({r7_other_rng}), \"1 lab thread with 7 reading threads in its cache group shows it\" ({r8_one_lab}), \"the delay grows with the "
             "number of loaded cache groups\" (all 12 groups: {ld1_all12_A0} and {ld1_all12_B1}), and in part \"any heavy memory traffic gives the delay\" "
             "(threads that only write with non-temporal stores give none).")
    w.append("Three earlier sentences were wrong or too wide: \"the delay needs load on the cache group\", \"the delay is a property of the AMD system\" (a "
             "reviewer found both), and \"the Intel CPU shows no slow place\" (it held only for the loads tried then).")
    w.append("A code reviewer found that the thread records of the first program share cache lines. The program with separate records gives the same result "
             "({ld_pct} and {ld_rep_pct} against {ld_first_pcts} in one block).")
    D["f9_moved"] = list(w)   # the paragraph of the earlier versions: part 2, section 9 prints it
    xr = lambda a, b, rx: re.search(rx, G.row_part(rows, "Design of the control of the copy load", a, b) or "")
    x3, x4 = xr(r"X3:", r"X4:", r"above (\+[\d.]+ %)"), xr(r"X4:", r"X5:", r"less than (\+[\d.]+ %)")
    x3, x4 = (x3.group(1) if x3 else "pending"), (x4.group(1) if x4 else "pending")
    failed = [("Cache-ways test: the Intel effect grows with extra 4 KiB arrays", "failed. With one extra array the pair value is {c_i9_p1}"),
              ("Control of the copy load: the AMD machine shows more than " + x3 + " under the copy with ordinary stores", "failed for the mean ({c_a_cploop_pct}). "
               "The delay shows in {c_a15_carry} of the {c_a15_lab} lab threads"),
              ("Control of the copy load: the Intel effect stays below " + x4 + " under the copy with ordinary stores and under the copy with non-temporal stores",
               "failed ({c_i10_two_codes})"),
              ("Test of the second array, expectation Q2, second half: with the place set for all threads the threads agree", "failed. The largest thread value is "
               "{q_thr_x_1088} the smallest at the place 1,088 and {q_thr_x_64} at 64. A second influence for each thread exists and is not named"),
              ("Test of the second array, expectation Q2, first half: the sizes at the places 64 and 1,088", "held in direction only. The values are {q_i_at_64} "
               "and {q_i_at_1088}, lower than expected"),
              ("Test of the second array, expectation Q4: the AMD delay changes little over the {q_places_n} places", "failed: the delay changes by "
               "{q_a_span_x}, and that is not less than the limit of {p8_q4_limit}. Two starts at one place differ by up to {q_a_rep_x}, and two starts of one state in the run before by {q_a15_rep_x}. So a small "
               "influence of the place is not excluded"),
              ("Test of the second array, expectation Q5 on the AMD machine: the newer lab copy agrees with the one before it", "failed. They lie {q5_z_a} "
               "standard errors apart ({q_a_malloc_pct} against {q_a_load5_pct}). Two starts of one build differ by as much in the earlier run, so the standard "
               "error inside a step was the wrong yardstick")]
    withdrawn = [("copy with ordinary stores, 3 line transfers per copied line", "the copy load was the C library memcpy (non-temporal stores on the AMD machine, "
                  "rep movsb on the Intel machine)"),
                 ("a prefetch request in software removes it on both CPUs", "on the AMD machine it removes {c_pf_cut_rng}"),
                 ("the same kind of delay; the two CPUs differ in the size of the effect and not in its kind", "not decided"),
                 ("a proved difference is covered for the size", "a different size is the observation. It is not a proved difference"),
                 ("about 50 times smaller\" and \"about 20 times smaller in the same mode", "the first mixed percent and time at offsets that I chose, the second "
                  "compared two copy codes"),
                 ("under load the curve is about 25 times larger", "one offset of one scan, in percent, with another list of lab threads"),
                 ("the delay comes when other cores read lines through the caches", "as a cause it is withdrawn. It is a list of observations, and reading is not "
                  "enough"),
                 ("the delay is a property of the AMD system", "the lab program shows a place effect on the Intel CPU too"),
                 ("the Intel CPU shows no slow place", "it held only for the loads tried then"),
                 ("the delay needs a loaded memory path", "the load that the delay needs is not known"),
                 ("8 to 31 times smaller", "the Intel value depends on the place of a second array. Correct: at most {q_i_max_us} on the Intel machine (all copy runs, "
                  "runs 7 to 11) against {q_a_us_rng} on the AMD machine under the three copy codes that the program sets itself (runs 15 and 16) and up to "
                  "{p9_a_copy_max} under memcpy (run 14), {q_x_rng} for one copy code at a time where the Intel effect shows, and no Intel effect at some places"),
                 ("a prefetch request removes the Intel effect", "it removes {q_i_pf_cut_lo} or more. At the place with the largest effect {q_i_pf_stay} stays"),
                 ("all of the difference lies in the row loop", "the timer interval holds the prepare step too. Correct: it lies in the first timer interval")]
    nw = lambda n: P7.WORD.get(n, str(n))
    # Update 10: the predictions of the second test of item 3 (design note, part 3) join the list when that test is complete.
    E10 = D.get("p10") or {}
    pr10 = G.load_text("part10").predictions(E10) if E10.get("state") == "done" else []
    fail10 = [("Second test of item 3: " + a[0].lower() + a[1:], "failed. Result: " + b) for a, b, c in pr10 if c == "failed"]
    failed += fail10
    # Update 11: the predictions of the capture on the Intel CPU that failed. The capture session wrote them, and the main session read their outcomes.
    fail11 = G.load_text("part11").failed_predictions(D.get("p11") or {}, I)
    failed += fail11
    n_tests = nw(3 + (1 if pr10 else 0) + (1 if fail11 else 0))
    if E10.get("ny"):
        withdrawn.append(("the \"nightly-like\" placement, the name of the design note of 2026-12-04 for the setting with the places of the probe build",
                          "the nightly build has other places (T {aq_ny_T}, S {aq_ny_S}, P {aq_ny_P}, O {aq_ny_O}, read from stored register samples). The setting "
                          "holds the places of the probe build"))
    n_fail = sum(1 for a, b in failed if b.startswith("failed"))
    n_tests_int = 3 + (1 if pr10 else 0) + (1 if fail11 else 0)
    not_failed = [(i + 1, b.split(".")[0]) for i, (a, b) in enumerate(failed) if not b.startswith("failed")]
    N.put("p9_tests", str(n_tests_int), "page9", "the list \"Failed predictions of the last %s tests\": count of the tests that its title names" % n_tests)
    N.put("p9_fail", str(n_fail), "page9", "the same list: count of the items with the word \"failed\" (%d items, %s)" % (
        len(failed), " and ".join("item %d %s" % x for x in not_failed) or "all failed"))
    N.put("p9_withdrawn", str(len(withdrawn)), "page9", "the list \"Withdrawn statements of earlier versions of this page or of the record\": count of the items")
    none10 = ""
    if pr10 and not fail10:
        held10, open10 = sum(1 for a, b, c in pr10 if c == "held"), sum(1 for a, b, c in pr10 if c == "no result yet")
        none10 = "The second test of item 3 has no item in this list. None of its %d predictions failed: %d held%s (section 5, My predictions of the second test " \
                 "against its results). " % (len(pr10), held10, (", and %d %s no result yet" % (open10, "has" if open10 == 1 else "have")) if open10 else "")
    wn = [nw(n_fail).capitalize() + " predictions of the last " + n_tests + " tests failed: the Intel effect vanished with one extra 4 KiB "
          "array where it was to grow, the AMD mean under ordinary stores stayed below " + x3 + ", the Intel effect under the new copy codes did not stay below " +
          x4 + ", and with the place of the second array set the threads do not agree, the AMD delay changes by {q_a_span_x} over the places, and the newer lab copy "
          "lies {q5_z_a} standard errors from the one before it on the AMD machine" + (
              (", and %s of the second test of item 3" % ("%d predictions" % len(fail10) if len(fail10) > 1 else "one prediction")) if fail10 else "") + (
              (", and %s of the capture on the Intel CPU." % ("%d predictions" % len(fail11) if len(fail11) > 1 else "one prediction")) if fail11 else "."),
          str(len(withdrawn)) + " statements of earlier versions are withdrawn, among them \"8 to 31 times smaller\", a prefetch request that \"removes it on both "
          "CPUs\", \"the same kind of delay\", and a proved difference \"covered for the size\"."]
    D["f9_new"] = [
        "Failed predictions of the last " + n_tests + " tests (cache ways, control of the copy load, place of the query row source" + (
            ", second test of item 3" if pr10 else "") + (", capture on the Intel CPU" if fail11 else "") + "). " + none10 + " ".join(
            "(%d) %s: %s." % (i + 1, a, b) for i, (a, b) in enumerate(failed)) + " The expectations Q1, Q3 and Q5 on the Intel machine held. The expectations stand "
        "word for word in the design rows of the record (section 7).",
        "Values outside the ranges written before the runs. The swapped pair on the AMD machine: {a13_swap} (range {a13_swap_rule}). The lab copy kvmini4.load4 with "
        "no extra array: {c_a14_p0_2} on the AMD machine (range {c_pv_rule_a}) and {c_i9_p0_2} on the Intel machine (range {c_pv_rule_i}).",
        "One expectation held in part. Under load the offsets 768 to 1,280 stayed near zero ({c_amd_R_near} under reading threads, {c_amd_C_near} under the copy "
        "threads). The offsets 1,408 and 1,536 rose ({c_amd_R_up} and {c_amd_C_up}). The expectation (768 to 1,600 near zero) did not say that.",
        "Withdrawn statements of earlier versions of this page or of the record, each with its reason. " + " ".join(
            "(%d) \"%s\": %s." % (i + 1, a, b) for i, (a, b) in enumerate(withdrawn)) + " [[SNC:9|Corrections of earlier state rows]] holds more withdrawn or "
        "corrected statements of the record, for example three of the row of 02:33. This list does not count them."]
    p1.append('<section class="item"><h2>Wrong predictions and withdrawn statements (every case with its reason: part 2, section 9)</h2><p>%s</p></section>' % f1(
        " ".join(wn)))

    # ---- open points and what waits for jhan --------------------------------------------------------------------------
    # A later read of the two kernel values, from the record row of the release of the machine slot.
    kv_later = record_remarks(rows, r"^Kernel values at the release", "State of delphi-3b35 at the release of the machine slot")
    kv_m = re.search(r"kernel\.perf_event_paranoid = (\d+) and kernel\.perf_event_max_sample_rate = (\d+)", kv_later[0][2]) if kv_later else None
    kv_t = re.search(r"Read on the machine at (\d{4}-\d\d-\d\d) (\d\d:\d\d):\d\d UTC", next(
        (d for w, h, d in rows if "State of delphi-3b35 at the release of the machine slot" in h), ""))
    p11_mod = G.load_text("part11")
    p11_mod.KERNEL_LATER = (
        " They were read again on %s at %s UTC, at the release of the machine slot of the second test of item 3: %s and %s." % (
            kv_t.group(1), kv_t.group(2), kv_m.group(1), "{:,}".format(int(kv_m.group(2)))) if kv_m and kv_t else "")
    D["f11_new"] = [
        p11_mod.kernel_values(D.get("p11") or {}) if (D.get("p11") or {}).get("state") in ("done", "problems") else
        "The capture on the Intel CPU waits for <code>{sysctl}</code> on delphi-3b35 (back to {paranoid_after} after it). The setting holds for the whole machine while "
        "it is on, and another account uses the machine. The state to capture is known: other cores copy memory, W at 2,560 against 1,088, the source of the query "
        "rows at 1,088 (with the effect) and at 2,816 (where the effect lies inside {q_i_zero_us}).",
        "The C program on a second AMD machine (andoria-11) waits for your word. It would show whether the size of the AMD effect belongs to andoria-07, which "
        "reads {mb07_both} of memory for each socket where andoria-11 reads {mb11_both}.",
        "All 72 cores of the Intel socket (another account uses cores of it). From our 48 cores the Intel visit slows {p8_il_m1} under reading threads and "
        "{c_i_fill_m1} under threads that only write with ordinary stores. The AMD states with the largest delays slow it {c_a11_read6_m1} and {c_a11_fill3_m1}. So these two kinds of load are "
        "not tried at the AMD level on the Intel machine.",
        "Next tests that need no input (not started). (1) A scan of W at several places of the second array on the Intel machine (est. 10 minutes of machine time). "
        "It would show how the place of W and the place of the second array act together. (2) A probe of the memory read time on the lab CPUs under the copy loads on both machines, est. 1 "
        "hour (the first hypothesis of finding 2). (3) The split of the cache groups on the AMD machine under the copy with ordinary stores, est. 1 hour: which "
        "cache group gets the delay, and whether it follows the CPUs or the memory slice (the program has a switch for the memory order). (4) A match of the row "
        "loop time, est. 1 hour. Without load threads the Intel row loop takes {c_row_x_none} as long as the AMD row loop, and the record rows of the tests with a "
        "slowed row loop show that the AMD delay without load threads shrinks when the row loop is slowed. This is not tried under the copy load."]
    b = ["Run <code>{sysctl}</code> on delphi-3b35 for the capture on the Intel CPU (back to {paranoid_after} after it). The setting holds for the whole machine "
         "while it is on, and another account uses the machine. The state to capture is known (part 2, section 11).",
         "Say whether the C program may run on a second AMD machine (andoria-11). It would show whether the size of the AMD effect belongs to andoria-07, which "
         "reads {mb07_both} of memory for each socket where andoria-11 reads {mb11_both}.",
         "Name a machine with root on an AMD CPU for the prefetcher test, or say that this test is not wanted.",
         "Say whether a test may use all 72 cores of the Intel socket (another account uses cores of it). From our 48 cores the visit slows {c_i_read_m1} under "
         "reading threads and {c_i_fill_m1} under ordinary stores, against {c_a11_read6_m1} and {c_a11_fill3_m1} in the AMD states with the largest delays.",
         "Next tests that need no input (not started, part 2 section 11): W at several places of the second array on the Intel CPU (est. 10 minutes), the "
         "memory read time under copy loads, the cache group with the delay under ordinary stores (AMD), a match of the row loop time (est. 1 "
         "hour each).",
         "Decide (part 2, section 11): the machine rule for andoria-07, the files left on the test machines, the republishing of the old page, two more runs."]
    p1.append('<section class="item waits"><h2>Open points and what waits for jhan</h2>%s</section>' % li(f1(x) for x in b if x))
    # Update 8: the texts of part 1 after the final check. The code above still runs, because part 2 prints what it leaves in D.
    P8 = G.load_text("part8")
    del p1[i0_8:]
    used1[:] = u0_8
    p1.extend(P8.part1(I, N, D, G, f1, {"ref": ref, "li": li, "mini": mini, "quote": quote, "ask_cut": ask_cut, "st1": st1, "st3": st3, "opens": opens, "cond": cond,
                                         "qn": qn, "WORDS": WORDS, "kc": kc, "kci": kci, "items": items, "KEEP3": KEEP3, "con2": con2, "n_fail": n_fail,
                                         "n_withdrawn": len(withdrawn), "n_tests": n_tests, "n_listed": len(failed), "not_failed": not_failed}))
    p1.append('<div class="endpart" role="separator">End of part 1</div>')
    p1[head_at] = '<header><h1>%s</h1><p class="meta">%s</p></header>' % (G.esc(H1), f1(
        "Made {made} from the stored read-outs. A missing read-out shows as \"pending\" or \"no read-out yet\". Part 2 is the record." +
        (" Newer data exist that the texts of part 1 do not use yet: see the note at the top of part 2." if G.WARNINGS else "")))
    p1.append("</div>")

    # ================================================= part 2 =======================================================
    p2 = ['<div class="parthead"><h2>Part 2: the investigation record</h2><p>%s</p></div>' % f2(
        "Every check of the five items in time order, the tables behind the figures, the load of each machine before each run block, the wrong predictions "
        "and errors, what was not run, and the references. Times are UTC and come from the state rows of the record" + ref(1) + ".")]
    # The print of part 1 keeps the words list folded, so its printed copy stands here. It shows in print only.
    p2.append('<section class="printonly"><p><b>Words used here</b> (the list of part 1, which the print keeps folded there)</p><ul>%s</ul></section>' % "".join(
        "<li><b>%s</b>: %s</li>" % (G.esc(a), G.esc(f2(b))) for a, b in WORDS))
    if G.WARNINGS:
        p2.append('<section class="warn"><h3>Newer data that the texts do not use yet</h3>%s</section>' % li(G.esc(w) for w in G.WARNINGS))

    # ---- the checks in time order ---------------------------------------------------------------------------------
    checks = [
        ("delphi-3b35, read-only look", "4", "Read-only look at the Intel machine.", "The counter setting <code>kernel.perf_event_paranoid</code> was {paranoid}: the perf tool is closed."),
        ("kvhello built and smoke-tested", "5", "The test program was built and tested on the agent machine.", "Source and scripts are in the task folder" + ref(8) + "."),
        ("delphi-3b35 (Intel CPU), kvhello chain 1", "5", "Chain 1 on the Intel CPU: levels 0 to 3, all arrays moved together, 16 and 48 threads, three page sizes.",
         "{hi_scans} scans, {hi_slow} slow settings. Highest setting {hi_max_big} on large pages and {hi_max_4k} on 4 KiB pages."),
        ("jhan's answers to three questions", "2, 4", "jhan answered three questions.", "Machine for the AMD runs: andoria-07. Command for the counters of delphi-3b35: <code>{sysctl}</code>. The pick of item 2."),
        ("plain-english skill edited", "2", "The bad sentence and the pick were added to the skill under Rule 1.", "Both copies are equal. A backup exists" + ref(9) + "."),
        ("andoria-07 (AMD CPU), kvhello chain 1", "5", "Chain 1 on the AMD CPU: the same scans as on the Intel CPU.",
         "48 threads on large pages: level 0 {h1a_L0_rng}, level 1 {h1a_L1_rng} ({h1a_L1_slow} slow settings), level 2 {h1a_L2_rng} ({h1a_L2_slow}), level 3 {h1a_L3_rng} ({h1a_L3_slow})."),
        ("andoria-07, kvhello chain 2", "5", "Chain 2, 48 threads: repeats, far walk, prefetch request, 1 and 4 threads, smaller kv areas, arrays on the stack and the heap.",
         "Level 1 with the request: {p8_L1_rng} (without: {r2_L1_rng}). 1 thread: {t1_L1_rng} and {t1_L2_rng}. Level 3 with the far walk: {d211_L3_rng}, {d211_L3_slow} slow settings. "
         "Level 3 with the far walk and the exp results in W: {d211x_rng}, {d211x_slow} slow settings at {d211x_slow_at}."),
        ("counter chain ended: read-out of both levels", "4", "Counter chain 1 on kvhello, levels 1 and 2, 48 threads.",
         "Cycles in which the oldest operation waits for load data, for each 1,000 stores: {c1_wait_slow} at offset {c1_slow_off} against {c1_wait_fast} at {c1_fast_off}. "
         "Misses of the first-level TLB: {c1_tlb} at every offset."),
        ("andoria-07, sample chain on kvhello", "4", "Sample chain 1 on kvhello, levels 1 to 3, 48 threads.",
         "{ibs_captures} captures, {ibs_n} sampled K-row loads, {ibs_tlb} with a TLB miss. The miss share of the K-row loads differs by {ibs_spread} at most between two offsets of one level."),
        ("Old report page regenerated", "2", "The old page was regenerated on disk with the pick.", "{rec_pages_old} printed pages, layout rule kept. Not republished. {rec_other_uses} other uses of the label remain."),
        ("kvhello chain 3 (single-array scans)", "5", "Chain 3, 48 threads: S alone and Q alone at level 2, W alone at level 3.",
         "Level 2: S alone {s2_rng}, Q alone {q2_rng}. Level 3, W alone: {w48_rng}, {w48_slow} slow settings."),
        ("queue `fq` runs on delphi-3b35", "1, 3", "The queue of the items 1 and 3 was started on the Intel CPU.",
         "{fq_runs_total} run lines: {fq_runs_ref} reference runs, {fq_runs_p1} runs of the base build and the fix build, {fq_runs_p2} runs of the probe build. "
         "{fq_runs_done} have an end marker now. Est. end {fq_est_end}."),
        ("kvhello chain 3b ended", "5", "Chain 3b: level 3 with the far walk, 16 threads, 48 threads on all cache groups, and the 71 CPUs that tron uses.",
         "All arrays together: {sp48_rng} with 48 threads and {e71_rng} with 71. W alone with 48 threads: {w48sp_rng}. No slow setting."),
        ("kvhello chain 3c ended", "5", "Chain 3c, 48 threads: steps added one by one to level 2, S alone moved.",
         "Level 2: {f0f_rng}. With the softmax step: {f1f_rng}. With the softmax step and the V sums: {f3f_rng}. So the V sums remove the effect of the simple row loop."),
        ("kvhello chain 3d ended", "5", "Chain 3d: level 3 with 12, 24 and 36 threads (1, 2 and 3 for each cache group).",
         "W alone: {w12_rng} with 12 threads, {w24_rng} with 24 threads (slow at {w24_slow_at}), {w36_rng} with 36 threads (mean interval {w36_ci}). "
         "All arrays together with 24 threads: {a24_rng}."),
        ("kvhello chain 3e ended", "5", "Chain 3e, 24 threads: repeat, prefetch request, Q alone, S alone, W alone with S and Q at 512, 4 threads for each of 6 groups, layout of tron main.",
         "Repeat of W alone: {w24r_rng}, slow at {w24r_slow_at}, correlation {w24_corr}. With the request: {w24p_rng}. Q alone: {q24_rng}. S alone: {s24_rng}, slow at {s24_slow_at}. "
         "W alone with S and Q at 512: {w24s512_rng}, slow at {w24s512_slow_at}. 4 for each group: {six4_rng}. Layout of tron main, repeat: {a24r_rng}."),
        ("counter and sample chain 2 on kvhello (24 threads): result", "4, 5", "Counter chain 2 and sample chain 2 at W = {slow_w} (slow) and {fast_w} (fast), 24 threads.",
         "Visit {c2_visit} ({c2_visit_pct}). Cycles {c2_cycles_pct}. Data reads that missed the second-level cache {c2_l2miss}. Later blocks: {i2_later_runs_slow} of the K-row loads "
         "missed the first-level cache at the slow setting, {i2_later_runs_fast} at the fast one. First block: {i2_first_slow} against {i2_first_fast}."),
        ("kvhello chain 3f: result", "5", "Chain 3f, 24 threads: one step of level 3 taken out for each scan, and the layout of tron main with the request.",
         "W alone without the result update: {w24f3f_rng}, slow at {w24f3f_slow_at}. Without the V sums and the result update: {w24f1f_rng}. Without the build of Q: slow at {w24f77_slow_at}. "
         "Without the fill of S: slow at {w24f7b_slow_at}. Layout of tron main with the request: {a24p_rng}. Third run without it: {a24r3_rng}."),
        ("kvhello chain 3g (map): result", "5", "Chain 3g: a map of 16 scans, one for each offset of S and Q, W over 64 offsets.",
         "{map_with_slow} of {map_scans} scans have slow settings. The mean is {map_dist_rng} where W lies {map_dist_at} bytes above S, and {map_gap_rng} at {map_gap_at}. "
         "W at {map_band_at} is {map_band_rng} fast. Distance and offset of W together explain {map_explained} of the variance of the map."),
        ("kvhello chain 3h (scratch row moved): result", "5", "Chain 3h: the scratch row of the V sums moved to 0, 2,048 and 3,072 (it lies at 1,024 in the other scans).",
         "W alone: {scr0_rng} (slow at {scr0_slow_at}), {scr2048_rng} (slow at {scr2048_slow_at}), {scr3072_rng} ({scr3072_slow} slow settings). "
         "Layout of tron main with the scratch row at 3,072: {scr3072a_rng}."),
        ("kvhello chain 3i (memory kind", "4, 5", "Chain 3i: one change for each scan against the base. The page kind of the kv memory, the size of the kv area, the kind of the "
         "small arrays, and the walk.",
         "Anonymous 1 GiB pages: {mh1g_rng}, slow at {mh1g_slow_at}. Arrays on the stack: {pstack_rng}. On the heap: {pheap_rng}. Visits in block order: {near_rng}, slow at "
         "{near_slow_at}. Area of 32 MiB for each thread: {b1024_rng}. Area of 8 MiB: {b256_rng}. 4 KiB pages: {m4k_rng} (mean interval {m4k_ci}). Transparent huge pages: "
         "{mthp_rng} ({thp_share} of the mapping on 2 MiB pages)."),
        ("the short program kvmini", "5", "The short program kvmini: three builds, and the {km_sections} sections of the run script for each build.",
         "Build 1: {kb1_pcts}. Build 2: {kb2_pcts}. Build 3: {km_pcts} ({km_ns}), control {km_control}, with the request {km_req}, 1 thread {km_t1}, 12 threads {km_t12}, "
         "48 threads {km_t48}. Load average before the runs of build 3: {km_load}."),
        ("sorted by small array", "4, 5", "Desk work: the samples of sample chain 2 sorted by the small array that each access touched.",
         "Stores into W that missed the first-level cache: {arr_w_st_slow} at the slow setting against {arr_w_st_fast} at the fast one. Stores into S: {arr_s_st_slow} against "
         "{arr_s_st_fast}."),
        ("design of the second set of kvmini runs", "5", "Design of the second set of kvmini runs, written before the run: the final build, a scan over the offsets of W, lab "
         "builds, and the reverse write order of W.", "The predictions and the rule for the lab builds stand in the state row" + ref(1) + "."),
        ("kvmini4 started", "5", "The second set of kvmini runs on andoria-07: {kmf_sections} sections of {kmf_programs} programs in {kmf_secs}.",
         "Final build: {kmf_pcts}. Scan of {kscan_n} offsets of W: {kscan_rng}. Lab builds: {klab_rng} ({klab_runs} runs). Reverse write order: {kwrev_pcts}. Load average "
         "before the start: {kmf_load} (1, 5 and 15 minutes)."),
        ("Cache geometry of andoria-07", "4", "The cache geometry of the AMD machine was read from sysfs.",
         "First-level data cache: {geo_l1}. One way holds {geo_way}. The Intel machine, read after its queue: {geo_l1_intel}."),
        ("Positive control for the TLB columns", "4", "Positive control of the sample read-out: sample chain 2 repeated with the K and V rows on 4 KiB pages.",
         "{ctl_k_l1} of {ctl_k_n} K-row loads missed the first-level TLB, and {ctl_k_l2} also the second-level TLB. Row 0 of a 4 KiB page: {ctl_row0_l1}. The {ctl_1g_caps} "
         "captures on 1 GiB pages: {ctl_1g_l1}."),
        ("Counter chain 4 result", "4", "Counter chain 4 on kvhello (level 3): all {c4_classes} hardware prefetcher classes, W at the slow and at the fast offset, {c4_runs} runs.",
         "Requests that went to memory, all classes: {c4_mem} for each 1,000 stores ({c4_mem_pct}). Largest fall of a class: {c4_mem_low}. Requests that found the line in the "
         "second-level cache rise in {c4_up_n} classes: {c4_up}. Data reads that missed the second-level cache: {c4_rdblk_pct}."),
        ("Design of the decoy test", "5", "Design of the decoy test of kvmini, written before the run.",
         "The rule: the build without a decoy pass must show {dec_rule}. If it does not, the runs say nothing" + ref(1) + "."),
        ("Decoy test result", "5", "The decoy test of kvmini: {dec_runs_all} runs of 5 builds with {dec_lo_threads} and with {dec_hi_threads} threads.",
         "{dec_lo_threads} threads: the build without a decoy pass shows {dec_f0_lo}, so these runs are void by the rule. {dec_hi_threads} threads, difference of the row loop "
         "between the two places of the real W: no decoy pass {dec_f0_hi}; decoy pass after the real step {dec_aF_hi} (decoy array at the fast place) and {dec_aS_hi} (slow "
         "place); decoy pass before the real step {dec_bF_hi} and {dec_bS_hi}."),
        ("Chain 4 result", "5", "Chain 4: kvhello with tron's exact step after the row loop (level 4), tron's per-row code (level 5) and jobs (level 6), {h4_scans} scans.",
         "Level 4, W alone: correlation with tron's scan {h4_corr}, slow at {h4_slow}, highest {h4_max}. Level 5: {h5_corr}. Level 6: {h6_corr}, highest {h6_max}. All arrays "
         "together, level 4: slow at {h4all_slow}."),
        ("Chain 4b result", "5", "Chain 4b: {h4b_scans} conditions of level 4, W alone over {h4b_sets} offsets.",
         "Highest value: 1 thread {h4b_yt1_max}, 2 threads in one cache group {h4b_yt2_max}, 12 threads {h4b_yt12_max}, 24 threads {h4b_ref_max}, 48 threads {h4b_yt48_max}, "
         "96 threads {h4b_yt96_max}, with the prefetch request {h4b_yP8_max}, 4 KiB pages {h4b_y4k_max}, transparent huge pages {h4b_ythp_max}, 32 MiB {h4b_yb1024_max}, "
         "8 MiB {h4b_yb256_max}."),
        ("Level 4 capture result", "4, 5", "Capture of kvhello level 4: IBS samples and counters, W at {i5_slow_w} (slow) against {i5_fast_w} (fast), 24 threads.",
         "K-row loads that missed the first-level cache: {i5_all_runs_slow} against {i5_all_runs_fast}. Later three blocks: {i5_later_rng_slow} against {i5_later_rng_fast}. "
         "TLB misses: {i5_tlb}. Visit {c5_visit} ({c5_visit1_pct}). Requests of the hardware prefetcher that went to memory: {c5_mem_pct}."),
        ("Intel queue fq result", "1, 3", "The queue on the Intel CPU ended: {fq_runs_done} of {fq_runs_total} runs.",
         "Item 1: {fq_noloss_n} of {fq_cmp_n} comparisons show no loss of the size that counts. Undecided: {fq_open_n}. Item 3: the layer time shows no difference of "
         "the size that counts in " + ("all {fq2_n} comparisons" if N.get("fq2_layer_same_n") == N.get("fq2_n") else "{fq2_layer_same_n} of {fq2_n} comparisons") +
         ". {p8_fq2_off_n} of them compare the slow offset with the fast offset, and {p8_fq2_req_n} compare runs with and without the prefetch request. Decode rate: "
         "{fq2_rate_same_n} comparisons show no difference of the size that counts, and {fq2_rate_open_n} are undecided."),
        ("delphi-3b35, read-only look after the queue", "4", "Read-only look at the Intel machine after the queue.",
         "Counter setting: {paranoid_after}, so the capture on the Intel CPU did not run. {intel_cpu}. First-level data cache {geo_l1_intel}."),
        ("the short program of the level 4 form shows the delay", "5", "The short program kvmini4 ({km4_lines} lines) on andoria-07.",
         "Default pair {km4_pcts}. Scan of {km4_scan_n} offsets {km4_scan_rng}. With the prefetch request {km4_req}. 1 thread {km4_t1}, 12 threads {km4_t12}, 48 threads {km4_t48}."),
        ("kvmini4 scan against tron's scan", "5", "Desk read-out: the scan of kvmini4 against tron's scan and against kvhello level 4.",
         "Correlation {km4_corr} with the loop ticks of tron's scan, {km4_corr_h4} with kvhello level 4."),
        ("Intel mirror of kvhello chain 4, worker's read-out", "5", "The mirror of chain 4 on the Intel CPU: the same binary, {h4i_scans} scans.",
         "Level 4, W alone, {h4i_threads} threads: {h4i_rng}, {h4i_slow_n} slow settings. All scans: {h4i_slow_all} slow settings. Median visit {h4i_median}."),
        ("Rate test result", "5", "First rate test on andoria-07: busy work in registers after every K row, {rt1_runs} runs.",
         "Control {rt1_24_ctl_ns}. At {rt1_24_d32_x} the row loop time {rt1_24_d32_share} of the control difference is left, at {rt1_24_d64_x} {rt1_24_d64_share}."),
        ("Fewer query rows on the AMD CPU, validity result", "5", "Builds of kvmini4 with 16, 8 and 4 query rows on andoria-07.",
         "Valid probes by the rule: the builds with {qr_valid} query rows ({qr_amd_16_pcts}, {qr_amd_8_pcts} and {qr_amd_4_pcts})."),
        ("Matched-rate test, both machines", "5", "The builds with 16 to 1 query rows on both machines.",
         "AMD CPU: {qr_amd_rng} for the valid builds, {qr_amd_2_pcts} with 2 query rows, {qr_amd_1_pcts} with 1. Intel CPU: every value inside {qr_intel_maxabs}."),
        ("Second rate test result", "5", "Second rate test on andoria-07: busy work after the dot products of every query row, {rt2_runs} runs.",
         "{rt2_24_d4_share} of the control difference at {rt2_24_d4_x} the row loop time, {rt2_24_d6_share} at {rt2_24_d6_x}, {rt2_24_d8_share} at {rt2_24_d8_x}."),
        ("Result of run6", "5", "Runs of kvmini4 on andoria-07 with one value for each thread: run 6 (this row) and the later runs. Files: {pt_files}.",
         "Usual list of 24 threads, one value for each section of this kind: {pt_usual_A} for the threads on the first CPU half, {pt_usual_B} on the second half. "
         "Section 7 has every section of the files."),
    ]
    cap_md = I.text("capture_record_amd") or ""
    cap_rows = re.findall(r"^\| (\d{4}-\d\d-\d\d \d\d:\d\d) \| (.*) \|\s*$", cap_md, re.M)
    cap_start = next((w for w, t in cap_rows if "Capture queue started" in t), None)
    def corr_note(*phrases):
        """The points of the corrections row of the record that name the state rows with these title phrases (matched by
        the row time) or that start with the phrase itself: one paragraph, word for word."""
        keys = []
        for ph in phrases:
            tm = G.row_time(rows, ph)
            keys.append(tm[-5:] if tm else ph)
        hits = [(n, x) for _, _, items in D.get("corrections") or [] for n, x in items if any(k in x.split(": ", 1)[0] for k in keys)]
        if not hits:
            return ""
        return "<p>The record corrected statements of this part later%s. Word for word: %s</p>" % (ref(1), " ".join("<q>(%d) %s</q>" % (n, G.md_inline(x)) for n, x in hits))

    def time_key(t):
        m = re.search(r"(\d{4}-\d\d-\d\d)\D*?(\d\d:\d\d)", t)
        return m.groups() if m else ("9999", t)

    U = part2_updates(I, N, D, G, f2, ref, rows, corr_note)
    checks = checks + U["checks"] + U["p8"]["checks"]
    trs = []
    for phrase, item, what, result in checks:
        trs.append([when(phrase).split(" (")[0], item, f2(what), f2(result)])
    newest = max([G.row_time(rows, c[0]) or "" for c in checks] + [""])
    for r_when, r_what, _ in rows:
        if newest and r_when > newest and re.search(r"^Result of|^CORRECTIONS|\bresult\b", r_what):
            trs.append([G.esc(r_when), "", "A newer state row of the record. This page has no check row for it. Its title, word for word:", "<q>%s</q>" % G.md_inline(r_what)])
    if D.get("kc_a"):
        trs.append([G.esc(cap_start or "time not found in the capture record"), "4", f2("The capture on tron on andoria-07: build E (a probe build, local commit <code>311138e0c6</code>), {kc_a_runs_side} runs at each "
                    "offset, counters and IBS samples at the instructions that read the K rows" + ref(12) + "."),
                    f2("K-row loads that missed the first-level cache: {kc_a_slow_miss} at the slow offset against {kc_a_fast_miss}. First-level TLB: {kc_a_slow_tlb_n} against "
                       "{kc_a_fast_tlb_n}. Decode rate {kc_a_rate_pct}. {kc_a_problems} problems in the read-out.")])
    trs.sort(key=lambda r: time_key(r[0]))
    p2.append('<section><h2>1. Every check in time order</h2><p>%s</p><div class="rec">%s</div></section>' % (
        f2("One row for each check. The time is the time of its state row in the record. A check without a result here is listed under \"What was not run\"."),
        G.table(["Time (UTC)", "Item", "What was done", "Result"], trs, num_from=99)))

    # ---- sources of the numbers of part 1 -------------------------------------------------------------------------
    def run_keys(key, how):
        """The read-out keys of the numbered runs of the lab program that a how-text names, for the machine of its first key."""
        m = re.search(r"_(intel|amd)$", key)
        if not m or not re.match(r"(load\d|kvmini4)_run\d+_", key):
            return []
        nums = []
        for g in re.finditer(r"\bruns? (\d+(?:(?:, | and | to )(?:run )?\d+)*)", how):
            r = re.match(r"(\d+) to (\d+)$", g.group(1))
            nums += list(range(int(r.group(1)), int(r.group(2)) + 1)) if r else [int(x) for x in re.findall(r"\d+", g.group(1))]
        return [k for n in dict.fromkeys(nums) for k in sorted(I.spec) if re.match(r"(load\d|kvmini4)_run%d_%s$" % (n, m.group(1)), k)]

    src = []
    for name in used1:
        key, how = N.how[name]
        more = [k for k in dict.fromkeys(re.findall(r"\(([a-z0-9_]+)\)", how) + run_keys(key, how)) if k != key and k in I.spec and I.path(k)]
        src.append([G.esc(str(N[name])), " and ".join(G.code(I.name(k)) for k in [key] + more) if key in I.spec else G.esc(G.PAGE_KEYS.get(key, key)), G.esc(how)])
    p2.append('<section><h2>2. Where the numbers of part 1 come from</h2><p>%s</p><div class="src">%s</div></section>' % (
        f2("In the order of first use. Settings of the runs that part 1 names have no row (the user counts, the prefetch distance of 8 rows, the number of "
           "passes). The labels inside the two figures of part 1 are drawn from the same read-outs. The same list is in the file "
           "<code>report-part1-numbers.tsv</code> beside the page."),
        G.table(["Number as part 1 prints it", "Read-out file", "Field or calculation"], src, num_from=99)))

    # ---- item 1 -----------------------------------------------------------------------------------------------------
    sec = ['<section><h2>3. Item 1: the prefetch fix on the Intel CPU</h2>', U["p8"]["s3"]]
    sec.append("<p>%s</p>" % f2(
        "The rule of the read-out, fixed before the first run" + ref(2) + ": a difference is fix minus base in percent of the base run. Layer time: \"no loss of the size that counts\" "
        "when the upper end of the interval lies below {t_layer}, \"loss\" when the whole interval lies above it, \"undecided\" in every other case. Decode rate: the same with {t_rate}. "
        "The interval is the mean plus and minus {factor_8} times the standard deviation of the {fq_pairs} pair differences. A word is valid only when every pair is complete "
        "and the three reference runs span less than the yardstick of the layer time. The record and the read-out file write \"no loss of the yardstick size\" for the "
        "first word and \"open\" for the third."))
    sec.append(G.figure(G.chart_fix(D), f2({"pending": "No result yet. A row fills when its {fq_pairs} pairs are complete.",
                                            "noisy": "The intervals are shown, but no word of the rule is valid in a noisy queue."}.get(
                                                st1, U["p8"]["fig4_take"] or "The word of the rule stands at the right of each row.")), f2(
        "Figure 4. Fix build minus base build on the Intel CPU. Dot: mean. Bar: interval of the rule. Shaded: the loss side of each yardstick. The word at the right of each row is the read-out by the rule. Source" + ref(2) + ".")))
    sec.append("<h3>Read-out of the queue (state: %s)</h3>%s" % (G.esc(D["fq_state"] if D["fq_state"] != "none" else "no read-out yet"), G.table_fix(D) + corr_note("Item 1 wording")))
    q3 = record_remarks(rows, r"^Prediction|^Limits of the test", "Intel queue fq result")
    if q3:
        sec.append("<p>%s</p>%s" % (f2("The predictions and the limits of the queue, word for word from the record" + ref(1) + ":"), li("<q>%s</q>" % G.md_inline(x[2]) for x in q3)))
    sec.append("<h3>Desk check of the base build and the fix build</h3>%s" % G.table_desk(D))
    sec.append("<p>%s</p>" % f2(
        "Both builds keep the work arrays at one offset (measured: {pos_base_s} and {pos_fix_s}), so no offset change is mixed into the comparison" + ref(3) + "."))
    sec.append("<p>%s</p>" % f2(
        "Earlier test on the Intel CPU with AMX off" + ref(4) + ": the request in the probe build at the fast offset changed the layer time by {t10i_T_us} with 4 users "
        "({t10i_T_pairs} pairs) and by {t10i_X_us} with 16 users ({t10i_X_pairs} pairs)."))
    sec.append("<p>%s</p>" % f2(
        "The fix is a proposal and is not merged. Its draft asks for addresses behind the K rows for the last 8 tokens of a kv block. The corrected form is not built" + ref(10) + "."))
    sec.append(U["s3"])
    sec.append("</section>")
    p2.append("".join(sec))

    # ---- item 2 -----------------------------------------------------------------------------------------------------
    p2.append('<section><h2>4. Item 2: the wording</h2>' + U["p8"]["s4"] + '%s</section>' % li([
        f2("The sentence of the old page: \"the test behind this finding is exploring (4 rounds on one AMD machine: it describes and does not prove).\""),
        f2("jhan's pick: \"{pick}\""),
        f2("The skill file " + G.code(I.name("skill")) + " holds both under Rule 1. The copy in <code>~/.codex/skills/plain-english</code> is equal. "
           "Backup: <code>~/workspace/ai-runs/skills-backup-20261203</code>" + ref(9) + "."),
        f2("The old page " + G.code(I.name("old_page")) + " was regenerated on disk. The published version was not changed" + ref(1) + "."),
    ]))

    # ---- item 3 -----------------------------------------------------------------------------------------------------
    sec = ['<section><h2>5. Item 3: AMX on</h2>', U["p8"]["s5"]]
    sec.append(G.figure(G.intervals_amx(D), f2("The three stored tests lie inside the band of the rule." + (
        " The rows of the new runs fill when the queue ends." if st3 == "pending" else " The new runs: the table below.")), f2(
        "Figure 5. Layer time differences on the Intel CPU with AMX on. Band: the range in which the rule finds no difference of the size that counts (±" + (("%.2f" % D["t_layer"]) if D["t_layer"] else "?") +
        " %). Source: stored tests" + ref(7) + " and the queue" + ref(2) + "."), legend=[("intel", "Intel CPU")]))
    sec.append("<h3>Stored tests of 2026-12-01</h3>%s" % G.table_amx(D))
    sec.append("<p>%s</p>" % f2("A stored scan of 2026-11-28 with AMX on gave {gscan_rng} at {gscan_n} glibc settings, a span of {gscan_span} of the mean" + ref(7) + "."
                                " Such a setting moves the whole stack of every worker thread, and the settings of the scan lie 512 bytes apart. So that scan moved the three stack arrays of the AMX code together "
                                "(T, S and O of the second test below), and it did not move the two other arrays. This reading rests on the memory layout of a thread: no "
                                "address was read in that scan. It ran the command-line tool with 8 users, not the server."))
    sec.append("<h3>New runs of the probe build with AMX on</h3>%s" % G.table_amx_new(D))
    sec.append(U["p10"]["html"])     # update 10: the second test of item 3 (the five work arrays of the AMX code)
    sec.append("</section>")
    p2.append("".join(sec))

    # ---- item 4 -----------------------------------------------------------------------------------------------------
    sec = ['<section><h2>6. Item 4: the captures</h2>', U["p8"]["s6"], U["s6_top"], U["s6_kcap"]]
    sec.append("<h3>All sources of K-row samples side by side</h3>%s" % G.table_marks(D))
    kc = D.get("kc_a")
    if kc:
        both = lambda side: " and ".join(sorted({G.f_int(v) for o in kc["offsets"][side] for v in o})) or "not found"
        sec.append("<h3>The capture on tron on andoria-07 (%s): what ran, and the K-row loads</h3>%s%s" % (G.esc(kc.get("day") or "day not found"), li([
            f2("What ran: build E, a probe build (local commit <code>311138e0c6</code>, not merged), as the server rinzler (binary " + G.code(kc.get("sha") or "?") +
               "), {kc_a_runs_side} runs at each side. Build E is not probe build Y (commit <code>8ea3868a3f</code>), the build that this page calls the probe "
               "build in section 5 (item 3). Slow side: both work arrays "
               "at offset " + both("slow") + ". Fast side: at offset " + both("fast") + ". Each run has four windows: two with counters, one with IBS samples that follow the "
               "operations, one with IBS samples that follow the cycles" + ref(12) + ". The read-out reports {kc_a_problems} problems."),
            f2("Decode rate in the two rounds without sampling: {kc_a_rate} ({kc_a_rate_pct}, slow against fast)."),
            f2("K-row loads in the window that follows the operations: {kc_a_slow_n} samples at the slow side and {kc_a_fast_n} at the fast side. Missed the first-level "
               "cache: {kc_a_slow_miss} against {kc_a_fast_miss} ({kc_a_miss_ratio}). Wait for the data of a cache miss, for each load: {kc_a_slow_wait} against "
               "{kc_a_fast_wait}. Missed the first-level TLB: {kc_a_slow_tlb_n} against {kc_a_fast_tlb_n} ({kc_a_slow_tlb} against {kc_a_fast_tlb}). Missed the "
               "second-level TLB too: {kc_a_l2tlb}. TLB refill for each load: {kc_a_slow_tlbwait} against {kc_a_fast_tlbwait}."),
            f2("Every class of accesses that the read-out names is in the table. The first value of a pair is the slow side."),
        ]), G.table_kcap(D)))
        rules3 = re.findall(r"^- \*\*(T\d)\*\*: (.+)$", cap_md, re.M)
        verdict = re.search(r"The capture speaks against a TLB cause at these accesses if all three fail while the rate difference of\s+prediction 7 shows in the same runs\.", cap_md)
        tests = kc.get("tlb_tests") or []
        word = lambda t: "holds" if t in tests else "does not hold"
        top = max(kc["small"]) if kc.get("small") else None
        top_words = dict(G.KCAP_CLASSES).get(top[2], top[2]) if top else "no class found"
        sep_n = sum(1 for c in kc["tlb_counters"].values() if c["sep"])
        sec.append("<h3>The capture on tron: the rule for the TLB question, and its result</h3>%s" % li([
            "The capture record fixed the rule before the first run" + ref(12) + ". It supports a TLB cause if one of three tests holds at the slow side and not at the fast "
            "side. Word for word: " + (" ".join("<q>%s: %s</q>" % (G.esc(n), G.md_inline(t)) for n, t in rules3) or "the three lines were not found in the capture record.") +
            (" <q>%s</q>" % G.esc(" ".join(verdict.group(0).split())) if verdict else ""),
            f2("T1 " + word("T1") + ": {kc_a_slow_tlb} of the K-row loads missed the first-level TLB at the slow side, and {kc_a_fast_tlb} at the fast side."),
            f2("T2 " + word("T2") + ": the highest share of a small-array class at the slow side is {kc_a_t2} (" + top_words + ": {kc_a_t2_n}). The share is higher at the slow "
               "side. It stays below the limit of 1 %, and it rests on few samples."),
            f2("T3 " + word("T3") + ": the {kc_a_t3_n} TLB counters have a ratio of {kc_a_t3_rng} (slow divided by fast). The values of the two sides do not overlap for " +
               str(sep_n) + " of them."),
            f2("The decode rate was " + ("lower" if kc.get("rate_lower") else "not lower") + " at the slow side in the same runs ({kc_a_rate_pct}). " +
               ("So, by the rule, the capture speaks against a TLB cause at these accesses." if not tests and kc.get("rate_lower") else
                "So the rule does not give the reading \"against a TLB cause\".")),
            f2("What differs between the sides: the first-level cache misses of the K-row loads and their wait (above). Two counters, for each million bf16 operations: data "
               "reads that missed the second-level cache changed by {kc_a_rdblk_pct} ({kc_a_rdblk_sep}), and requests of the L1 stride prefetcher that hit the second-level "
               "cache changed by {kc_a_stride_pct} ({kc_a_stride_sep}; est.: this counter ran {kc_a_stride_counted} of the window, and perf scaled its count)."),
            "Not shown on this page: the tables by block of 16 K rows and by cache line, the window that follows the cycles, and the cycles for each generated token. They are "
            "in the text read-out" + ref(12) + ". The capture record lists 8 predictions. This page checks the rule for the TLB question and none of the 8 predictions.",
        ]))
        sec.append("<h3>The capture on tron: counters</h3>%s" % G.table_kcap_counters(D))
        pred = (D.get("kc_verdict") or {}).get("pred") or {}
        why_fail = {1: "Prediction 1 fails by its size: the ratio of the miss shares is {kc_p1_ratio}, and the prediction said {kc_p1_range}. The direction is as predicted.",
                    4: "Prediction 4 fails for one class: the stores that fill the score array missed the first-level TLB in {kc_a_t2} of the samples ({kc_a_t2_n}). This is "
                       "the small TLB difference of part 1.",
                    7: "Prediction 7 fails by its size: the decode rate is {kc_a_rate_pct} lower, and the prediction said {kc_p7_range}.",
                    8: "Prediction 8 fails as written: the sample windows of the two sides lie at different tokens. The context is {kc_p8_ctx} shorter at the slow side. So the "
                       "cycle count for each token does not compare equal work."}
        other = [n for n, w in sorted(pred.items()) if w == "fails" and n not in why_fail]
        if other:
            G.warn("The capture on tron: prediction %s fails, and section 6 has no sentence on its reason." % ", ".join(str(n) for n in other))
        sec.append("<h3>The capture on tron: the 8 predictions of the capture record</h3><p>%s</p>%s%s" % (f2(
            "The predictions were fixed before the first run" + ref(12) + ". {kc_pred_hold} of {kc_pred_n} hold. The numbers {kc_pred_fail_list} fail."),
            li(f2(why_fail[n]) for n in sorted(why_fail) if pred.get(n) == "fails"), G.table_kcap_pred(D)))
        cannot = re.search(r"What the capture cannot say about the TLB:\n\n((?:- .*\n(?:  .*\n)*)+)", cap_md)
        if cannot:
            sec.append("<h3>What the capture cannot say about the TLB (capture record, word for word)</h3><blockquote>%s</blockquote>" % li(
                G.md_inline(G.esc(re.sub(r"\s+", " ", x.strip()))) for x in re.split(r"^- ", cannot.group(1), flags=re.M) if x.strip()))
    sec.append("<h3>Stored tron samples of 2026-11-29, K-row loads by the level that delivered the data</h3>%s" % G.table_krow(D))
    sec.append("<p>%s</p>" % f2(
        "In these samples the slow offset is 512 and the fast offset is 3,968, not 2,304. The record of this task gives the two offsets for andoria-07" + ref(1) +
        ". The record of the capture on the Intel CPU gives them for both machines (its section 1)[[REF11]]. "
        "The record of this task gives {rec_miss_slow} and {rec_miss_fast} for the miss share of andoria-07" + ref(1) + ". The generator counts every load whose level is not the "
        "first-level cache and gets {a07_slow_miss} and {a07_fast_miss}. The difference is the loads that also missed the first-level TLB."))
    sec.append("<h3>The score array moved by whole pages (root-cause work, 2026-12-01)</h3>%s" % G.table_page_shift(D))
    sec.append("<p>%s</p>" % f2(
        "The record row gives the layer time difference in us. The result text gives the layer period of the decode steps in ticks: {ps_ticks}, which is {ps_ticks_us}" + ref(5) + ". "
        "These are two timers of the same runs. The run files hold no layer time, so the us values of the record row could not be computed again at the desk."))
    sec.append("<h3>Counter chain 2 on kvhello: level 3, 24 threads, W at the slow and at the fast offset</h3>%s" % G.table_counters(D, "L3b"))
    sec.append("<h3>Sample chain 2 on kvhello: K-row loads by block, V-row loads</h3>%s" % G.table_samples2(D))
    sec.append("<h3>Sample chain 2 sorted by small array (desk work on the stored samples)</h3><p>%s</p>%s" % (f2(
        "The same four captures, with every sampled access sorted by the array that it touched" + ref(8) + ". At the slow setting more stores into W missed the first-level "
        "cache: {arr_w_st_slow} against {arr_w_st_fast}. Fewer stores into S missed it: {arr_s_st_slow} against {arr_s_st_fast}. Loads from S: {arr_s_ld_slow} against "
        "{arr_s_ld_fast}. Stores into Q: {arr_q_st_slow} against {arr_q_st_fast}. Reading of the record, not tested by these samples: the place of W relative to S decides "
        "which of the two arrays loses its lines from the first-level cache between two uses" + ref(1) + ". The lab builds of kvmini tested whether that cache state of W is "
        "the cause of the late K rows (section 7)."), G.table_arrays(D)))
    x5 = (((D.get("km") or {}).get("final") or {}).get("lab") or {}).get("kvmini.x5")
    if D.get("i5"):
        sec.append("<h3>The capture of the plain C program at level 4 (W at tron's slow and fast place)</h3>%s%s%s%s%s" % (li([
            f2("Setting: binary kvhello.h4, level 4, 24 threads (2 for each cache group), W at {i5_slow_w} (slow) against {i5_fast_w} (fast). {i5_captures} captures with "
               "{i5_n} sampled K-row loads" + ref(8) + "."),
            f2("K-row loads that missed the first-level cache: {i5_all_runs_slow} (slow) against {i5_all_runs_fast} (fast). First block of 16 rows: {i5_first_runs_slow} against "
               "{i5_first_runs_fast}. Later three blocks: {i5_later_rng_slow} against {i5_later_rng_fast} ({i5_later_ratio}). Of the misses in the later blocks "
               "{i5_later_l2_slow} against {i5_later_l2_fast} also missed the second-level cache. Their mean wait was {i5_later_wait_slow} against {i5_later_wait_fast}."),
            f2("TLB misses of the K-row loads: {i5_tlb} in every capture. Counter of first-level TLB misses for each 1,000 stores: {c5_tlb}."),
            f2("Counters for each 1,000 stores, slow against fast: visit {c5_visit} ({c5_visit1_pct}); cycles {c5_cycles} ({c5_cycles_pct}); cycles in which the oldest "
               "operation waits for load data {c5_wait} ({c5_wait_pct}); data reads that missed the second-level cache {c5_l2miss} ({c5_l2miss_x})."),
            f2("Requests of the hardware prefetcher that went to memory, all classes: {c5_mem} ({c5_mem_pct}). The three largest classes that fall: {c5_mem_falls}. Requests that found the line "
               "in the second-level cache: {c5_hit_pct}. Classes with a separated rise of 1.2 times or more: {c5_up}."),
            f2("Stores that missed the first-level cache, by array: W {arr5_w_st_slow} against {arr5_w_st_fast}; Q {arr5_q_st_slow} against {arr5_q_st_fast}; S "
               "{arr5_s_st_slow} against {arr5_s_st_fast}; other stores {arr5_o_st_slow} against {arr5_o_st_fast}. V-row loads: {arr5_v_ld_slow} against {arr5_v_ld_fast}."),
            f2("Same signature as the capture on tron: more K-row loads miss the first-level cache at the slow place, most of the extra misses also miss the second-level "
               "cache, and no TLB difference shows."),
            (f2("Counter-observation: the stores into W miss the first-level cache more often at the slow place. This difference is not the cause by itself. In the level 3 "
                "form the delay stayed when the whole first-level cache content was replaced after the softmax step, so that W was out of the first-level cache at both "
                "places (kvmini build x5: {kx5_pcts}).") if x5 else ""),
            f2("Not shown: that the extra requests of the hardware prefetcher cause the late K rows. The counters and the delay move together. No test here changes one without the other."),
        ]), G.table_samples2(D, "L4"), G.table_pf(D, "c5"), G.table_counters(D, "L4"), G.table_arrays(D, "arrays5")))
    reading = record_remarks(rows, r"^Reading, not tested", "Counter chain 4 result")
    sec.append("<h3>Counter chain 4 on kvhello: all 8 prefetcher classes, level 3, W at the slow and at the fast offset</h3>" + corr_note("Counter chain 4 result") + "%s%s" % (li([
        f2("{c4_runs} runs, {c4_problems} with a counter problem. Visit {c4_visit_pct} at the slow offset" + ref(8) + "."),
        f2("No class stops. Requests that went to memory, all classes: {c4_mem} for each 1,000 stores ({c4_mem_pct}). The class with the most requests to memory: "
           "{c4_mem_top}. The largest fall of a class: {c4_mem_low}."),
        f2("Requests that found the line in the second-level cache: {c4_hit_pct}. {c4_up_n} classes rise by 1.2 times or more: {c4_up}."),
        f2("Data reads that missed the second-level cache: {c4_rdblk_pct}."),
        ("The record adds, word for word" + ref(1) + ": " + " ".join("<q>%s</q>" % G.md_inline(G.esc(r[2])) for r in reading)) if reading else "",
    ]), G.table_pf(D, "c4")))
    sec.append("<h3>Positive control: can the sample read-out see a TLB miss?</h3>%s%s" % (li([
        f2("The same setting as sample chain 2 (level 3, 24 threads), with the K and V rows on 4 KiB pages: {ctl_k_l1} of {ctl_k_n} sampled K-row loads missed the "
           "first-level TLB, and {ctl_k_l2} also the second-level TLB. In the first block of 16 rows: {ctl_b0_l1}. In row 0 of a 4 KiB page: {ctl_row0_l1} and "
           "{ctl_row0_l2}. V-row loads: {ctl_v_l1}" + ref(8) + "."),
        f2("The {ctl_1g_caps} captures with 1 GiB pages show {ctl_1g_l1} in these fields ({ctl_1g_n} K-row loads). So the read-out can see a TLB miss, and with 1 GiB pages "
           "there is none."),
    ]), G.table_tlbctl(D)))
    geo = record_remarks(rows, r".", "Cache geometry of andoria-07")
    sec.append("<h3>Cache geometry of the AMD machine</h3>%s" % li([
        ("State row of the record, word for word" + ref(1) + ": " + " ".join("<q>%s</q>" % G.md_inline(G.esc(r[2])) for r in geo)) if geo else "No state row found.",
        f2("So one way of the first-level data cache holds {geo_way}. Lines with the same offset inside a 4 KiB page share one set."),
        f2("The Intel machine, read after its queue: {intel_cpu}. First-level data cache {geo_l1_intel}, one way holds {geo_way_intel}. Second-level cache {intel_l2}. "
           "Third-level cache {intel_l3}" + ref(15) + "."),
    ]))
    sec.append("<h3>Counter chain 1 on kvhello: level 1, 48 threads</h3>%s" % G.table_counters(D, "L1"))
    sec.append("<h3>Counter chain 1 on kvhello: level 2, 48 threads</h3>%s" % G.table_counters(D, "L2"))
    sec.append("<h3>Sample chain 1 on kvhello: levels 1 to 3, 48 threads</h3>%s" % G.table_samples(D))
    def scan_row(label, x):
        if not x:
            return [label] + [G.NO_READOUT] * 5
        r = x["r"]
        return [label, G.f_num(r["ref_tot_ns"]), G.f_rng(r["min_pct"], r["max_pct"]), "±%.2f" % r["mean_ci_pct"], G.ranges(x["slow"]), G.code(x["tag"])]
    pg = [scan_row("1 GiB pages from a file, run 1", D.get("w24")), scan_row("1 GiB pages from a file, repeat", D.get("w24r")),
          scan_row("anonymous 1 GiB pages", D.get("mh1g")),
          scan_row(f2("transparent huge pages ({thp_share} of the mapping on 2 MiB pages, the rest on 4 KiB pages)"), D.get("mthp")), scan_row("4 KiB pages", D.get("m4k"))]
    sec.append("<h3>The page-size test of the simple program (chain 3i): the third piece against the TLB reading</h3><p>%s</p>%s%s" % (
        f2("kvhello level 3, 24 threads, far walk. W alone is moved, S and Q stay at 2,304. Only the page kind of the kv memory differs between the rows" + ref(8) + "."),
        G.table(["Page kind of the kv memory", "Median visit, ns", "Lowest and highest setting of W", "Mean interval, %", "Slow settings of W", "Scan"], pg),
        li([f2("The effect is there on 1 GiB pages of both kinds. The samples of sample chain 2 were taken on 1 GiB pages from a file: {i2_tlb} TLB misses in {i2_n} sampled "
               "K-row loads. So the effect does not need TLB misses of the K rows."),
            f2("On 4 KiB pages no setting is slow. The interval of that scan is wide ({m4k_ci}), so a smaller effect can hide in it."),
            f2("The scan on transparent huge pages is a mix of two page sizes. It is not a clean test of 2 MiB pages."),
            f2("Not measured: the TLB misses of the scans on 4 KiB pages and on transparent huge pages. Both counter chains and both sample chains ran on 1 GiB pages from a file.")])))
    vb = D.get("vendor_stride")
    rule = G.quote_rule(I.path("rules_global"), "Change no kernel setting and no CPU register there.") if I.path("rules_global") else None
    sec.append("<h3>Hypothesis on the hardware prefetchers, and the test that would decide it</h3>%s" % li([
        f2("Measured, counter chain 2, events for each 1,000 stores, slow place against fast place of W: requests of the L1 stride prefetcher that hit the second-level cache "
           "{c2_stride} ({c2_stride_pct}). Requests of the L1 stream prefetcher that missed the second-level and the third-level cache {c2_stream} ({c2_stream_pct}). Cache lines "
           "that the hardware prefetchers fetched from memory {c2_pfmem} ({c2_pfmem_pct})" + ref(8) + "." +
           (" The capture on tron shows the same direction for the first of these counters: {kc_a_stride_pct} ({kc_a_stride_sep}; est., see above)" + ref(12) + "." if kc else "")),
        f2("Hypothesis, not tested: the softmax pass leaves a state in the hardware prefetchers that makes the K-row requests of the next row loop less timely. One "
           "possible form of such a state: a table of a prefetcher compares only a part of the address, so that the accesses of the softmax step and of the row loop can "
           "match in that table when the small arrays lie at certain offsets."),
        f2("What supports it, without proving it. (1) The delay stays when the whole first-level cache content is replaced after the softmax step (kvmini build x5). (2) "
           "With {dec_hi_threads} threads the delay follows the softmax pass that ran last (decoy test, section 7). (3) Prefetcher classes change their request counts: at "
           "level 3 {c4_up}, with {c4_mem_pct} requests that reach memory; at level 4 {c5_up}, with {c5_mem_pct}."),
        f2("What is not shown: that these extra requests cause the late K rows. The counts and the delay move together in every capture. No test changed one of them alone."),
        f2("The test that would decide it: switch single prefetchers off and repeat the run of the plain C program at level 4 or of kvmini ({km_secs} for its "
           "{km_sections} sections). The register is MSR C000_0108. For the L1 stride prefetcher: {msr_stride_bit}. If the difference between the two places of W stays "
           "with a prefetcher off, the hypothesis is rejected for that prefetcher.") +
        (" The AMD register reference says, word for word: <q>%s</q> (%s)%s." % (G.esc(vb[1]), G.esc(vb[2]), ref(14)) if vb else " The stored text of the register reference was not found."),
        f2("Not done. The test needs root on an AMD machine. andoria-07 gives no root. On andoria-b1a3 the rule says: ") +
        ("<q>%s</q> (%s)." % (G.esc(rule), G.code(G.show_path(I.path("rules_global")))) if rule else "no CPU register may be changed."),
    ]))
    sec.append(U["s6_more"])
    P11 = G.load_text("part11")
    s11i = P11.part2(I, N, D, G, f2, li, "[[REF11]]", ref(12))      # the capture on the Intel CPU has its own reference, appended below
    sec.append("<h3>The capture on the Intel CPU</h3>%s" % (s11i or li([
        f2("delphi-3b35: " + ("a read-out exists (" + G.code(I.name("tron_capture_intel")) + "). Figure 17 and its table show its K-row loads." if D.get("kc_i") else
           "no read-out yet. The capture needs the command <code>{sysctl}</code> and the end of the queue. The path " + G.code(I.name("tron_capture_intel")) +
           " is a placeholder. The reader expects the layout of the AMD read-out, so the first Intel read-out may need a change of the generator.")),
    ] + ([] if kc else [f2("andoria-07: no read-out yet. The capture runs the probe build twice at each side and reads counters and IBS samples at the instructions that read "
                           "the K rows. Its predictions and its rule for the TLB question were fixed before the first run" + ref(12) + ".")]))))
    sec.append("</section>")
    p2.append("".join(sec))

    # ---- item 5 -----------------------------------------------------------------------------------------------------
    sec = ['<section><h2>7. Item 5: the hello-world program</h2>', U["p8"]["s7"]]
    sec.append("<p>%s</p>" % U["s7_intro"])
    sec.append("<p>%s</p>" % U["s7_note"])
    sec.append(U["s7_top"])
    qrow = lambda title, pattern: " ".join("<q>%s</q>" % G.md_inline(x[2]) for x in record_remarks(rows, pattern, title)) or "no sentence found in the record."
    sec.append("<h3>The short program kvmini4 (level 4 form): its first output file</h3>" + corr_note("the short program of the level 4 form shows the delay") + "%s%s" % (li([
        f2("kvmini4 is one C file of {km4_lines} lines" + ref(13) + ". It runs the visit of kvhello level 4 in {km4_threads} threads: the row loop over {h4_rows} K rows, then the "
           "softmax step and the V sums with tron's memory accesses. It runs W at two offsets in the order slow, fast, fast, slow and prints the difference of the visit time."),
        f2("Default pair, W at {km4_slow_w} against {km4_fast_w}, S and Q at {km4_s_off}: visit {km4_pcts} (standard error {km4_se_rng}). Row loop {km4_row_ns}. Softmax step "
           "with the V sums {km4_smv_ns}."),
        f2("Scan of {km4_scan_n} offsets of W against {km4_fast_w}: {km4_scan_rng}, above +1.0 % at {km4_scan_high}. Correlation with the loop ticks of tron's scan {km4_corr}, "
           "with the visit curve of kvhello level 4 {km4_corr_h4}."),
        f2("Other sections of the file: prefetch request 8 rows ahead {km4_req}. 1 thread {km4_t1}. 12 threads {km4_t12}. 48 threads {km4_t48}. Load average before the "
           "start: {km4_load}."),
    ]), G.table_km_file(km4)))
    src4 = I.text("kvmini4_src")
    pre4, shown4, missing4 = G.code_excerpt(src4, [(r"void batch\(worker_t", 41), (r"/\* 2\. The softmax step", 36)]) if src4 else (None, 0, "the source file")
    if pre4:
        sec.append("<h3>The function batch() in kvmini4.c: the row loop and the start of the softmax step</h3><p>%s</p>%s" % (f2(
            "The function batch() holds the visits of one thread. Its first lines place the small arrays. Part 0 sets the stack slots that tron sets for every kv block. "
            "Part 1 is the row loop. It reads the K rows and stores one score into S for each dot product. It never touches W. Part 2 is the softmax step. It writes the exp "
            "results into W and updates the V sums. " + str(shown4) + " of the {km4_lines} lines are shown, with the line numbers of the file" + ref(13) + "."), pre4))
    else:
        G.warn("The code of kvmini4.c could not be cut: the marker %s was not found." % missing4)
    sec.append(U["s7_code_note"])
    pts8 = G.md_numbered(D["record_md"], "What step d of level 3 did differently from tron")
    sec.append("<h3>Chain 4: the long program kvhello with tron's exact step after the row loop</h3>" + corr_note("Chain 4 result") + "%s" % li([
        f2("Design, fixed before the run" + ref(1) + ": level 4 of kvhello makes tron's exact memory accesses in the step after the row loop. Level 5 adds tron's code for each "
           "row. Level 6 runs the visits as jobs with a gap of {h6_gap}. Rule: a correlation of {h4_rule_like} or more between the row loop part and tron's scan counts as "
           "\"like tron\", and a correlation below {h4_rule_none} as \"no relation\"."),
        f2("Level 4, W alone, {h4_threads} threads, {h4_sets} offsets: correlation {h4_corr} with the loop ticks of tron's scan over the {h4_common} common offsets. Level 3 "
           "had {h3_corr}. Slow settings: {h4_slow_n}, at {h4_slow}. Highest value {h4_max} at {h4_max_at}. Median visit {h4_median}."),
        f2("Limits of the {h4_corr}: {h4_corr_layer} against tron's layer time. {h4_spear} as a rank correlation. {h4_corr_out} over the {h4_out_n} offsets outside tron's slow "
           "range ({tron_slow_rng}). No shift of the kvhello curve by a multiple of {es_step} comes above {h4_shift}."),
        f2("Not like tron: a second peak at {h4_peak2_at} ({h4_peak2} against the median of its scan). tron's own scan at {p8_es_at} lies {es_peak2} above the median of "
           "its {p9_es_n} offsets, and {p9_es_beside} above its rows beside {ld_fast_w} ({p9_es_beside_at}). With all three arrays moved together the program is slow at {h4all_slow} "
           "(highest {h4all_max}), so the rule for the layout of tron main fails as it is written. In job mode the first visit of a job is slow too: {h6_first_slow} slow "
           "settings for the first visit, {h6_later_slow} for the later visits."),
        f2("The later levels: level 5 {h5_corr} (highest {h5_max}). Level 6 {h6_corr} (highest {h6_max}). tron's stack form {hstack_corr} (highest {hstack_max}). The layer "
           "time of level 6 spreads over {h6_layer_rng}. That spread was not checked, and it is not used as a result."),
    ]))
    if pts8:
        sec.append("<p>%s</p><ol>%s</ol>" % (f2("What the step after the row loop did differently from tron at level 3, word for word from the record" + ref(1) + ". Level 4 "
                                              "removes these differences:"), "".join("<li>%s</li>" % G.md_inline(x) for x in pts8)))
    sec.append(G.figure(G.chart_h4(D, G.W), f2("Level 4 follows tron's curve at the slow offsets {tron_slow_rng}. Level 3 does not. The second peak is in the program only."), f2(
        "Figure 6. Row loop time for each offset of the softmax array, against the median: tron's own scan of {es_day} ({es_machine}), kvhello level 4 and level 3 "
        "(andoria-07), and level 4 on the Intel CPU (delphi-3b35). Sources" + ref(5) + ref(8) + ".")))
    sec.append("<h3>Chain 4: the levels of the long program, and the values of Figure 6</h3>%s%s" % (G.table_h4_ladder(D), G.table_h4_curve(D)))
    sec.append("<h3>Chain 4b: the level 4 effect under other conditions</h3>" + corr_note("Chain 4b result") + "<p>%s</p>%s%s" % (f2(
        "{h4b_scans} scans of level 4 with W alone over {h4b_sets} offsets. One condition changes for each scan."), G.figure(G.chart_h4b(D), f2(
        "{h4b_none_slow} of the {h4b_scans} conditions have no slow setting."), f2(
        "Figure 7. Chain 4b: the highest visit time difference over the offsets of W for each condition, with the count of slow settings. Source" + ref(8) + ".")),
        G.table_h4b(D)))
    sec.append(U["s7_4b_note"])
    sec.append("<h3>The same binaries on the Intel CPU</h3>%s" % li([
        f2("kvhello level 4, W alone, {h4i_threads} threads on delphi-3b35: {h4i_rng} over {h4i_sets} offsets (mean interval {h4i_ci}), {h4i_slow_n} slow settings. Median "
           "visit {h4i_median}. That is {h4i_visit_x} the time of the AMD CPU ({h4_median})."),
        f2("All {h4i_scans} scans of the mirror of chain 4: {h4i_slow_all} slow settings, highest value {h4i_max_all}. The correlation of the Intel curve with tron's scan is "
           "{h4i_corr}. The curve is flat, so this value carries no meaning."),
        f2("The earlier short program kvmini on the Intel CPU: {kmi_pcts} ({kmi_runs} runs; AMD CPU {kmf_pcts}). Control {kmi_control}. 1 thread {kmi_t1}. 12 threads "
           "{kmi_t12}. 48 threads {kmi_t48}. Visit {kmi_visit}, {kmi_visit_x} the time of the AMD CPU."),
        "Placement and load, word for word from the record of the worker" + ref(1) + ": " + qrow("Matched-rate test on the Intel CPU, worker's additions", r"^Placement check|^Load look"),
        "Speed of the worker CPUs, word for word from the record: " + qrow("Speed of the worker CPUs of delphi-3b35", r"^Found in the scan files|^Why only four CPUs|^Meaning"),
        "One setting on the two fast CPUs, word for word from the record: " + qrow("Read-out per CPU group on the Intel CPU", r"^Exception|^Two repeats|^Cause of the exception|^This block"),
    ]))
    sec.append(U["s7_intel_note"])
    sec.append("<h3>Rate tests on the AMD CPU: busy work in registers slows the row loop</h3>%s%s" % (li([
        "Design of the first test, word for word from the record" + ref(1) + ": " + qrow("Rate test, design fixed before the run", r"^Test on the AMD CPU|^Measure of the rate|^Target point|^Predictions|^\(R2\)|^Between the two|^Control"),
        f2("First test: busy work after every K row, {rt1_runs} runs. Control with {km4_threads} threads: {rt1_24_ctl_ns} ({rt1_24_ctl_pct}), row loop {rt1_24_ctl_row}. At "
           "{rt1_24_d32_x} the row loop time: {rt1_24_d32_ns}, {rt1_24_d32_share} of the control difference. At {rt1_24_d64_x}: {rt1_24_d64_ns}, {rt1_24_d64_share}. The "
           "limit of prediction R1 was {rt_r1_limit}."),
        f2("First test with 48 threads: control {rt1_48_ctl_ns} ({rt1_48_ctl_pct}). At {rt1_48_d64_x} the row loop time {rt1_48_d64_share} of it is left, at {rt1_48_d128_x} "
           "{rt1_48_d128_share}, at {rt1_48_d256_x} {rt1_48_d256_share}."),
        f2("The control range that the design stated was {rt1_ctl_rule}. {rt1_ctl_inside} control value lies inside, and one lies above it ({rt1_ctl_above}). The reference "
           "runs of kvmini4 in the same file gave {rt1_ref_pct}."),
        "Design of the second test, word for word from the record: " + qrow("Second rate test, design fixed before the run", r"^Objection|^This form|^Predictions|^\(R2\)|^Control"),
        f2("Second test: busy work after the dot products of every query row, {rt2_runs} runs. With {km4_threads} threads: {rt2_24_d4_share} of the control difference at "
           "{rt2_24_d4_x} the row loop time, {rt2_24_d6_share} at {rt2_24_d6_x}, {rt2_24_d8_share} at {rt2_24_d8_x}. With 48 threads: {rt2_48_d8_share} at {rt2_48_d8_x}, "
           "{rt2_48_d16_share} at {rt2_48_d16_x}. Reference runs of kvmini4: {rt2_ref_pct}."),
        f2("For comparison: with 16 query rows the row loop of the Intel CPU takes {qr_intel16_x} the time of the AMD CPU ({qr_intel_16_row} against {qr_amd_16_row})."),
    ]), G.table_rate(D)))
    sec.append("<h3>Fewer query rows: the Intel CPU at the read rate of the AMD CPU</h3>" + corr_note("Fewer query rows on the AMD CPU, validity result", "Matched-rate test, both machines") + "%s%s" % (li([
        "Design and rules, word for word from the record" + ref(1) + ": " + qrow("Test of the Intel CPU at the read rate of the AMD CPU, design", r"^Idea|^With 8 query rows|^Rule|^Step 2|^Limits known"),
        f2("AMD CPU: the builds with {qr_valid} query rows are valid probes by the rule ({qr_rule_valid} or more in both runs): {qr_amd_16_pcts}, {qr_amd_8_pcts} and "
           "{qr_amd_4_pcts}. With 2 query rows: {qr_amd_2_pcts}. With 1: {qr_amd_1_pcts}."),
        f2("Intel CPU, the same binaries: every value of the file lies inside {qr_intel_maxabs} ({qr_intel_n} values, the largest is {qr_intel_max}). By the rule "
           "({qr_rule_none}) these values do not count as an effect. The test matched the row loop time of one thread. It did not match the load (limits below). Load average of the Intel machine before the block: {qr_intel_load}."),
        f2("Row loop time with W at the fast place, for 16, 8, 4, 2 and 1 query rows. AMD CPU: {qr_amd_16_row}, {qr_amd_8_row}, {qr_amd_4_row}, {qr_amd_2_row} and "
           "{qr_amd_1_row}. Intel CPU: {qr_intel_16_row}, {qr_intel_8_row}, {qr_intel_4_row}, {qr_intel_2_row} and {qr_intel_1_row}. The time of the AMD CPU does not fall in "
           "step with the number of dot products."),
        "Limit of this test, written by the main session after the runs, word for word from the record: " + qrow("Intel raw scans read per thread", r"^So on the Intel machine|^LIMIT that follows|^The matched-rate test matched"),
    ]), G.table_qrows(D)))
    sec.append(U["s7_qr"])
    if D.get("pt"):
        sec.append("<h3>Runs with one value for each thread: the two CPU halves of a socket</h3>%s%s<h3>The memory read test membw in the same files</h3>%s" % (li([
            f2("The lab copy kvmini4_pt prints one line for each thread. A CPU half is the first or the last 48 CPUs of one socket. Files: {pt_files}. The table gives the mean "
               "of the thread values for each half. The record computes its half values in another way, so the last digit can differ."),
            f2("Usual list of 24 threads, W at {km4_slow_w} against {km4_fast_w}: {pt_usual_A} for the threads on the first CPU half and {pt_usual_B} for the threads on the "
               "second half."),
            "Verdict and consequences of run 6, word for word from the record" + ref(1) + ": " + qrow("Result of run6", r"^VERDICT|^So the thread number|^MY EXPECTATION|^WHAT FOLLOWS|^NOT KNOWN"),
            "tron itself by CPU half, word for word from the record: " + qrow("tron itself, split by CPU half", r"^So in tron|^This agrees"),
        ]), G.table_pt(D), G.table_membw(D)))
    sec.append("<h3>Observations without an explanation</h3>%s" % li([
        f2("The second peak at {h4_peak2_at} is in the C programs only: {h4_peak2} in kvhello against the median of its scan, where tron's scan at {p8_es_at} lies "
           "{es_peak2} above the median of its {p9_es_n} offsets. Against its rows beside {ld_fast_w} tron's row loop is {p9_es_beside} slower there, and {p9_es_slowest} slower at "
           "its two slowest offsets ({p9_es_slowest_at})."),
        f2("With 48 threads the softmax step with the V sums differs between the two places of W as well as the row loop (tables of kvmini4 above, sections with 48 threads)."),
        f2("With all {h4b_yt96_threads} cores of the socket busy the highest difference of chain 4b is {h4b_yt96_max}."),
        f2("The layer time of level 6 spreads over {h6_layer_rng}. It was not checked."),
    ]))
    KM = D.get("kvmini") or {}
    b3f = ((D.get("km") or {}).get("b3") or {}).get("file") or {}
    sec.append("<h3>The short program kvmini (level 3 form): the delay shows again, with another offset rule</h3>%s" % li([
        f2("kvmini is the short form of the test program kvhello" + ref(13) + ". The record says that it has no options beyond the CPU list, the two offsets of W and the distance "
           "of the prefetch request" + ref(1) + ". For each visit it runs the row loop and the softmax step with the V sums. It runs the two settings in the order slow, fast, "
           "fast, slow for {km_rounds} rounds and prints the difference of the visit time."),
        f2("Result of build 3 with {km_threads} threads (2 for each cache group), W at {km_slow_w} against {km_fast_w}, S and Q at {km_s_off}: visit {km_pcts} ({km_ns}; standard "
           "error {km_se_rng}). Row loop {km_row} ({km_row_pct}). Softmax step with the V sums {km_smv2}."),
        f2("Controls of build 3: W at {km_fast_w} on both sides {km_control}. Prefetch request 8 rows ahead {km_req}. 1 thread {km_t1}. 12 threads as 1 for each cache group "
           "{km_t12}."),
        f2("48 threads on 48 neighbouring CPUs: {km_t48}. Here the softmax step differs ({km_t48_smv}) and the row loop differs by {km_t48_row_pct}. This is another effect "
           "than the one of the 24 threads. It has no explanation yet."),
        f2("Load of andoria-07 before the runs of build 3: load average {km_load}. Section 8 has the look files of the three builds."),
    ]))
    causes = record_remarks(rows, r"^Cause: ", "the short program kvmini")
    sec.append("<h3>Two of the three builds failed</h3>%s" % li([
        f2("Build 1 showed {kb1_pcts}. Its softmax step with the V sums took {kb1_smv}. Build 2 showed {kb2_pcts}. Its step took {kb2_smv}. In build 3 the step takes {km_smv}."),
        "The record names the cause for each of the two builds, word for word" + ref(1) + ": " + (" ".join("<q>%s</q>" % G.md_inline(c[2]) for c in causes) or "no sentence found in the record."),
        f2("The finding in it: one extra store and load of a stack slot for each V pair row removes the effect. So the effect depends on the exact memory accesses of the step "
           "that follows the row loop."),
    ]))
    src = I.text("kvmini_src")
    pre, shown, missing = G.code_excerpt(src, [
        (r"void batch\(", r"float \*scr = place"), (r"/\* 1\. The row loop", r"^    \}\s*$"), (r"/\* 2\. The softmax step", 3),
        (r"_mm512_store_ps\(e, e0\);", r"_mm512_store_ps\(e \+ 48, e3\);"), (r"__m512 t0 = _mm512_setzero_ps\(\)", r"^      \}\s*$")]) if src else (None, 0, "the source file")
    if pre:
        sec.append("<h3>The two loops of the function batch() in kvmini.c</h3><p>%s</p>%s" % (f2(
            "The function batch() holds the visits of one thread. Its first lines place the four small arrays: S, Q, W and the scratch row. Loop 1 is the row loop. It reads "
            "the K rows and stores one score into S for each dot product. It never touches W. Loop 2 is the softmax step. It writes the exp results into W and builds the 8 "
            "V sums in the variables t0 to t7. " + str(shown) + " lines of the {kmini_lines} lines are shown, with the line numbers of the file" + ref(13) + "."), pre))
        sec.append("<p>%s</p>" % G.esc(
            "The file is shown in its state at the time this page was made. The binary of build 3 (%s) is not the binary in the task folder now (%s). The main session "
            "reports that only comments and the text of a warning changed between the two. This page cannot check that: no earlier copy of the source is stored." % (
                b3f.get("sha") or "not found", KM.get("final_sha") or "not found")))
    else:
        G.warn("The code of kvmini.c could not be cut: the marker %s was not found." % missing)
        sec.append("<h3>The two loops of the function batch() in kvmini.c</h3><p>%s</p>" % G.esc("The excerpt could not be cut from the file: a marker was not found (%s)." % missing))
    sec.append("<h3>Every run of kvmini</h3>%s" % G.table_kvmini(D, I))
    sec.append("<h3>Second set of kvmini runs: the final build, a scan, lab builds, and the reverse row order</h3>" + corr_note("the final kvmini build confirms the delay") + "%s%s%s" % (li([
        f2("Final build of kvmini, W at {km_slow_w} against {km_fast_w}: {kmf_pcts}. Row loop {kmf_row_ns}. Softmax step with the V sums {kmf_smv_ns}."),
        f2("Scan of {kscan_n} offsets of W against {kscan_ref}: {kscan_rng}, above +1.0 % at {kscan_high_at} ({kscan_high_rng}). Correlation with the two W-alone scans of "
           "kvhello level 3: {kscan_corr}. The design row predicted a higher correlation (section 9)."),
        f2("Lab builds, 2 runs each. Read every line of W after the softmax step in rising order: {kx1_pcts}. In falling order: {kx3_pcts}. Read every line of S: {kx4_pcts}. "
           "Replace the whole content of the first-level cache: {kx5_pcts} (row loop {kx5_row_ns}). Flush every line of W from all caches: {kx2_pcts} (row loop {kx2_row_ns}, "
           "softmax step with the V sums {kx2_smv_ns})."),
        f2("W rows written in falling order (build kvmini.wrev): {kwrev_pcts} (row loop {kwrev_row_ns}). Its scan: {kwscan_rng}, with {kwscan_neg} offsets below 0. At the "
           "multiples of 256 bytes: {kwscan_even}. At the other offsets: {kwscan_odd}."),
        "Two predictions failed, word for word from the record" + ref(1) + ": " + qrow("the final kvmini build confirms the delay", r"^Predictions: I expected|^It did not|^So the carrier|^Not predicted"),
    ]), G.figure(G.chart_kscan(D), f2("The slow places move when the order of the rows changes."), f2(
        "Figure 8. Visit time against the visit time with W at {kscan_ref}, for {kscan_n} offsets of W: the final build of kvmini, the long program kvhello at the same "
        "settings, and the build that writes the rows of W in falling order. S lies at {kmini_s_off}, the scratch row at {kmini_scr_off}. Source" + ref(13) + ".")),
        G.table_klab(D)))
    sec.append("<h3>The decoy test of kvmini</h3>" + corr_note("Design of the decoy test", "Decoy test result") + "%s%s%s" % (li([
        "Design, word for word from the record" + ref(1) + ": " + qrow("Design of the decoy test", r"^Question|^Rule|^Prediction|^If "),
        f2("{dec_lo_threads} threads: the build without a decoy pass shows {dec_f0_lo}. The rule asked for {dec_rule}. So the runs with {dec_lo_threads} threads are void by "
           "the rule that was fixed before the run."),
        f2("{dec_hi_threads} threads, {dec_runs_hi} runs for each build, difference of the row loop between the two places of the real W. No decoy pass: {dec_f0_hi}. Decoy "
           "pass after the real step: {dec_aF_hi} with the decoy array at the fast place, {dec_aS_hi} at the slow place. Decoy pass before the real step: {dec_bF_hi} and "
           "{dec_bS_hi}."),
        f2("Observation with {dec_runs_hi} runs for each build: the delay follows the softmax pass that ran last. It is not a proof."),
    ]), G.table_decoy_grid(D), G.table_decoy(D)))
    sec.append("<h3>How the lead was found: the steps in time order</h3><p>%s</p>" % f2(
        "Every step is a scan of the long form kvhello with {scan_sets} settings and {scan_reps} repetitions. The rule was fixed before the first run: a setting is slow when its "
        "whole 97.5 % interval lies above +{scan_limit} of the median visit time, and fast when it lies below -{scan_limit}" + ref(8) + "."))
    sec.append("<ol>%s</ol>" % "".join("<li>%s</li>" % f2(x) for x in [
        "Levels 0 to 3 with 48 threads, all arrays moved together. The levels 1 and 2 (the row loop without the softmax step and the V sums) show an offset effect on the AMD CPU: "
        "{h1a_L1_rng} and {h1a_L2_rng}. Level 3 does not: {h1a_L3_rng}. The Intel CPU shows {h1i_L1_rng} at level 1 and {hi_slow} slow settings in {hi_scans} scans (Figure 9).",
        "Level 3 with the far walk and other thread counts: 48 threads on all cache groups {sp48_rng}, the 71 CPUs that tron uses {e71_rng}. No slow setting.",
        "Steps added to level 2 with 48 threads: the softmax step keeps the effect ({f1f_rng}), the V sums remove it ({f3f_rng}). With 48 threads level 0 takes {h1a_L0_ns} for each "
        "visit and level 2 takes {h1a_L2_ns}. Hypothesis of the record: with 48 threads the visit time is set by the memory supply, not by the work of the loop" + ref(1) + ".",
        "The lead: level 3 with 24 threads (2 for each cache group). W alone: {w24_rng}, slow at {w24_slow_at}. 12 threads: {w12_rng}. 36 threads: {w36_rng} with a mean interval of "
        "{w36_ci} (Figure 10). The record gives about {rec_tron_loop} for the row loop of one visit in tron" + ref(1) + ".",
        "What the lead depends on (Figures 11 and 12): the repeat gives the same curve (correlation {w24_corr}). A prefetch request 8 rows ahead removes the effect ({w24p_rng}), and "
        "the median visit falls from {w24r_ns} to {w24p_ns}. Q alone: {q24_rng}. S alone: {s24_rng}, slow at {s24_slow_at}. W alone with S and Q at 512: slow at {w24s512_slow_at}. "
        "24 threads as 4 for each of 6 groups: {six4_rng}. The layout of tron main: {lay_runs} runs, correlation {lay_corr_rng}, highest at {lay_peak_at} with {lay_peak_rng}, "
        "above +0.4 % at {lay_high_at}, below -0.2 % at {lay_low_at}, {lay_slow} slow settings.",
        "Block times of the row loop at W = {slow_w} against {fast_w} (repeat run): first block {blk_first_ns}, mean of the later three blocks {blk_later_ns}. With the request "
        "the later blocks take {blk_req_rng} at every offset.",
        "Counters and samples at the same two settings: section 6.",
        "Which steps the effect needs (Figure 13): it stays without the result update ({w24f3f_max}), without the build of Q ({w24f77_max}) and without the fill of S "
        "({w24f7b_max}). It goes without the V sums ({w24f1f_rng}). The layout of tron main with the request: {a24p_rng}.",
        "The map of chain 3g (Figures 14 and 15): {map_scans} scans, one for each offset of S and Q, {map_cells} placements, median visit {map_ns_rng}. {map_with_slow} scans have "
        "slow settings. Two parts add up and explain {map_explained} of the variance of the map (distance alone {map_explained_d}, offset of W alone {map_explained_w}). Part 1 "
        "follows S: the mean is {map_dist_rng} where W lies {map_dist_at} bytes above S, and {map_gap_rng} at {map_gap_at}. Part 2 stays at fixed offsets: W at {map_band_at} is "
        "{map_band_rng} fast.",
        "The open point of item 5. The record says that tron's own tests of 2026-12-01 showed the high level at the fixed offsets {rec_tron_fixed} of the softmax array, and no "
        "movement with the score array" + ref(1) + ref(5) + ". So the rule of slow places in the simple program differs from tron's rule. Reading of the record, not tested: the "
        "simple program keeps its scratch row and its result array at other places than tron keeps its small arrays. Chain 4 (tron's exact step and frame layout) is the test.",
        "The scratch row of the V sums moved (chain 3h). It lies at 1,024 in the other scans: slow at {w24r_slow_at}. At 0: slow at {scr0_slow_at}. At 2,048: slow at "
        "{scr2048_slow_at}. At 3,072: {scr3072_slow} slow settings at {scr3072_slow_at}. So the slow place {km_above} bytes above S ({km_slow_w}) stays in every scan, and W "
        "directly above the scratch row is slower too. The record says that the fast band is in all four scans" + ref(1) + ". What it is tied to is not found.",
        "Memory kind, area size, array kind and walk (chain 3i). The effect stays with anonymous 1 GiB pages ({mh1g_max}), with the small arrays on the stack ({pstack_max}) and "
        "on the heap ({pheap_max}). It is smaller with visits in block order ({near_max}). It is gone with an area of 32 MiB for each thread ({b1024_rng}) and of 8 MiB "
        "({b256_rng}), with 4 KiB pages ({m4k_rng}, mean interval {m4k_ci}) and in the scan on transparent huge pages ({mthp_rng}; {thp_share} of that mapping was on 2 MiB "
        "pages). Two predictions of the main session were wrong: that the effect stays with the area of 32 MiB, and that it stays with transparent huge pages (section 9).",
        "The short program kvmini (top of this section) repeats the lead with two fixed places of W.",
        ("Chain 4 (tron's exact step after the row loop) has a read-out: see the subsection \"Chain 4\" below. " if (D.get("h4") or {}).get("l4") else "No read-out yet: chain 4. ") +
        ("The Intel mirror of the scans has a read-out. " if D.get("h4i") or D.get("iw24") else "No read-out yet: the mirror of the scans on the Intel CPU. ") +
        ("kvmini has a read-out from the Intel CPU." if (D.get("km") or {}).get("intel") else "No read-out yet: kvmini on the Intel CPU."),
    ]))
    sec.append(G.figure(G.chart_ladder(D, G.W), f2("Levels 1 and 2 show an offset effect on the AMD CPU. On the Intel CPU the scans of these levels with all arrays moved together stay inside {h1i_L1_rng} and {h1i_L2_rng} (slow settings by the rule: {h1i_L1_slow} and {h1i_L2_slow}). Level 3 with 48 threads is flat on both."), f2(
        "Figure 9. Chain 1, 48 threads, 1 GiB pages, all arrays moved together, and level 2 with one array moved alone. Dashed: the rule of ±{scan_limit}."),
        legend=[("intel", "Intel CPU"), ("amd", "AMD CPU")]))
    sec.append(G.figure(G.chart_level3(D), f2("Only the scan with 24 threads has a narrow interval and slow settings by the rule for W alone."), f2(
        "Figure 10. Level 3 with the far walk on the AMD CPU, by thread count. The scans with 48 threads use neighbouring CPUs.")))
    sec.append(G.figure(G.chart_lead(D, G.W), f2(
        "Left: the place of W alone costs {w24_max2} at the slowest setting, and the request flattens the curve. Middle: the layout of tron main stays under the rule."), f2(
        "Figure 11. kvhello with 24 threads: visit time at each of 64 offsets (x, bytes) against the median setting (y). Dashed: ±{scan_limit}. Source: chains 3d to 3f" + ref(8) + "."),
        legend=[("amd", "AMD CPU, no prefetch request (one line for each run)"), ("req", "AMD CPU, prefetch request 8 rows ahead"), ("intel", "Intel CPU")]))
    sec.append(G.figure(G.chart_depends(D), f2("The slow places move when S moves. Q alone and the placement with 4 threads for each group show no slow setting."), f2(
        "Figure 12. Chain 3e, 24 threads, level 3 with the far walk.")))
    sec.append(G.figure(G.chart_steps(D), f2("The effect goes when the V sums are taken out, and when the prefetch request is added."), f2(
        "Figure 13. Chain 3f, 24 threads. One step of level 3 is taken out for each scan.")))
    sec.append(G.figure(G.chart_map(D), f2(
        "The slow places (red) follow S: they lie right of the framed cells, {map_dist_span} bytes above S. The fast band (blue) stays at W = {map_band_at} for every S."), f2(
        "Figure 14. Chain 3g: visit time for {map_cells} placements against the median setting of each row. Highest placement {map_max}, lowest {map_min}. Colour shows the sign "
        "here, not the CPU: every cell is a run on the AMD CPU. Source" + ref(8) + ".")))
    sec.append(G.figure(G.chart_map_means(D), f2(
        "Two parts add up: a part by the distance of W above S (left, two peaks), and a part by the offset of W (right, a fast band in the middle)."), f2(
        "Figure 15. The map of Figure 14 as means over the {map_scans} scans. Line: mean. Shade: lowest to highest scan. Together the two curves explain {map_explained} of the "
        "variance of the map.")))
    sec.append("<h3>Block times of the row loop</h3>%s" % G.table_blocks(D))
    sec.append("<h3>Chain 3g: the map of the W effect</h3>%s" % G.table_map(D))
    sec.append("<h3>Every scan on the AMD CPU (andoria-07)</h3>%s" % G.table_scans(D, "amd"))
    sec.append("<h3>Every scan on the Intel CPU (delphi-3b35)</h3>%s" % G.table_scans(D, "intel"))
    sec.append("</section>")
    p2.append("".join(sec))

    # ---- load ---------------------------------------------------------------------------------------------------------
    p2.append('<section><h2>8. Load of each machine before each run block</h2><p>%s</p>%s</section>' % (
        f2("delphi-3b35 is shared: another user holds the first half of its FPGA cards. The snapshots were taken before the queue. andoria-07 was looked at before each chain, "
           "and every run block of kvhello measured the CPU use directly before its start." + (
               " The queues of the second test of item 3 have snapshots in a short form. It gives the busy share of each CPU socket and of all CPUs, and no value for "
               "our CPUs alone. Our CPUs lie on socket 1. The time of such a row is the stamp in its file name. Section 5 gives the load that each run of these "
               "queues sampled before its start." if any(s.get("short") for s in D.get("snaps") or []) else "")), G.table_load(D) + U["s8"]))

    # ---- wrong predictions and errors -----------------------------------------------------------------------------
    wrong = record_remarks(rows, r"was wrong|is wrong|are wrong|not predicted|wrong for|no prediction was made|fails by its (text|letter)|Rule 5 \([^)]*\) FAILS|"
                                 r"^Predictions: \d+ of \d+ hold|^Predictions: I expected|It does not hold in full|\bfails for\b|outside (the|its) range") + record_remarks(rows, r"no effect, |^Cause: ", "the short program kvmini")
    trs = [[G.esc(w), "<q>%s</q>" % G.md_inline(t), "<q>%s</q>" % G.md_inline(sent)] for w, t, sent in wrong]
    extra = [
        f2("Found by this generator, not in the record: the state row of chain 2 says that level 3 shows no slow setting. The scan with the far walk and the exp results in W "
           "(<code>d211x-t48-L3</code>) has {d211x_slow} slow settings at {d211x_slow_at}, up to {d211x_max}, and {d211x_fast} fast settings."),
        f2("Found by this generator, not in the record: the state row of the map says that the mean is +0.99 to +1.56 % where W lies 128 to 768 bytes above S. The read-out "
           "gives {map_dist_rng} at {map_dist_at}, and {map_gap_rng} at {map_gap_at}. The same row gives 1,472 to 2,560 for the fast band. By the read-out the mean is below "
           "-0.4 % at {map_band_at}."),
        f2("Found by this generator: the state row of kvmini gives 261 lines for kvmini.c. The file has {kmini_lines} lines now. It was changed after the runs."),
        f2("Found by this generator, not in the record: the design of the first rate test stated a control range of {rt1_ctl_rule}. One control value is above it "
           "({rt1_ctl_above})."),
        f2("Found by this generator: the design row of the second set of kvmini runs predicted that the scan of kvmini repeats the W-alone curve of kvhello. The "
           "correlation is {kscan_corr}."),
        f2("The old page said \"Not tested\" for AMX on. Three stored tests with AMX on existed (section 5)."),
        f2("The prompt of item 4 takes for proved that a move by 4 KiB mitigated the problem. No stored test shows that (section 6)."),
    ]
    extra = U["p8"]["s9"] + [f2(x) for x in D.get("f9_new") or []] + U["s9"] + extra
    if D.get("f9_moved"):
        extra.append(f2("Part 1 of the earlier versions of this page named these cases in its paragraph on wrong predictions: " + " ".join(D["f9_moved"])))
    p2.append('<section><h2>9. Wrong predictions and errors</h2><p>%s</p><div class="src">%s</div>%s</section>' % (
        f2("The sentences of the record that name a wrong prediction or an error of the main session, word for word, with their state row."),
        G.table(["Time (UTC)", "State row", "Sentence of the record"], trs, num_from=99), li(extra) + "".join(
            "<h3>Corrections of earlier state rows: the record row of %s UTC, word for word</h3><p>%s</p><ol>%s</ol>%s" % (
                G.esc(c_when), "Title of the row" + ref(1) + ": <q>" + G.md_inline(c_what) + "</q>", "".join("<li><q>%s</q></li>" % G.md_inline(x) for _, x in c_items),
                U["p8"]["note_0616"] if c_what.startswith("CORRECTIONS of the two result rows") else "")
            for c_when, c_what, c_items in D.get("corrections") or []) + U["p8"]["s9_final"]))

    # ---- what was not run -------------------------------------------------------------------------------------------
    p2.append('<section><h2>10. What was not run</h2>%s</section>' % (li(f2(x) for x in U["s10"] + [
        "The queue of the items 1 and 3 has not ended: {fq_runs_done} of {fq_runs_total} runs have an end marker." if D["fq_state"] != "complete" else "The queue of the items 1 and 3 is complete.",
        "The new capture on tron on andoria-07: prepared, not run" + ref(12) + "." if not D.get("kc_a") else "The new capture on tron on andoria-07 has a read-out.",
        ("The capture on the Intel CPU: run on {ic_day} by the session muse-glimmer-e4. Before it, jhan had opened the CPU counters of delphi-3b35 for every account "
         "(<code>kernel.perf_event_paranoid</code> = 1) (section 6, The capture on the Intel CPU)."
         if (D.get("p11") or {}).get("state") in ("done", "problems", "one-side") else
         "The capture on the Intel CPU: not run. The counter setting was still {paranoid_after} after the queue. It waits for jhan's command (section 11)."),
        ("The first test with AMX on did not move the arrays of the AMX code. It moved one array of the dot-product loop, the score array. That loop handles about "
         "{amx_loop_share} of the key tokens with AMX on. The second test moved the five work arrays of the AMX code (section 5). What it does not measure is listed there." if (D.get("p10") or {}).get("state") == "done" else
         "The runs with AMX on did not move the arrays of the AMX code path. The test moved one array of the dot-product loop, the score array. That loop handles about "
         "{amx_loop_share} of the key tokens with AMX on."),
        "The mirror of the 24-thread scans on the Intel CPU (run list " + G.code(I.name("mirror_intel")) + "): " + ("run." if (D.get("iw24") or D.get("h4i")) else "not run."),
        "Chain 4 of kvhello (tron's exact softmax step and frame layout, script <code>hello/chain-h4.sh</code>): " + ("its end marker exists." if I.path("chain4_amd") else "no end marker yet."),
        "kvmini on the Intel CPU: " + ("run." if D.get("km", {}).get("intel") else "not run. The run script is <code>hello/kvmini-3b35-1.sh</code>."),
        "The final run of the last kvmini build, with a scan over 32 offsets of W (" + G.code(I.name("kvmini_final_amd")) + "): " + ("run." if D.get("km", {}).get("final") else "no read-out yet."),
        "The prefetcher test (single hardware prefetchers off through MSR C000_0108, the short program repeated): not run. It needs root on an AMD machine (section 6).",
        "The corrected form of the fix (no address behind the K rows): not built" + ref(10) + ".",
        "andoria-b1a3: no command today. jhan wrote: \"{rec_b1a3}\"" + ref(1) + ".",
        "This page is not published. It is a file on disk.",
    ]) + U["s10_needs"]))

    # ---- decisions --------------------------------------------------------------------------------------------------
    rules = []
    for path, needle in ((I.path("rules_global"), "Do not use other delphi or andoria machine unless user specifically mentioned."),
                         (I.path("rules_global"), "Use it only when the user names it for the task."),
                         (I.path("rules_memory_andoria"), "The global rule stays: no andoria machine unless jhan names it."),
                         (I.path("rules_memory_plan"), "A new window needs jhan's word again.")):
        q = G.quote_rule(path, needle) if path else None
        if q:
            rules.append("<li><blockquote>%s</blockquote>%s</li>" % (G.esc(q), G.code(G.show_path(path))))
    p2.append('<section class="rules"><h2>11. What waits for jhan</h2>%s<p>%s</p><ul>%s</ul></section>' % (U["p8"]["s11"] + li(f2(x) for x in [
        *([x + ((" jhan offered to run the command" + ref(1) + ".") if n_ == 0 and (D.get("p11") or {}).get("state") not in ("done", "problems") else "")
           for n_, x in enumerate((D.get("f11_new") or [])[:2])] or U["s11"][:2]),
        "Name a machine with root on an AMD CPU for the prefetcher test, or say that this test is not wanted.",
        U["s11"][2],
        *(D.get("f11_new") or [])[2:],
        ("Say whether one more run is wanted: the draft fix with the corrected address arithmetic" + ref(10) + ". The runs with AMX on that move the arrays of the AMX "
         "code are done (section 5, second test of item 3)." if (D.get("p10") or {}).get("state") == "done" else
         "Say whether two more runs are wanted: the draft fix with the corrected address arithmetic" + ref(10) + ", and runs with AMX on that move the arrays of the AMX code path."),
        "Files of this task stay on the test machines. " + files_left_intel(rows, G, record_remarks) + " On andoria-07: " + (" ".join(
            "<q>%s</q>" % G.md_inline(x[2]) for x in record_remarks(rows, r"^Left on andoria-07")) or "no sentence found in the record.") + " Say whether they are removed.",
        "The machine rule. jhan wrote: \"{rec_rule_ask}\"" + ref(1) + ". The phrase \"Your rules ask for your word per task\" is not a line of a rule file. "
        "The lines below are the rule texts that say it in other words" + ref(11) + ". A new text needs jhan's wording.",
        "The old page: republish with the picked sentence, or keep the published version. Change the {rec_other_uses} other uses of the label, or leave them.",
    ]), "Rule lines, word for word:", "".join(rules) or "<li>no rule line found</li>"))

    # ---- references -------------------------------------------------------------------------------------------------
    nm = lambda k: G.code(I.name(k))
    refs = [
        "Record of this task (jhan's prompt, state rows): " + nm("record") + ".",
        "The queue on the Intel CPU: record " + nm("intel_queue") + ", read-out script and rule " + nm("fq_rule") + ", run list " + nm("fq_spec") + ", read-out " + nm("fq") +
        " (state: " + I.state("fq") + "), interim read-outs " + nm("fq_interim") + ".",
        "Desk check and smoke check: " + ", ".join(nm(k) for k in ("frame_read", "prefetch_count", "kernel_pair", "positions_base", "positions_fix", "smoke")) + ".",
        "Earlier test of the request on the Intel CPU: " + nm("test10_intel") + ". The old page: " + nm("old_page") + ".",
        "Root-cause work of 2026-12-01: record " + nm("page_shift_row") + " (state row 2026-12-01 21:13), result text " + nm("page_shift") + ".",
        "Stored tron samples of 2026-11-29 by cache level and TLB level: " + nm("krow") + " and " + nm("krow_out") + ".",
        "Stored tests with AMX on: " + ", ".join(nm(k) for k in ("amx_a2", "amx_b3", "amx_lq", "amx_gscan")) + "; desk report " + nm("scout_intel") + ".",
        "The test program kvhello: source " + nm("hello_src") + ", report script " + nm("hello_report") + ", scan read-outs " + nm("scans_amd") + " and " + nm("scans_intel") +
        ", map " + nm("map_3g") + ", counters " + nm("counters_L1") + ", " + nm("counters_L2") + ", " + nm("counters_L3b") + ", samples " + nm("samples_L1") + ", " + nm("samples_L2") +
        ", " + nm("samples_L3") + ", " + nm("samples_L3b") + ", raw scan files " + nm("raw_w24_run1") + ", " + nm("raw_w24_run2") + ", " + nm("raw_w24_request") + ". Chain 4: scans " + nm("h4_w") + ", " + nm("h4_all") + ", " +
        nm("h4b_w") + ", " + nm("h4b_tog") + ", Intel mirror " + nm("h4_intel") + " and " + nm("h4_all_intel") + ", samples of level 4 " + nm("samples_L4") + " and " +
        nm("samples_arrays_L4") + ". tron's own scan: " + nm("tron_scan_es") + ".",
        "The plain-english skill: " + nm("skill") + " (Rule 1), copy <code>~/.codex/skills/plain-english</code>, backup <code>~/workspace/ai-runs/skills-backup-20261203</code>.",
        "The draft of the fix: " + nm("handoff") + " (section 4, point 10); desk report on the kernel code " + nm("scout_kernel") + ".",
        "Rule files: " + nm("rules_global") + ", " + nm("rules_memory_andoria") + ", " + nm("rules_memory_plan") + ".",
        "Record of the capture on tron on andoria-07: " + nm("capture_record_amd") + " (sections 3 and 4); read-out " + nm("tron_capture_amd") + " (state: " + I.state("tron_capture_amd") + ").",
        "The short program kvmini4 (level 4 form): source " + nm("kvmini4_src") + ", first output " + nm("kvmini4_amd") + ", rate tests " + nm("kvmini4_rate_amd") + " and " +
        nm("kvmini4_rate2_amd") + " (lab copies " + nm("kvmini4_rate_src") + ", " + nm("kvmini4_rate2_src") + "), query-row series " + nm("kvmini4_heads_amd") + ", " +
        nm("kvmini4_heads2_amd") + " and " + nm("kvmini4_heads_intel") + " (lab copy " + nm("kvmini4_heads_src") + "), runs with one value for each thread " + nm("kvmini4_pt_all") +
        " (lab copy " + nm("kvmini4_pt_src") + "). " +
        "The short program kvmini: source " + nm("kvmini_src") + ", run script " + nm("kvmini_script_amd") + ", outputs " + nm("kvmini_amd") + " (" + I.state("kvmini_amd") +
        "), final run " + nm("kvmini_final_amd") + " (state: " + I.state("kvmini_final_amd") + "), Intel run " + nm("kvmini_intel") + " (state: " + I.state("kvmini_intel") + ").",
        "AMD register reference, stored text: " + nm("vendor_amd") + ", section F.2 (all bits of MSR C000_0108).",
        "The Intel machine after the queue: file of the read-only look " + nm("look_intel_after") + ", Intel scans beside the AMD "
        "scans " + nm("h4_compare_intel") + ", frequency look " + nm("freq_look_intel") + ", read-out of the fast CPUs " + nm("fast_cpus_intel") + ".",
        "The capture on tron read again for each CPU half: " + nm("tron_by_half") + ". Memory read test of 2026-11-28 on andoria-07: " + nm("membw_1128") + ".",
    ]
    p2.append('<section><h2>12. How this version was checked</h2>%s</section>' % (U["checked"] + (U["p8"]["s12"].replace("<!--later-checks-->", U["p10"].get("s12", "")) if "<!--later-checks-->" in U["p8"]["s12"] else
                                                                                       U["p8"]["s12"] + U["p10"].get("s12", ""))))
    refs[4] += U["ref5"]
    refs[12] += U["ref13"]
    refs[15] += U["ref16"]
    refs += U["refs_new"]
    refs.append(U["p10"]["ref"])      # update 10: its texts name this reference as [[REF10]]
    p2[:] = [x.replace("[[REF10]]", ref(len(refs))) for x in p2]
    refs.append(P11.reference(I, G))  # update 11: the capture on the Intel CPU, named as [[REF11]]
    p2[:] = [x.replace("[[REF11]]", ref(len(refs))) for x in p2]
    p2.append('<section><h2>References</h2><ul>%s</ul><p class="meta">%s</p></section>' % (
        "".join("<li>[Ref%d] %s</li>" % (i + 1, r) for i, r in enumerate(refs)),
        G.esc("The inputs file " + G.show_path(G.INPUTS) + " names every read-out of this page. The generator is exec/intel-amd-followup-20261203/report/gen_report.py.")))
    done, D["p8"]["heads"], D["p8"]["fig_new"] = P8.finish(["".join(p1)] + p2, G)
    return done


# ============================ part 2: the texts for the work after 2026-12-04 03:05 UTC ================================
def ways_state(rows):
    """The state of the test of the cache-ways hypothesis in the record: (time of its design row or None, [(time, title)]
    of the later result rows that name it)."""
    t = next((w for w, title, _ in rows if title.startswith("Design: test of the cache-ways hypothesis")), None)
    res = [(w, title) for w, title, _ in rows
           if t and w >= t and re.search(r"^Result of", title) and re.search(r"cache-ways|H-ways|run14|load4|run9 on delphi|Intel run9", title)]
    return t, res


def later_rows(rows, design_start, result_rx):
    """(time of the design row whose title starts with design_start, or None; [(time, title)] of the later result rows
    whose title matches result_rx)."""
    t = next((w for w, title, _ in rows if title.startswith(design_start)), None)
    res = [(w, title) for w, title, _ in rows if t and w >= t and re.search(r"^Result of", title) and re.search(result_rx, title)]
    return t, res


def ways_verdict(rows, res):
    """The times of the result rows of the cache-ways test whose text says that the test does not support the hypothesis."""
    keys = set(res)
    return [w for w, title, d in rows if (w, title) in keys and re.search(r"does NOT support the hypothesis", d)]


def copy_check_state(rows):
    """The check of what the copy threads execute (a call of the C library function memcpy): the time of the design row
    of its control runs, and the result rows of these runs."""
    return later_rows(rows, "Design of the control of the copy load", r"control of the copy load|copy modes|copy control|run10|run15|load5")


def copy_fix(rows):
    """What the record says on the code that the copy mode ran on each machine, from the two result rows of the control
    of the copy load: {"when": time of the Intel row, "nt": ratio of the two CPUs for the non-temporal copy, "os": ratio
    for a copy with ordinary stores}, or None when a row or one of the phrases is missing."""
    head = "Result of the control of the copy load"
    amd = next(((w, d) for w, t, d in rows if t.startswith(head) and "AMD" in t), None)
    intel = next(((w, d) for w, t, d in rows if t.startswith(head) and "Intel" in t), None)
    if not amd or not intel:
        return None
    a = re.search(r"WHICH CODE THE MODE copy RUNS HERE:[^.]*?NON-TEMPORAL STORES", amd[1])
    i = re.search(r"WHICH CODE THE MODE copy RUNS HERE:[^.]*?rep movsb", intel[1])
    nt = re.search(r"ratio for the non-temporal copy stays near it \(([\d.]+ to [\d.]+) times\)", intel[1])
    os_ = re.search(r"for a copy with ordinary stores the ratio of the means is ([\d.]+ to [\d.]+) times", intel[1])
    if not (a and i and nt and os_):
        return None
    return {"when": intel[0], "nt": nt.group(1), "os": os_.group(1)}


def part2_updates(I, N, D, G, f2, ref, rows, corr_note):
    """Part 2 texts for the work after the state row of 2026-12-04 03:05 UTC: the single program with reading threads,
    the lab copy whose stream threads can write, the scans under load, the heavy-load tests and the control runs on the
    Intel CPU, the captures and counters under load, the hypotheses, the loads and the wrong predictions.
    Returns {slot: HTML, or a list of texts}. build() puts every slot at its place."""
    U = {}
    esc, code = G.esc, G.code
    nm = lambda k: code(I.name(k))
    when = lambda phrase: esc(G.row_time(rows, phrase) or "time not found in the record")
    bold = lambda s: "<p><b>%s</b></p>" % s

    def cut(title, start=None, end=None):
        t = G.row_part(rows, title, start, end)
        return ("<q>%s</q>" % G.md_inline(t)) if t else "no such text found in the record."

    def cutp(lead, title, start=None, end=None):
        return "<p>%s (state row of %s UTC)%s: %s</p>" % (lead, when(title), ref(1), cut(title, start, end))

    def excerpt(key, cuts, lead):
        src = I.text(key)
        pre, shown, missing = G.code_excerpt(src, cuts) if src else (None, 0, "the source file")
        if not pre:
            G.warn("The code of %s could not be cut: the marker %s was not found." % (I.name(key), missing))
            return "<p>%s</p>" % esc("The excerpt could not be cut from the file: a marker was not found (%s)." % missing)
        return "<p>%s</p>%s" % (f2(lead + (" %d lines are shown, with the line numbers of the file" % shown) + ref(13) + "."), pre)

    def one_plus(name):
        m = re.match(r"([\d.]+) %", str(N.get(name, "")))
        return ("%.3f" % (1 + float(m.group(1)) / 100.0)) if m else "pending"

    def note_blocks(key, head_rx):
        return G.md_part(I.text(key) or "", head_rx)

    P8 = G.load_text("part8")

    def cutb(lead, title, start=None, end=None):
        """A long record row as bullets, cut before its own labels. The words stay."""
        t = G.row_part(rows, title, start, end)
        if not t:
            return cutp(lead, title, start, end)
        return "<p>%s (state row of %s UTC)%s. The row is one paragraph in the record. This page breaks it at its own labels:</p>%s" % (lead, when(title), ref(1), P8.rowq(G, t))

    U["p8"] = P8.part2(I, N, D, G, f2, ref, rows)
    U["p10"] = G.load_text("part10").part2(I, N, D, G, f2, rows)
    X7 = G.load_text("part2_7cd").build(I, N, D, G, f2, ref, rows, {"cut": cut, "cutp": cutp, "cutb": cutb, "P8": P8, "p8": U["p8"], "excerpt": excerpt, "bold": bold,
                                                                     "li": li, "when": when})
    U["s7_note"], U["checked"] = X7["timer_note"], X7["checked"]

    ways_t, ways_res = ways_state(rows)
    U["ways"] = (ways_t, ways_res)
    ways_no = ways_verdict(rows, ways_res)
    cfix = copy_fix(rows)
    CPY_A, CPY_I = "Result of the control of the copy load, AMD", "Result of the control of the copy load, Intel"
    remq = lambda rx, title: " ".join("<q>%s</q>" % G.md_inline(x[2]) for x in record_remarks(rows, rx, title)) or "no sentence found in the record."
    cpy_t, cpy_res = copy_check_state(rows)
    CPY_T = "Design of the control of the copy load"
    res_times = lambda res: ", ".join(sorted({w[-5:] + " UTC" for w, _ in res}))
    cpy_state = ("the record has %d result row%s (%s). This page does not use them." % (len(cpy_res), "" if len(cpy_res) == 1 else "s", res_times(cpy_res))) \
        if cpy_res else "designed in the record, no result row yet."
    if cfix:
        cpy_p = "<p>%s</p>" % esc(
            "Correction of the copy values (state rows of %s UTC, quoted above under the lab copy kvmini4.load3): the copy mode ran non-temporal stores on the AMD "
            "machine and the instruction rep movsb on the Intel machine. So a copy value of the AMD CPU and a copy value of the Intel CPU come from two different "
            "copy codes." % cfix["when"][-5:])
    else:
        cpy_p = ("<p>%s</p>" % esc(
            "Limit of the copy values: what the copy threads execute is chosen by the C library on each machine, and it is not checked (found after the runs, state "
            "row of %s UTC, quoted above under the lab copy kvmini4.load3)." % cpy_t[-5:])) if cpy_t else ""
    if ways_t and ways_res:
        ways_txt = ("Tested after the control runs (design row of %s UTC, %d result row%s of %s). %sThe subsection after this list quotes the rows. The numbers of "
                    "this test come from the record. No chart, table or number of this page is bound to its output files."
                    % (ways_t[-5:], len(ways_res), "" if len(ways_res) == 1 else "s", res_times(ways_res),
                       "By the rule fixed before the run, the test on the Intel CPU does not support the hypothesis. " if ways_no else ""))
    elif ways_t:
        ways_txt = ("The record holds the design of a test of this hypothesis (state row of %s UTC: a lab copy with extra 4 KiB arrays, on both CPUs). The record has no "
                    "result row of it yet, and this page does not use its data." % ways_t[-5:])
    else:
        ways_txt = "Not tested. Test: a lab copy with extra 4 KiB arrays on the Intel CPU, to see whether its effect grows toward the AMD size."

    # ---- section 1: the checks since 03:05 UTC ---------------------------------------------------------------------
    n_corr = sum(len(c[2]) for c in D.get("corrections") or [])
    U["checks"] = [
        ("tron itself, split by CPU half", "4", "Desk read-out: the capture on tron read again for each engine and CPU half.",
         "K-row reads that missed the first-level cache: {bh_slow_rng} at the slow place against {bh_fast_rng} at the fast place, in {bh_groups} groups."),
        ("Result of run7 (andoria-07", "5", "Run 7 on andoria-07: lab threads of the C program with reading threads on other cores of the socket.",
         "Reading threads in the other CPU half: {r7_other_rng}. Reading threads on other cores of the same half: {r7_same}. Load average before: {r7_load}."),
        ("Result of run8 (andoria-07", "5", "Run 8 on andoria-07: whose array place slows a thread, and the number of reading threads.",
         "Only the threads of the second CPU half move W: {r8_onlyB}. Only those of the first half: {r8_onlyA}. 6, 12 and 24 reading threads in the cache groups of the "
         "lab threads: {r8_s6}, {r8_s12} and {r8_s24}. One lab thread with 7 reading threads in its cache group: {r8_one_lab}. Load average before: {r8_load}."),
        ("CORRECTIONS of earlier rows after the review", "4, 5", "Reviewers checked the claims of the earlier state rows.",
         "%d points of correction. Section 9 gives them word for word." % n_corr),
        ("Result of the capture perf6", "4", "Capture perf6 on andoria-07: IBS samples of the long C program with reading threads, W at the slow and at the fast place.",
         "{i6_captures} captures. K-row reads that missed the first-level cache: {i6_miss_slow} against {i6_miss_fast}. Mean wait of a K-row read: {i6_waits_slow} "
         "against {i6_waits_fast}. First-level TLB: {i6_tlb_n} of {i6_k_n} K-row samples."),
        ("Result of run9 (andoria-07", "5", "Run 9 on andoria-07: lab threads and reading threads in one program (first form), and the number of loaded cache groups.",
         "6 loaded cache groups: {ld1_g6_pcts}. 5: {ld1_g5_pct}. 4: {ld1_g4_pct}. All 12: {ld1_all12_A} in the first CPU half and {ld1_all12_B} in the second. "
         "Load average before: {r9_load}."),
        ("Result of the matched-load test on delphi-3b35 (03:27:08", "5", "The matched-load test on the Intel CPU: lab threads beside up to {il_stream_max} reading threads.",
         "{il_n} steps with a pair: {il_rng}. Load factor {il_fac_all_rng}, and the rule asked for {il_rule_x}. Under the heaviest load the three slow places give "
         "{il_heavy_rng}, the control {il_heavy_ctl}. Load average before: {i5_load}."),
        ("Result of the counter block perf7", "4", "Counter block perf7 on andoria-07: CPU counters of the long C program with and without the reading threads.",
         "Requests of the hardware prefetcher to memory for each 1,000 stores, slow place against fast place: {p7a_mem} with the reading threads ({p7a_mem_pct}), {p7n_mem} "
         "without ({p7n_mem_pct}). Runs with a counter problem: {c7a_problems}, {p7a_problems}, {c7n_problems} and {p7n_problems}."),
        ("Result of run10 (andoria-07", "5", "Run 10 on andoria-07: the single program with separate thread records (kvmini4_load2.c) and the first form in one block.",
         "Separate records: {ld_pct2} and {ld_rep_pct2}. First form: {ld_first_pcts}. Control {ld_ctl_pct}. Without reading threads {ld_no_pct}. With the prefetch "
         "request {ld_pf_pct}. Load average before: {r10_load}."),
        ("Result of run11 on andoria-07", "5", "Run 11 on andoria-07 ({a11_steps} steps): four kinds of stream threads beside the lab threads.",
         "Reading threads, 6 loaded cache groups: {a11_read6_starts}. Ordinary stores, 3 groups: {a11_fill3_2}. Copy, 4 groups: {a11_copy4_2}. Non-temporal stores: "
         "{a11_nt_rng}. Load average before: {a11_load}."),
        ("Result of the first heavy-load test on delphi-3b35", "5", "First heavy-load test on the Intel CPU (run 6 on delphi-3b35, {i6_steps} steps): {i7_lab} lab threads "
         "beside stream threads of each kind, and a scan under threads that only write with non-temporal stores.",
         "Pair values of the two steps of each kind: reading threads {i6_B_read}, threads that only write with ordinary stores {i6_B_fill}, threads that only write with non-temporal stores {i6_B_nt}, copy threads {i6_B_copy}. Scan "
         "under threads that only write with non-temporal stores: {sc_intel_N_rng} at {sc_intel_N_n} offsets. Load average before: {i6_load}."),
        ("Result of the scans run12 on andoria-07", "5", "Run 12 on andoria-07 ({a12_steps} steps): scans of W over {sc_amd_R_n} offsets under reading threads and under copy threads.",
         "Reading threads: {sc_amd_R_rng}. Copy threads: {sc_amd_C_rng}. Controls {a12_R_ctl} and {a12_C_ctl}. Rank correlation of the two scans "
         "{cor_amd_R_amd_C_rank}. Load average before: {a12_load}."),
        ("Result of the second heavy-load test on delphi-3b35", "5", "Second heavy-load test on the Intel CPU (run 7 on delphi-3b35, {i7_steps} steps): copy threads, threads "
         "that write with ordinary stores, and a scan under the copy load.",
         "{i7_copy_threads} copy threads: W at 64 {i7_w64_rng} in {i7_w64_n} starts, W at 0 {i7_w0}, W at 2,560 {i7_w2560}, control {i7_ctl}. Scan: {sc_intel_C_rng}. "
         "Threads that only write with ordinary stores: {i7_fill}. Load average before: {i7_load}."),
        ("Result of the counter block perf8", "4", "Counter block perf8 on andoria-07: CPU counters of the long C program under threads that write with non-temporal "
         "stores, and under threads that write with ordinary stores.",
         "Requests of the hardware prefetcher that went to memory, slow place against fast place: {p8n_mem} under threads that only write with non-temporal stores ({p8n_mem_pct}), {p8f_mem} under threads that only write with ordinary stores "
         "({p8f_mem_pct}). Visit: {p8n_visit_pct} and {p8f_visit_pct}."),
        ("Result of the Intel control run", "5", "Control run of the copy-load effect on the Intel CPU (run 8 on delphi-3b35, {i8_steps} steps).",
         "Without stream threads {i8_none_rng}. Pair swapped {i8_swap}. With the prefetch request W at 2,560 gives {i8_pf_w2560}. Load average before: {i8_load}."),
        ("Result of the AMD control run13", "5", "Control run of the copy-load effect on the AMD CPU (run 13 on andoria-07, {a13_steps} steps).",
         "W at 2,560: {a13_w2560}. Pair swapped {a13_swap}. With the prefetch request {a13_pf_w2560}. Without stream threads {a13_none}. Load average before: {a13_load}."),
    ]

    # ---- section 3: item 1 ------------------------------------------------------------------------------------------
    s = []
    s.append("<h3>The same kind of prefetch request in the C program under a copy load</h3>%s" % li([
        f2(D["f4_pf_c"]) if D.get("f4_pf_c") else "",
        f2("Intel CPU with the request: W at 2,560 against 1,088 gives {i8_pf_w2560}, W at 0 {i8_pf_w0}, W at 64 {i8_pf_w64}, the control {i8_pf_ctl}. Without the "
           "request the pair with W at 2,560 gives {i_w2560}. AMD CPU with the request: W at 2,560 {a13_pf_w2560}, W at 64 {a13_pf_w64}, W at 0 {a13_pf_w0}, the "
           "control {a13_pf_ctl}. Without it: {a13_w2560} and {a13_w64}" + ref(13) + "."),
        "Every step of the two runs: section 7, control runs of the copy-load effect.",
    ]))
    U["s3"] = "".join(s)

    # ---- section 6: item 4 ------------------------------------------------------------------------------------------
    st_rows = []
    for x in D.get("states4") or []:
        k = x["key"]
        st_rows.append(["no stream threads" if x["label"] == "none" else esc(x["label"]), f2("{s4_%s_visit_ns}" % k), f2("{s4_%s_visit}" % k), f2("{s4_%s_req_v}" % k),
                        f2("{s4_%s_req}" % k), f2("{s4_%s_dem_v}" % k), f2("{s4_%s_dem}" % k), nm("counters_" + x["c"]) + " and " + nm("counters_" + x["p"])])
    table4 = G.table(["Load on the other cores", "Visit time, slow place against fast place", "Ratio", "Requests of the hardware prefetcher that went to memory for each 1,000 "
                      "stores, slow against fast", "Ratio", "Demand reads from memory (reads that the loop itself asked for) for each 1,000 stores, slow against fast", "Ratio", "Read-outs"], st_rows) if st_rows else "<p>%s</p>" % G.NO_READOUT
    lead4, tail4 = D.get("f3_states_text") or ("", "")
    s = ["<h3>The captures on the AMD CPU in one figure, with more values</h3>"]
    s.append(G.figure(G.chart_late(D), f2(("The K rows are late at the slow place while other cores read memory or write it with ordinary stores. Under threads that only write with non-temporal stores the visit and the demand reads do not change with the place (ratios {s4_nt_visit} and {s4_nt_dem}), although that load slows the visit {a11_nt_m1}. The TLB miss share is zero or too small to see.")), f2(
        "Figure 3. Sampled K-row reads on the AMD CPU, slow place against fast place. tron: one mark for each run (left) and for each engine and CPU half (right). C "
        "program: one mark for each capture. Sources" + ref(12) + ref(13) + ".")))
    s.append(li(f2(x) for x in D.get("f3_full") or []))
    s.append("<h3>Four load states: the delay and the requests of the hardware prefetcher</h3><p>%s</p>%s<p>%s</p>" % (f2(lead4), table4, f2(tail4)))
    if D.get("f3_intel"):
        s.append("<p>%s</p>" % f2(D["f3_intel"]))
    U["s6_top"] = "".join(s)
    U["s6_kcap"] = "<h3>The capture on tron for each run</h3>%s%s" % (G.figure(G.chart_kcap_runs(D), f2(
        "At the slow place {kc_a_slow_runs_miss} of the sampled K-row reads missed the first-level cache, against {kc_a_fast_runs_miss} at the fast place. The TLB miss "
        "shares are {kc_a_slow_tlb} and {kc_a_fast_tlb}."), f2(
        "Figure 17. The capture on tron on andoria-07, one mark for each run: share of the sampled K-row reads that missed the first-level cache and the first-level "
        "TLB, on one axis. Gray: the control of the read-out, the simple program with its K rows on 4 KiB pages. Sources" + ref(8) + ref(12) + ".")), G.table_kcap_runs(D))

    s = ["<h3>The capture of the C program with the reading threads (capture perf6)</h3>"]
    s.append(cutp("Design and expectation, fixed before the run", "Design of the capture perf6 on andoria-07"))
    s.append(li([
        f2("What ran: the long C program kvhello at level 4 with {ld_lab_n} lab threads, and the memory read test membw as {ld_stream_n} reading threads on other cores "
           "of the same cache groups. {i6_captures} captures with IBS samples: {i6_k_n} K-row samples with the reading threads, {i6_noload_k_n} without" + ref(13) + "."),
        f2("With the reading threads, K-row reads that missed the first-level cache: {i6_miss_slow} at the slow place against {i6_miss_fast} at the fast place. Mean "
           "wait of a K-row read: {i6_waits_slow} against {i6_waits_fast}. Without the reading threads: {i6n_miss_slow} against {i6n_miss_fast}, and {i6n_wait_slow} "
           "against {i6n_wait_fast}."),
        f2("The first K row of every 4 KiB page misses most at both places: {i6_row0_miss1_slow} with a wait of {i6_row0_wait_slow} at the slow place, "
           "{i6_row0_miss1_fast} with {i6_row0_wait_fast} at the fast place."),
        f2("By block of 16 rows: at the fast place the blocks after the first one are nearly in time ({i6_blk_miss_fast}, {i6_blk_wait_fast}). At the slow place every "
           "block is late ({i6_blk_miss_slow}, {i6_blk_wait_slow})."),
        f2("A K-row read that missed waits {i6_lat_slow} at the slow place. A miss in the first block waits {i6_lat_b0}. For {i6_nomab} of the misses the line was "
           "already requested. {i6_l2share_slow} of the misses at the slow place also missed the second-level cache."),
        f2("First-level TLB: {i6_tlb_n} of {i6_k_n} K-row samples with the reading threads missed it."),
        f2("Stores outside the K and V rows that missed the first-level cache: {i6_store_slow} at the slow place against {i6_store_fast} with the reading threads, "
           "{i6n_store2_slow} against {i6n_store2_fast} without them."),
    ]))
    s.append(cutp("The result row, from its part on the TLB to its end", "Result of the capture perf6", r"TLB:"))
    s.append(bold("The read-out of the captures (" + nm("samples_i6") + ")") + G.table_samples2(D, "i6"))
    rep6 = I.text("samples_i6_txt")
    if rep6:
        s.append("<details><summary>The read-out text %s, %d lines: K-row loads, V-row loads, other loads and stores, by block of 16 rows and by row inside its "
                 "4 KiB page</summary><pre class=\"code\">%s</pre></details>" % (nm("samples_i6_txt"), len(rep6.rstrip("\n").split("\n")), esc(rep6)))

    s.append("<h3>tron split by CPU half</h3>")
    s.append(li([f2("The capture on tron was read again for each engine and CPU half ({bh_groups} groups)" + ref(16) + ". K-row reads that missed the first-level "
                    "cache: {bh_slow_rng} at the slow place against {bh_fast_rng} at the fast place. Mean wait of a K-row read: {bh_wait_slow1} against {bh_wait_fast1}. "
                    "So in tron both CPU halves show the late K rows.")]))
    s.append(cutp("The state row", "tron itself, split by CPU half"))
    s.append("<p>The read-out file %s:</p><pre class=\"code\">%s</pre>" % (nm("tron_by_half"), esc(I.text("tron_by_half") or G.NO_READOUT)))

    s.append("<h3>Counters with and without the reading threads (counter block perf7)</h3>")
    s.append(cutp("Design and expectation, fixed before the run", "Design of the counter block perf7 on andoria-07"))
    s.append(li([
        f2("Counter runs: {c7a_runs} and {p7a_runs} with the reading threads, {c7n_runs} and {p7n_runs} without. Runs with a counter problem: {c7a_problems}, "
           "{p7a_problems}, {c7n_problems} and {p7n_problems}" + ref(13) + "."),
        f2("With the reading threads, slow place against fast place, for each 1,000 stores: requests of the hardware prefetcher that went to memory {p7a_mem} ({p7a_mem_pct}). By class: "
           "L2 burst {p7a_l2_burst}, L2 stream {p7a_l2_stream}, L1 stream {p7a_l1_stream}. A demand read fetched {p7a_dem_slow} of the lines from memory at the slow "
           "place and {p7a_dem_fast} at the fast place. Visit time {p7a_visit_pct}."),
        f2("Without the reading threads the same counts are equal: {p7n_mem} ({p7n_mem_pct}), demand share {p7n_dem_slow} and {p7n_dem_fast}, visit {p7n_visit_pct}."),
        f2("What the place alone changes, without the reading threads. Requests that find the line in the second-level cache: class L2 up/down {p7n_updown}, class L1 "
           "stride {p7n_stride}. Demand fills from the second-level cache: {c7n_l2fill}."),
        f2("Basis of the counts: under the load the lab program has {p7a_stores_pct} more stores for each run at the slow place, because its threads wait in a spin "
           "loop. So a ratio for each visit is the printed ratio times " + one_plus("p7a_stores_pct") + " (est.). For each visit the requests of the hardware prefetcher to memory fall "
           "by {p7a_fewer} (est.)."),
        f2("An earlier lead points the same way. In tron, the root-cause work of 2026-12-01 counted {mech_stream_pct} fewer requests of the first-level stream "
           "prefetcher that find the line in the second-level cache at the slow offset ({mech_stream} for each million multiply-add operations)" + ref(5) + ". In the "
           "C program under the reading threads the same class sends {p7a_l1_stream_pct} fewer requests to memory ({p7a_l1_stream} for each 1,000 stores). The two "
           "values come from different programs and loads, and they count different requests of the class."),
    ]))
    s.append(cutp("The result row, from its basis to its limits", "Result of the counter block perf7", r"BASIS:"))
    s.append(bold("Lines from memory for each 1,000 stores") + G.table_lines(D))
    for tag, what in (("c7a", "with the reading threads"), ("c7n", "without the reading threads")):
        s.append(bold("Counters %s (%s)" % (what, nm("counters_%s_txt" % tag))) + G.table_counters(D, tag))
    for tag, what in (("p7a", "with the reading threads"), ("p7n", "without the reading threads")):
        s.append(bold("Requests of the hardware prefetcher by class %s (%s)" % (what, nm("counters_%s_txt" % tag))) + G.table_pf(D, tag))

    s.append("<h3>Counters under two more kinds of load (counter block perf8)</h3>")
    s.append(cutp("Design and expectation, fixed before the run", "Design: counter block perf8 on andoria-07"))
    s.append(li([
        f2("The load program streamw (" + nm("streamw_src") + ") ran as a process of its own, so the counters count the lab program alone. Under non-temporal stores: "
           "{p8n_streamw}. Under ordinary stores: {p8f_streamw}. Counter runs: {c8n_runs} and {p8n_runs}, {c8f_runs} and {p8f_runs}. Runs with a counter problem: "
           "{c8n_problems}, {p8n_problems}, {c8f_problems} and {p8f_problems}" + ref(13) + "."),
        f2("Threads that write with non-temporal stores, slow place against fast place: visit {p8n_visit_pct}, requests of the hardware prefetcher that went to memory {p8n_mem} for "
           "each 1,000 stores ({p8n_mem_pct}), demand share {p8n_dem_slow} and {p8n_dem_fast}."),
        f2("Threads that write with ordinary stores: visit {p8f_visit_pct}, requests of the hardware prefetcher that went to memory {p8f_mem} ({p8f_mem_pct}). By class: L2 burst "
           "{p8f_l2_burst}, L2 stream {p8f_l2_stream}, L1 stream {p8f_l1_stream}. Demand share {p8f_dem_slow} and {p8f_dem_fast}."),
        f2("Note for the ordinary stores: the slow place has {p8f_stores_pct} more stores for each run (spin wait). For each visit the ratio of the requests of the hardware prefetcher "
           "is {p8f_req_visit}."),
        f2("Outcome: both expectations hold. Under non-temporal stores the ratios of the slow place to the fast place are {s4_nt_req} (requests of the hardware prefetcher), "
           "{s4_nt_dem} (demand reads) and {s4_nt_visit} (visit). Under ordinary stores they are {s4_fill_req}, {s4_fill_dem} and {s4_fill_visit}. The expected "
           "ranges stand in the design row above. The table of the four load states stands near the top of this section."),
    ]))
    s.append(cutp("The result row", "Result of the counter block perf8 on andoria-07"))
    for tag, what in (("c8n", "under threads that only write with non-temporal stores"), ("c8f", "under threads that only write with ordinary stores")):
        s.append(bold("Counters %s (%s)" % (what, nm("counters_%s_txt" % tag))) + G.table_counters(D, tag))
    for tag, what in (("p8n", "under threads that only write with non-temporal stores"), ("p8f", "under threads that only write with ordinary stores")):
        s.append(bold("Requests of the hardware prefetcher by class %s (%s)" % (what, nm("counters_%s_txt" % tag))) + G.table_pf(D, tag))

    s.append("<h3>The TLB question: four pieces</h3>" + li([
        f2("The capture on tron: K-row reads that missed the first-level TLB, {kc_a_slow_tlb} of the samples at the slow place against {kc_a_fast_tlb} at the fast "
           "place" + ref(12) + "."),
        f2("The positive control: with the K and V rows on 4 KiB pages {ctl_k_l1} of {ctl_k_n} K-row loads missed the first-level TLB. So the read-out can see such a miss."),
        f2("The page-size test: on 1 GiB pages the {ctl_1g_caps} captures show {ctl_1g_l1} TLB misses in {ctl_1g_n} K-row loads, and the delay is there."),
        f2("New, the C program with the reading threads: {i6_tlb_n} of {i6_k_n} K-row samples missed the first-level TLB, at a visit time of {p7a_visit_pct} in the "
           "counter block of the same layout."),
        f2("Limits: the instruction TLB and the page handling of the hardware prefetchers were not measured. At the stores that fill the score array a small "
           "difference exists ({kc_a_t2} of their samples)."),
    ]))

    s.append("<h3>Hypotheses after the load tests</h3>")
    spec7b = I.text("update7b_spec") or ""
    mh4 = re.search(r'New H4, from the dropped bullet: "(.*?)"', spec7b, re.S)
    s.append(li(X7["hyp"]))
    s.append("<p>%s</p>" % f2(
        "Measured on the way to these hypotheses: with a loaded memory path and the softmax array at a slow place the hardware prefetchers send fewer requests to "
        "memory for each visit, {p7a_fewer} fewer under reading threads and {p8f_fewer} fewer under threads that only write with ordinary stores (est.), in the classes L2 burst, L2 stream and L1 "
        "stream. For a share of the K rows the prefetch gives no lead. Not measured: why the requests are not sent. Readings of the mechanism that the data does not "
        "separate:"))
    s.append(li([
        "Reading 1: the store misses into the small arrays at the slow place train other prefetcher classes (L2 up/down, L1 stride, L1 region), and these take the "
        "place of the stream of the K rows. Against a direct effect: the same store misses occur without any delay on threads without load, and they lie outside the "
        "row loop. So only a state that lasts through the row loop fits. This reading does not explain the load range, the difference of the two CPU halves, the "
        "offset rule, and the Intel values.",
        f2("Reading 2: a throttle of the hardware prefetchers under load. For it: with reading threads the delay has a lower and an upper limit of load ({ld1_g4_pct} "
           "with 4 loaded cache groups, {ld1_g6_pcts} with 6, {ld1_all12_A} and {ld1_all12_B} in the two CPU halves with all 12). The vendor texts state no throttle."),
        "Reading 3: the size of the small arrays. S, Q and W have 256 bytes for each query row, so fewer query rows mean fewer lines written.",
        "Reading 4: the first-level data cache with 8 ways (H2 above)." + (" Its test did not support the size reading (section 7, cache-ways test)." if ways_no else ""),
        "Tests that separate them. Single hardware prefetchers of the AMD core switched off (MSR C000_0108, needs root), one bit at a time, in the layout with the "
        "reading threads, with absolute visit times and the control pair. The store-miss read-out on the Intel CPU (needs the counters). A split build with 16 query "
        "rows in the row loop and a softmax step over 2 rows.",
        "The five things that a proved difference between the two systems needs, with their state: section 10.",
    ]))

    if ways_t:
        s.append("<h3>The test of hypothesis H2 (the cache-ways test)</h3><p>%s</p>" % esc(
            "This test has its own subsection in section 7 (cache-ways test): the code of the lab copy, the predictions written before the runs, every step of both "
            "runs, the table by the number of extra arrays, and the record rows word for word."))

    lim = note_blocks("update6_spec", r"^### 6\.6 Limits from the reviewers")
    groups, cur = {}, None
    for kind, text in lim:
        if kind == "p":
            cur = text.split(" (")[0].strip()
            groups[cur] = {"head": text, "items": []}
        elif cur:
            groups[cur]["items"].append(text)

    def lim_html(name, lead):
        g_ = groups.get(name)
        if not g_:
            return "<p>%s: the list was not found in the note of the main session.</p>" % lead
        items = []
        for x in g_["items"]:
            if x.startswith("Part 1 wording of the TLB answer"):
                continue
            x = re.sub(r"\s*Keep one sentence of it in part 1, finding 3\.", "", x)
            x = re.sub(r"^Supporting checks to add:", "Supporting checks:", x)
            items.append("<q>%s</q>" % G.md_inline(x))
        return "<p>%s, from the note of the main session%s. The numbers are those of the reviewer. This generator did not compute them again. Head of the list: " \
               "<q>%s</q></p>%s" % (lead, ref(17), G.md_inline(g_["head"].rstrip(":")), li(items))

    s.append("<h3>Limits of the captures and of the mechanism reading (reviewers)</h3>")
    s.append(lim_html("Capture on tron", "Limits from the reviewer of the captures, without its instructions for this page"))
    s.append(lim_html("Mechanism", "Limits from the reviewer of the mechanism"))
    U["s6_more"] = "".join(s)

    # ---- section 7: item 5 ------------------------------------------------------------------------------------------
    U["s7_intro"] = f2(
        "The newest results stand first: the single program with lab threads and reading threads, finding 2 of part 1 with all its values, the lab copy whose stream "
        "threads can write, the kinds of stream load and the scans under load on the AMD CPU, the heavy-load tests and the control runs on the Intel CPU, the loaded "
        "cache groups, the list of what the delay needs, and the matched-load test on the Intel CPU. The earlier work follows: the short program kvmini4, the long "
        "program kvhello at level 4 (chain 4), the level 4 effect under other conditions (chain 4b), the same binaries on the Intel CPU, the rate tests, the series "
        "with fewer query rows, the runs with one value for each thread, the earlier short program kvmini, and the steps that led to the lead. A value of a C program "
        "is a mean over the lab threads of a run, unless a table says otherwise. With {km4_threads} lab threads and no stream threads that mean is made of two unlike "
        "CPU halves (state row of %s UTC)" % when("Result of run6 (andoria-07") + ref(1) + ".")

    # A. the single program
    cmd = D.get("ld_cmd")
    spec6 = I.text("update6_spec") or ""
    mb = re.search(r"Build line: `(gcc [^`]+)`", spec6)
    a = ["<h3>The single program: lab threads and reading threads in one C file (kvmini4_load2.c)</h3>"]
    a.append(li(f2(x) for x in D.get("f1_moved") or []))
    a.append(li([
        f2("The file: " + nm("kvmini4_load2_src") + ", {ld_lines} lines. SHA-256 sum of its binary kvmini4.load2, first 16 digits: {ld_sha}. The first form of the "
           "program is " + nm("kvmini4_load_src") + " ({ld1_lines} lines, binary kvmini4.load, {ld1_sha})" + ref(13) + "."),
        "Usage, word for word from the head of the file: " + (code(D["ld_usage"]) if D.get("ld_usage") else "not found in the file") + ". The line still carries the "
        "program name of the first form.",
        ("The command of the headline run, built from the run script " + nm("kvmini4_run10_script") + ": " + code("%s %s %s" % (cmd["prog"], cmd["lab"], cmd["str"])) +
         ". First list: the CPUs of the lab threads. Second list: the CPUs of the reading threads. The thread lines of the output file name the same lab CPUs (" +
         esc(cmd["seen"]) + ").") if cmd else "The command of the headline run could not be read from the run script.",
        ("Build line of the first form, word for word from the note of the main session" + ref(17) + ": " + code(mb.group(1)) + ". The note says that the single "
         "program is built the same way from kvmini4_load2.c. No stored file holds a build line with that file name. The head of the source file gives the line of "
         "kvmini4.c" + ((": " + code(D["ld_build_head"])) if D.get("ld_build_head") else "") + ".") if mb else "The build line was not found in the note of the main session.",
        f2("The runs before run 10 used the first form. Run 10 ran both forms in one block: {ld_pct2} and {ld_rep_pct2} with separate thread records against "
           "{ld_first_pcts} with the first form."),
    ]))
    a.append(excerpt("kvmini4_load2_src", [(r"^typedef struct \{$", r"aligned\(128\)\)\) worker_t;"), (r"^static _Atomic int g_stream_stop", r"^\}$"),
                                           (r"^int main\(", r"usleep\(1000\)"), (r"g_w\[i\]\.cpu = cpus\[i\];", 7), (r"atomic_store\(&g_stream_stop, 1\);", 2)],
                     "The code of the reading threads in kvmini4_load2.c. The record worker_t holds the state of one lab thread, on two cache lines of its own. The "
                     "function stream_thread() is a reading thread: it reads 48 MiB of its own memory again and again. main() starts the reading threads first and "
                     "waits until each has touched its memory. Then it starts the lab threads. It stops the reading threads after the last measured round."))
    a.append(cutp("The first form and the check of its compiled code, from the design row of run 9", "Design of run9 on andoria-07", None, r"RULES fixed before the run:"))
    a.append(cutp("Rule and expectation of run 9", "Design of run9 on andoria-07", r"RULES fixed before the run:"))
    a.append(cutp("Result of run 9, up to its reading", "Result of run9 (andoria-07", None, r"READING:"))
    a.append(bold("Every step of run 9 (first form)") + G.table_ld(D, "r9"))
    a.append(cutp("The finding of the code reviewer on the thread records, and the design of run 10 with its rule", "Reviewer finding on the frame of the C programs"))
    a.append(cutp("Result of run 10", "Result of run10 (andoria-07"))
    a.append(bold("Every step of run 10 (both forms)") + G.table_ld(D, "r10"))
    a.append("<h3>The place effect on the Intel CPU in the lab program: finding 2 of part 1 in full, and the eight points behind it</h3>" + U["p8"]["s72"] + li(f2(x) for x in D.get("f2_full") or []))
    a.append("<h3>The scans under load on both machines (the figure that earlier versions showed in part 1)</h3>" + G.figure(G.chart_loadscans(D), f2(
        "Intel scan: the five largest values lie at W {c_sc_i_top5} ({c_sc_i_top5_v}). The AMD copy scan gives {c_sc_a_at_top5} at these offsets, against a mean of "
        "{c_sc_a_mean} over its scan. Among the eight largest AMD values, those at W {c_sc_low_offs} ({c_sc_low_a}) lie below the mean of the Intel scan on the Intel "
        "CPU ({c_sc_low_i} against {c_sc_i_mean}). Rank correlation of the two copy scans: {cor_amd_C_intel_C_rank}, measured under two different copy codes, and with the second array of the Intel threads at places that were not set."), f2(
        "Figure 19. W at {sc_amd_C_n} offsets, each against W at 1,088. AMD machine: {sc_amd_R_lab} lab threads beside {sc_amd_R_str} reading threads, and "
        "{sc_amd_C_lab} beside {sc_amd_C_str} threads that copy by memcpy (non-temporal stores on this machine). Intel machine: {i7_lab} lab threads beside "
        "{i7_copy_threads} threads that copy by memcpy (rep movsb on this machine). Bars: standard error" + ref(13) + ".")) + "<p>%s</p>" % f2(
        "In percent the largest value of the AMD copy scan (W at {c_sc_peak_a}) is {c_sc_x_pct} the largest value of the Intel scan (W at {c_sc_peak_i}). In time "
        "it is {c_sc_x_time}. The Intel visit under this load is {c_sc_visit_x} as long ({c_sc_i_visit} against {c_sc_a_visit}). The two scans ran two different "
        "copy codes. The AMD scan under reading threads (up to {sc_amd_R_max}) has no Intel state at an equal load."))

    # B. the lab copy whose stream threads can write
    src3 = I.text("kvmini4_load3_src") or ""
    mu3 = re.search(r'"usage: (\[KV_STREAM[^"\\]*)', src3)
    b = ["<h3>The lab copy kvmini4.load3: stream threads that can write</h3>"]
    b.append(li([
        f2("The file: " + nm("kvmini4_load3_src") + ", {ld3_lines} lines, binary kvmini4.load3 (SHA-256 sum, first 16 digits: {ld3_sha}). It is kvmini4_load2.c with "
           "one change: the environment variable KV_STREAM chooses what a stream thread does with its 48 MiB."),
        "The four modes. read: the thread reads its memory (a reading thread). fill: it writes with ordinary stores, so the CPU reads each line before it writes it. "
        "nt: it writes with non-temporal stores, which do not read the line first. copy: it copies 24 MiB into another 24 MiB by calls of the C library function "
        "memcpy, 1 MiB for each call (the compiler replaced the store loop of the source by this call).",
        "Usage, word for word from the source: " + (code(mu3.group(1)) if mu3 else "not found in the file") + ".",
        "The program prints the rate of every stream thread in GB/s. The read-out tool hello/load3_read.py makes two measures from the output. M1 is the visit of the "
        "lab threads with W at 1,088 under the load, divided by their visit without stream threads. M2 is the rate of a stream thread under the load, divided by the "
        "rate of one stream thread alone in that mode.",
    ]))
    b.append(excerpt("kvmini4_load3_src", [(r"^static _Atomic int g_stream_stop", r"^\}$"), (r'const char \*smode = getenv\("KV_STREAM"\)', r"usleep\(1000\)"),
                                           (r"static double srate\[1024\]", 3), (r"atomic_store\(&g_stream_stop, 1\);", 13)],
                     "The stream threads of kvmini4_load3.c: the record stream_t, the function stream_thread() with its four modes, the lines of main() that read "
                     "KV_STREAM and start the threads, and the lines that compute and print the rates."))
    b.append(cutp("The lab copy and its checks at the desk, from the design row", "Design: lab copy kvmini4_load3.c", None, r"EXPECTATIONS:"))
    if cpy_t:
        b.append(bold("Found after the runs: the copy mode is a call of the C library function memcpy"))
        b.append(cutp("The finding, from the design row of its control runs", CPY_T, None, r"New lab copy"))
        pts = ["The list of the four modes above describes the copy mode by the source code. In the compiled program the copy is a call of memcpy (a function of the "
               "C library that copies a block of memory). The C library chooses the instructions of that copy on each machine."]
        if cfix:
            pts += [
                "The control runs read the instructions of the copy threads (result rows of %s UTC, quoted below). On the AMD machine the copy ran a loop of the C "
                "library with non-temporal stores. On the Intel machine it ran the instruction rep movsb (one instruction that copies a block)." % cfix["when"][-5:],
                "So every comparison of the two CPUs under the copy load on this page compares two different copy codes: the scans under load (Figure 19), the table of the two "
                "machines side by side, the control runs (run 8 and run 13), the cache-ways test and the size table. Finding 2 of part 1 uses the runs with the copy "
                "instructions set in the program itself. The record corrects the size comparison: "
                + cut(CPY_I, r"CORRECTION of earlier rows:"),
                "Where this page says \"copy load\" or \"threads that copy\" for the AMD CPU, the stream threads read their source and wrote with non-temporal "
                "stores. The record: " + cut(CPY_A, r"CORRECTIONS of earlier rows:"),
                "The control runs have their own subsection below (control of the copy load): the compiled copy code, the instruction samples, every step of "
                "both runs and the comparison for each copy code.",
            ]
        else:
            pts += [
                "This page has no check of these instructions. The comparisons of the two CPUs under the copy load compare the same mode of the same program: "
                "finding 2 of part 1, the table of the two machines side by side, the control runs and the size table. They do not show that the copy threads ran "
                "the same instructions on both machines.",
                "The program prints a count of line transfers for each mode (code above). For the copy mode that count is not checked.",
                "The control runs for this point: " + esc(cpy_state),
            ]
        b.append(li(pts))

    # C. kinds of stream load on the AMD CPU
    c = ["<h3>Kinds of stream load on the AMD CPU (run 11)</h3>"]
    c.append(cutp("The expectations E1 to E3, fixed before the run", "Design: lab copy kvmini4_load3.c", r"EXPECTATIONS:"))
    c.append(li([
        f2("{a11_steps} steps on andoria-07, started at {a11_start}. Load average before: {a11_load}" + ref(13) + "."),
        f2("Reading threads, 6 loaded cache groups: {a11_read6_starts}. The program of finding 1 in the same block: {a11_read6_ld2}. 5 groups: {a11_read5_2}. 4 groups: "
           "{a11_read4_2}. Control with W at 1,088 on both sides: {a11_read6_ctl}. Without stream threads: {a11_none}. With one stream thread: {a11_one_rng}."),
        f2("Threads that write with ordinary stores: {a11_fill3_2} with 3 loaded cache groups, {a11_fill4_2} with 4, {a11_fill5_2} with 5, {a11_fill6_2} with 6."),
        f2("Threads that copy: {a11_copy3_2} with 3 loaded cache groups, {a11_copy4_2} with 4, {a11_copy5_2} with 5, {a11_copy6_2} with 6. These are the four states "
           "of run 11. Over all {p9_copy64_n} starts of the runs 11 to 15 under a copy with non-temporal stores, with W at 64 against 1,088, the range is {p9_copy64_rng}."),
        f2("Threads that write with non-temporal stores: {a11_nt4_2} with 4 loaded cache groups, {a11_nt5_2} with 5, {a11_nt6_2} with 6. With 6 groups this load slows "
           "the lab visit {a11_nt_m1} (M1), and a stream thread keeps {a11_nt_m2} of its own rate (M2)."),
        f2("Rate of one stream thread alone: {a11_solo_read} (read), {a11_solo_fill} (ordinary stores), {a11_solo_nt} (non-temporal stores), {a11_solo_copy} (copy)."),
    ]))
    c.append(cutp("The outcome of the three expectations, from the result row", "Result of run11 on andoria-07", r"E1 HOLDS:"))
    c.append(bold("Every step of run 11") + "<p>%s</p>" % esc(G.l3_ref_note(D, "a11")) + G.table_l3(D, "a11"))

    # D. scans under load on the AMD CPU
    d = ["<h3>Scans under load on the AMD CPU (run 12)</h3>"]
    d.append(cutp("Design of the scans", "Design: second Intel heavy-load test", r"AMD run12", r"READING RULE:"))
    d.append(cutp("The expectation for the scans, fixed before the run", "Design: second Intel heavy-load test", r"EXPECTATION for the AMD scans:"))
    d.append(li([
        f2("{a12_steps} steps on andoria-07, started at {a12_start}. Load average before: {a12_load}" + ref(13) + "."),
        f2("State with reading threads ({sc_amd_R_lab} lab threads and {sc_amd_R_str} reading threads in 6 cache groups): {sc_amd_R_n} offsets of W, each against W at "
           "1,088, give {sc_amd_R_rng}. Highest at {sc_amd_R_max_at}, lowest at {sc_amd_R_min_at}. Control with W at 1,088 on both sides: {a12_R_ctl}. W at 64 against "
           "1,088 again at the end of the block: {a12_R_end}. M1 {sc_amd_R_m1}, M2 {sc_amd_R_m2}."),
        f2("State with copy threads ({sc_amd_C_lab} lab threads and {sc_amd_C_str} copy threads in 4 cache groups): {sc_amd_C_rng} at {sc_amd_C_n} offsets. Highest at "
           "{sc_amd_C_max_at}, lowest at {sc_amd_C_min_at}. Control: {a12_C_ctl}. W at 64 against 1,088 again at the end: {a12_C_end}. M1 {sc_amd_C_m1}, M2 "
           "{sc_amd_C_m2}."),
        f2("Under load the curve is the known curve of the program without stream threads. With W at 0 the two values are {sc_load_pair}, measured with two different "
           "lists of lab threads. Rank correlation with the scan "
           "without stream threads: {cor_amd_R_amd_0_rank} (reading threads) and {cor_amd_C_amd_0_rank} (copy threads) over {cor_amd_R_amd_0_n} shared offsets. The "
           "two scans under load agree at {cor_amd_R_amd_C_rank}. Against tron's own scan: {cor_amd_R_tron_rank} and {cor_amd_C_tron_rank}."),
    ]))
    d.append(cutp("The result row, from its correlations on", "Result of the scans run12 on andoria-07", r"CORRELATIONS"))
    d.append("<p>%s</p>" % esc(
        "A correction of this row: its words \"about 25 times larger\" are withdrawn. They give the ratio at one offset (W at 0) in percent of the visit. The scan "
        "without stream threads had another list of lab threads than the scans under load. So a ratio between these scans is not a ratio for one layout (section 9)."))
    d.append(bold("The scans side by side") + "<p>A pair value is the visit with W at the offset against the visit with W at 1,088, in percent. The standard error "
             "stands in brackets. The last columns give the Intel scans of the next subsection.</p>" + G.table_scan34(D))
    d.append(bold("Correlations of the scans (file " + nm("scan_compare") + ")") + G.table_cor(D))
    d.append(bold("Every step of run 12") + "<p>%s</p>" % esc(G.l3_ref_note(D, "a12")) + G.table_l3(D, "a12"))

    # E. the heavy-load tests on the Intel CPU
    e = ["<h3>The heavy-load tests on the Intel CPU (run 6 and run 7 on delphi-3b35)</h3>"]
    e.append(cutp("The first test: design, rule and readings, fixed before the run", "Design: heavy-load test on delphi-3b35 with kvmini4.load3"))
    e.append(cutp("The second test: design, fixed before the run", "Design: second Intel heavy-load test", None, r"AMD run12"))
    e.append(cutp("The second test: reading rule", "Design: second Intel heavy-load test", r"READING RULE:", r"EXPECTATION for the AMD scans:"))
    e.append(li([
        f2("First test (run 6): {i6_steps} steps, started at {i6_start}. Load average before: {i6_load}. {i7_lab} lab threads, and up to {sc_intel_N_str} stream "
           "threads on both hardware threads of other cores" + ref(13) + "."),
        f2("Pair values of W at 64 against 1,088, for the smaller and for the larger number of stream threads of the test: reading threads {i6_B_read}, threads that only write with ordinary "
           "stores {i6_B_fill}, threads that only write with non-temporal stores {i6_B_nt}, copy threads {i6_B_copy}."),
        f2("M1 and M2 with {sc_intel_N_str} stream threads: reading threads {i6_B72_read_m1} and {i6_B72_read_m2}, threads that only write with ordinary stores {i6_B72_fill_m1} and "
           "{i6_B72_fill_m2}, threads that only write with non-temporal stores {i6_B72_nt_m1} and {i6_B72_nt_m2}, copy threads {i6_B72_copy_m1} and {i6_B72_copy_m2}. The AMD state with reading threads "
           "has {a11_read_m1} and {a11_read_m2}."),
        f2("Scan under threads that only write with non-temporal stores: {sc_intel_N_n} offsets inside {sc_intel_N_rng}, with the lab visit slowed {i6_nt_m1}."),
        f2("Second test (run 7): {i7_steps} steps, started at {i7_start}. Load average before: {i7_load} in the head line of the output file. {i7_copy_threads} copy "
           "threads: W at 64 gives {i7_w64} in {i7_w64_n} starts, W at 0 {i7_w0}, W at 2,560 {i7_w2560}, W at 512 {i7_w512}, W at 1,600 {i7_w1600}. Control with W at "
           "1,088 on both sides: {i7_ctl}."),
        f2("{i7_w64_slower} thread values of the starts with W at 64 are above zero ({i7_w64_thr}). {i7_row_share} of the visit difference lies in the first timer interval (the prepare step and the row loop) "
           "({i7_row_share_n} steps of run 7 with a difference above 100 ns)."),
        f2("Growth with the load: 12, 24, 36 and 72 copy threads give {i7_grow}. {i7_copy_threads} threads that write with ordinary stores: {i7_fill} (control "
           "{i7_fill_ctl})."),
        f2("Scan under the copy load: {sc_intel_C_n} offsets, {sc_intel_C_rng}. Highest at {sc_intel_C_max_at}, lowest at {sc_intel_C_min_at}. M1 {sc_intel_C_m1}, M2 "
           "{sc_intel_C_m2}. Rank correlation with the AMD scan under the copy load: {cor_amd_C_intel_C_rank} ({cor_amd_C_intel_C_n} offsets), measured under two different copy codes, and with the second array of the Intel threads at places that were not set. The values of all "
           "offsets stand in the table of the scans above."),
    ]))
    e.append(cutp("Verdict of the first test by its rule, and what the run adds", "Result of the first heavy-load test on delphi-3b35", r"BY THE RULE of the row of 03:"))
    e.append(cutp("Verdict of the second test by its reading rule, and what the result changes", "Result of the second heavy-load test on delphi-3b35",
                  r"BY THE RULE of the row of 04:"))
    e.append(bold("The two machines side by side for each kind of stream load") + "<p>%s</p>" % f2(
        "This comparison was defined after the results were seen. The rule that was fixed before the first test asked for a match to the AMD state with reading "
        "threads by both measures, and no Intel state met it. A pair value is that of W at 64 against 1,088 unless the cell names another offset.") + G.table_like(D) + X7["like_note"] + cpy_p)
    e.append(bold("Every step of run 6 on delphi-3b35") + "<p>%s</p>" % esc(G.l3_ref_note(D, "i6")) + G.table_l3(D, "i6"))
    e.append(bold("Every step of run 7 on delphi-3b35") + "<p>%s</p>" % esc(G.l3_ref_note(D, "i7")) + G.table_l3(D, "i7"))

    # F. the control runs
    f = ["<h3>Control runs of the copy-load effect (run 8 on delphi-3b35, run 13 on andoria-07)</h3>"]
    f.append(cutp("Design and expectations Ea to Ef, fixed before the runs", "Design: control runs of the copy-load effect"))
    f.append(li([
        f2("Intel CPU (run 8): {i8_steps} steps, started at {i8_start}, load average before {i8_load}. {i7_lab} lab threads and {i7_copy_threads} copy threads, as in "
           "run 7" + ref(13) + "."),
        f2("Without the copy threads the pairs give {i8_none_rng} ({i8_none_n} steps), and the control gives {i8_none_ctl}. So the Intel effect comes with the load."),
        f2("Under the copy load W at 2,560 against 1,088 gives {i_w2560} in {i_w2560_n} starts of run 7 and run 8 ({i_w2560_us} for each visit). The lab threads "
           "give {i_w2560_thr}."),
        f2("With the pair swapped (W at 1,088 against 2,560) the value is {i8_swap}. {i8_swap_neg}, and {i8_swap_pos}. The sign turns, so the effect belongs to the "
           "place."),
        f2("With a prefetch request 8 rows ahead the effect is gone: W at 2,560 {i8_pf_w2560}, W at 0 {i8_pf_w0}, W at 64 {i8_pf_w64}, control {i8_pf_ctl}. The "
           "request also shortens the visit under the load with W at 1,088 on both sides: {i8_pf_us} against {i8_nopf_us} ({i8_pf_less} less)."),
        f2("AMD CPU (run 13): {a13_steps} steps, started at {a13_start}, load average before {a13_load}. The copy state of run 12: {sc_amd_C_lab} lab threads and "
           "{sc_amd_C_str} copy threads in 4 cache groups."),
        f2("W at 2,560 against 1,088: {a13_w2560}. W at 64: {a13_w64}. Pair swapped: {a13_swap}. Control: {a13_ctl}. Without stream threads: {a13_none} (W at 64) and "
           "{a13_none_w2560} (W at 2,560)."),
        f2("With the prefetch request: W at 2,560 {a13_pf_w2560} ({a13_pf_cut_rng} less), W at 64 {a13_pf_w64} ({a13_pf_w64_cut} less), W at 0 {a13_pf_w0}, control "
           "{a13_pf_ctl}. Visit with W at 1,088 on both sides: {a13_pf_us} against {a13_nopf_us} ({a13_pf_less} less)."),
    ]))
    f.append(bold("Outcome of the expectations") + li([
        "The main session reads the outcome as follows" + ref(17) + ". Ea holds. Eb holds. Ec: the effect answers to the request. Ed holds for the pair, and the "
        "swapped value lies outside its range. Ee holds. Ef holds at the low end.",
        f2("Ec in numbers: the pair value with the request divided by the value without it is {i8_pf_ratio} (W at 2,560, two starts)."),
        f2("Ed in numbers: the swapped pair gives {a13_swap}. The range written before the run was {a13_swap_rule}. The value lies {a13_swap_out} outside it."),
        f2("Ee in numbers: the pair value with the request divided by the value without it is {a13_pf_ratio} at W 2,560 and {a13_pf_w64_ratio} at W 64."),
        "The Intel run, word for word from its result row: " + cut("Result of the Intel control run", r"WITHOUT stream threads"),
        "The AMD run, word for word from its result row: " + cut("Result of the AMD control run13", r"WITHOUT stream threads"),
    ]))
    f.append(bold("Every lab thread of the swapped step on the Intel CPU") + G.table_thr(D, "i8", "K: copy 72, pair swapped, W 1088 against 2560"))
    size_rows = [
        ["Largest loss for each visit, in time", f2("{a_max_us}"), f2("{i_w2560_us} (W at 2,560, {i_w2560_n} starts)"), f2("{x_time}")],
        ["The same, in percent of the visit", f2("{a_max_pct}"), f2("{i_w2560_rng}"), f2("{x_pct}")],
        [f2("Mean over the {sc_amd_C_n} offsets of the scans, in time"), f2("{a_mean_us}"), f2("{i_mean_us}"), f2("{x_mean}")],
        [f2("Mean over the {sc_amd_C_n} offsets, in percent"), f2("{a_mean_pct}"), f2("{i_mean_pct}"), f2("{x_mean_pct}")],
        [f2("The {o40_n} offsets where the AMD CPU loses more than 40 %, in time"), f2("{o40_amd_us}"), f2("{o40_intel_us}"), f2("{o40_x}")],
    ]
    f.append(bold("The size of the effect on the two CPUs under the memcpy copy (two different copy codes)") + G.table(
        ["Measure", "AMD CPU, memcpy copy (non-temporal stores)", "Intel CPU, memcpy copy (rep movsb)", "AMD against Intel"], size_rows) + "<p>%s</p>" % f2(
        "The ratios in percent are larger than the ratios in time, because the Intel visit under the load is longer: {x_visit} with W at 1,088 on both sides. The "
        "table is the record of the earlier comparison. With the same copy instructions on both machines the AMD loss is {q_x_rng} the Intel loss where the Intel "
        "effect shows (subsections on the control of the copy load and on the place of the query row source, below)."))
    if G.row_part(rows, "Look at both machines after the control runs", r"Also recorded here:"):
        f.append(cutp("The same comparison in the record", "Look at both machines after the control runs", r"Also recorded here:", r"An earlier read-out of mine"))
    f.append(cpy_p)
    f.append(bold("Every step of the control run on the Intel CPU (run 8)") + "<p>%s</p>" % esc(G.l3_ref_note(D, "i8")) + G.table_l3(D, "i8", True))
    f.append(bold("Every step of the control run on the AMD CPU (run 13)") + "<p>%s</p>" % esc(G.l3_ref_note(D, "a13")) + G.table_l3(D, "a13", True))
    f.append(X7["ways"] + X7["copy"] + X7["qsrc"])

    # G. loaded cache groups, the memory read test
    g = ["<h3>Loaded cache groups on the AMD CPU, and the memory read test on both machines</h3>"]
    g.append(G.figure(G.chart_groups(D), f2(
        "With reading threads the AMD delay starts between 4 and 5 loaded cache groups. One AMD thread reads less when more threads read. One Intel core nearly keeps "
        "its rate when other cores read."), f2(
        "Figure 18. Left: {ld_lab_n} or fewer lab threads on andoria-07, W at {ld_slow_w} against {ld_fast_w}, for each number of loaded cache groups. Right: the "
        "memory read test on one CPU half of andoria-07 and on delphi-3b35. Sources" + ref(13) + ref(15) + ".")))
    g.append(li([
        f2("Own array: a thread is slow only when its own softmax array is at a slow place. When only the arrays of the second CPU half move, that half loses "
           "{r8_onlyB1}, and the first half changes by {r8_onlyB_A}. When only the arrays of the first half move, that half changes by {r8_onlyA} and the second "
           "half by {r8_onlyA_B}."),
        f2("Load: with 1 to 12 lab threads and no reading threads no layout loses time ({small_rng}, {small_n} steps), also with 8 busy cores in one cache group "
           "({small_8}). {ld_lab_n} lab threads with 6, 12 and 24 reading threads in their cache groups lose {r8_s6}, {r8_s12} and {r8_s24}. Loaded cache groups with "
           "the first form of the program: 4 give {ld1_g4_pct}, 5 give {ld1_g5_pct}, 6 give {ld1_g6_pcts}. With separate thread records: {ld_g4_pct2}, {ld_g5_pct2}, "
           "and {ld_pct2} and {ld_rep_pct2}. All 12 groups: {ld1_all12_A} in the first CPU half and {ld1_all12_B} in the second."),
        f2("Measured difference of the two machines under reading threads: one AMD thread reads {mb_a12_0} when 12 threads of a CPU half read, and {mb_a24_0} when 24 "
           "read. One Intel core reads {mb_i24b} and {mb_i36b} when 24 and 36 cores read beside the lab threads (up to {il_total_max} in all). So under reading "
           "threads the Intel memory path had room, and the AMD memory path had none. Under threads that write the Intel memory path had no room either: the lab "
           "visit took {i6_nt_reach} its time without load (heavy-load tests above)."),
    ]))
    g.append(cutp("Run 7, rules and expectation", "Design of run7 on andoria-07", r"RULES fixed before the run:"))
    g.append(cutp("Run 7, result up to its consequences", "Result of run7 (andoria-07", None, r"WHAT FOLLOWS:") + corr_note("Result of run7 (andoria-07"))
    g.append(bold("Every step of run 7") + G.table_ld(D, "r7"))
    g.append(cutp("Run 8, rules and expectation", "Design of run8 on andoria-07", r"RULES fixed before the run:"))
    g.append(cutp("Run 8, result up to its consequences", "Result of run8 (andoria-07", None, r"WHAT FOLLOWS:") + corr_note("Result of run8 (andoria-07"))
    g.append(bold("Every step of run 8") + G.table_ld(D, "r8"))
    g.append(bold("The memory read test of 2026-11-28 on two AMD machines") + "<p>%s</p>" % f2(
        "andoria-07: one CPU half alone reads {mb07_alone}, both halves of a socket together {mb07_both} (first half {mb07_both_A}, second half {mb07_both_B}). "
        "andoria-11: one half alone {mb11_alone}, both halves together {mb11_both} ({mb11_both_A} and {mb11_both_B})" + ref(16) + ". So andoria-07 has the weaker "
        "memory system of the two, and it shares the throughput unevenly between its CPU halves.") + G.table_mb1128(D))

    # H. what the delay needs
    needs = [
        ("The thread's own softmax array at a slow place",
         "Only the threads of the second CPU half move W: {r8_onlyB} for them. Only the threads of the first half move W: {r8_onlyA} for them (run 8)."),
        ("Other cores of the socket that read lines through the caches",
         "1 to 12 lab threads and no stream threads: {small_rng} ({small_n} steps). {km4_threads} lab threads and no stream threads: {pt_usual_B} in the second CPU "
         "half and {pt_usual_A} in the first. Reading threads: 5 loaded cache groups {ld1_g5_pct}, 6 groups {ld1_g6_pcts}, all 12 groups {ld1_all12_A} and "
         "{ld1_all12_B} (run 9). Threads that write with ordinary stores or copy give the delay with fewer groups: {a11_fill3_2} with 3, {a11_copy4_2} with 4. "
         "Threads that write with non-temporal stores give none: {a11_nt_rng} (run 11)."),
        ("The load in the cache groups of the lab threads, in more than one group",
         "Reading threads in the other CPU half: {r7_other_rng}. Reading threads on other cores of the same half: {r7_same} (run 7) and {r8_s24} (run 8). One lab "
         "thread with 7 reading threads in its own cache group: {r8_one_lab}. So one loaded cache group is not enough."),
        ("K rows from memory, on 1 GiB pages",
         "Scans without stream threads (chain 4b), highest value over the offsets: 4 KiB pages {h4b_y4k_max}, 32 MiB of rows for each thread {h4b_yb1024_max}, 8 MiB "
         "{h4b_yb256_max}, against {h4b_ref_max} in the reference scan and its repeat. Limits of the reviewer of the mechanism: these runs have no memory load at "
         "all, so this need is not tested apart from the load. No page-size run exists with the reading threads. 2 MiB pages alone were not tested."),
        ("4 or more query rows at the default pair",
         "W at {km4_slow_w} against {km4_fast_w}: {qr_amd_16_pcts} with 16 query rows, {qr_amd_8_pcts} with 8, {qr_amd_4_pcts} with 4, {qr_amd_2_pcts} with 2, "
         "{qr_amd_1_pcts} with 1. Limit of the reviewer of the reasoning: a scan of the build with 2 query rows over other offsets of W spans {qr_amd_2_scan}. So "
         "the border between 2 and 4 query rows comes from the choice of the pair."),
    ]
    h = ["<h3>What the delay needs on the AMD CPU: the list after the load tests</h3>"]
    h.append(G.table(["What the delay needs", "Measured values: visit with W at the slow place against the fast place"], [[esc(x), f2(y)] for x, y in needs], num_from=99))
    h.append("<p>%s</p>" % f2(
        "Two rows of the earlier list are withdrawn. \"2 to 4 busy threads in a cache group\": 8 busy cores in one cache group show no delay ({small_8}). \"The AMD "
        "system\": under a copy load the Intel CPU shows a place effect too ({i_w2560_rng} with W at 2,560). Whether it is the effect behind the AMD delay is not "
        "decided."))

    # I. the matched-load test on the Intel CPU
    m = ["<h3>The matched-load test on the Intel CPU (run 5 on delphi-3b35, reading threads)</h3>"]
    m.append(cutp("Design and rules, fixed before the run", "Design of the matched-load test on delphi-3b35"))
    m.append(li([
        f2("{il_lab_ns} lab threads with up to {il_stream_max} reading threads on {il_cores_max} other cores. {il_n} steps with a pair of two places of W: {il_rng}. "
           "Load average before: {i5_load}" + ref(13) + "."),
        f2("The rule asked for a lab visit that the load slows {il_rule_x}. The run reached a load factor of {il_fac_all_rng} ({il_fac_rng} with {il_stream_max} "
           "reading threads). The AMD run with the delay had {ld_fac}. So by the rule the load was not matched."),
        f2("Observation inside the range of \"no effect\": under the heaviest load the three slow places give {il_heavy_rng}, and the control gives {il_heavy_ctl}. "
           "This run did not exclude a small place effect. The later tests under a copy load showed a place effect (above). Whether it is of the AMD kind is not "
           "decided."),
        f2("All reading threads together read {il_totals}. One core reads {mb_i24b} and {mb_i36b} beside the lab threads when 24 and 36 cores read, {mb_i24} alone "
           "with 24 threads, and {mb_i48} with 48."),
    ]))
    m.append(cutp("The result row of the main session", "Result of the matched-load test on delphi-3b35 (03:27:08"))
    m.append("<p>%s</p>" % f2(
        "Note to the last part of this row: the Intel memory path had room under reading threads. Under threads that write it had none: the lab visit took "
        "{i6_nt_reach} its time without load. Under a copy load the Intel CPU shows a place effect (heavy-load tests above)."))
    m.append(cutp("Verdict by the rules, from the result row of the Intel worker", "Result of the matched-load test on delphi-3b35 (Intel worker", r"VERDICT BY THE RULES:",
                  r"STEP TIMES"))
    m.append("<p>The reviewer of the mechanism names limits of this test. They stand in section 6, limits of the captures and of the mechanism reading (third point of "
             "the second list).</p>")
    m.append(bold("Every step of the matched-load test") + G.table_il(D))
    U["s7_top"] = "".join(a + b + c + d + e + f + g + h + m)

    U["s7_4b_note"] = "<p>%s</p>" % f2(
        "These scans ran without stream threads. With {km4_threads} lab threads their values are means over two unlike CPU halves (runs with one value for each "
        "thread, below). What the delay needs after the load tests: the list near the top of this section.")
    U["s7_intel_note"] = "<p>%s</p>" % f2(
        "Note: the runs of this subsection had no stream threads. Under a copy load the lab copy with stream threads shows a place effect on the Intel CPU "
        "({sc_intel_C_rng} at {sc_intel_C_n} offsets, heavy-load tests above). So the flat curves of this subsection hold for the loads that were tried in them.")
    src4 = I.text("kvmini4_src") or ""
    old_line = "kvmini4 ITSELF HAS NOT BEEN MEASURED on the AMD machine yet"
    U["s7_code_note"] = ("<p>The head comment of kvmini4.c still says: <q>%s</q>. That line is outdated: the runs of this section measured the program. The source "
                         "is not edited, because the hash of its binary is recorded.</p>" % esc(old_line) if old_line in src4 else "") + \
        "<h3>Limits of the C programs (code reviewer)</h3>" + lim_html("Code", "Limits from the reviewer of the code")
    qlim = [t for k, t in note_blocks("update6_spec", r"^### 3\.3 The reviewer of the reasoning") if k == "li"]
    U["s7_qr"] = G.figure(G.chart_qrows(D), f2(
        "Without stream threads the AMD CPU loses time with {qr_amd_valid_span} query rows at the default pair. On the Intel CPU every value of this test lies inside {qr_intel_maxabs}, also at the "
        "same row loop time (bold)."), f2(
        "Figure 16. Left: kvmini4 with 16 to 1 query rows, W at {km4_slow_w} against {km4_fast_w}, without stream threads. Right: with busy work in registers (100 % "
        "= without it). Source" + ref(13) + ".")) + (
        "<p>Limits of the query-row series, the rate tests and the Intel runs of this section, from the reviewer of the reasoning. Word for word from the note of the "
        "main session%s. The numbers are those of the reviewer:</p>%s" % (ref(17), li("<q>%s</q>" % G.md_inline(x) for x in qlim)) if qlim else "")

    # ---- section 8: loads ---------------------------------------------------------------------------------------------
    trs8 = []
    for ph in ("Result of run6 (andoria-07", "Result of run7 (andoria-07", "Result of run8 (andoria-07", "Result of the capture perf6", "Result of run9 (andoria-07",
               "Result of the matched-load test on delphi-3b35 (03:27:08", "Result of the counter block perf7", "Result of run10 (andoria-07",
               "Result of run11 on andoria-07", "Result of the first heavy-load test on delphi-3b35", "Result of the scans run12 on andoria-07",
               "Result of the second heavy-load test on delphi-3b35", "Result of the counter block perf8", "Result of the Intel control run",
               "Result of the AMD control run13", "Result of the cache-ways test on the AMD machine", "Result of the cache-ways test on the Intel machine", "Result of the control of the copy load, AMD", "Result of the control of the copy load, Intel"):
        r = next(((w_, t_) for w_, t_, _ in rows if ph in t_), None)
        if r:
            trs8.append([esc(r[0]), "<q>%s</q>" % G.md_inline(r[1])])
    t8note = ("<p>%s</p>" % (esc(
        "A title gives the reading of its block at the time of the row. Later rows changed some of these readings. The title of the first heavy-load test on the "
        "Intel CPU says that no place is slow in any state. The second test found a place effect under the copy load (section 7).") +
        " The title of the second test says \"of the same kind\" and \"all of it in the row loop\". The question of kind was not decided by the rule of that run, "
        "and the timer interval holds the prepare step too. The title of the scans under load says \"about 25 times larger\". That is the ratio at one offset in "
        "percent of the visit, between scans with different lists of lab threads (section 9). The record corrects these rows" + ref(1) + ": " + cut(X7["T_FIX"], r"\(2\) Row 04:05", r"\(5\) W at 64"))) \
        if any("no slow place" in r_[1] for r_ in trs8) else ""
    s = ["<h3>The run blocks since 2026-12-04 03:00 UTC</h3><p>The title of every result row gives the run times, the count of steps and the load average before the "
         "block. Word for word%s:</p>%s" % (ref(1), G.table(["Time of the state row (UTC)", "Title of the state row"], trs8, num_from=99) + t8note)]
    s.append("<p>%s</p>" % f2(
        "Load averages before the blocks, from the head lines of the output files. andoria-07: run 6 {r6_load}, run 7 {r7_load}, run 8 {r8_load}, run 9 {r9_load}, "
        "run 10 {r10_load}, run 11 {a11_load}, run 12 {a12_load}, run 13 {a13_load}. delphi-3b35: matched-load test {i5_load}, first heavy-load test {i6_load}, second "
        "heavy-load test {i7_load}, control run {i8_load}. A check file of our CPU set and the head line of an output file were written at different moments, so "
        "their load averages can differ."))
    s.append(bold("Looks at the machines and checks of our CPU set, read from the stored files" + ref(18)) + G.table_looks7(I))
    s.append(cutp("The looks around the matched-load test on delphi-3b35, from the row of the Intel worker", "Matched-load test on delphi-3b35: looks before and after",
                  r"BEFORE:", r"AFFINITY OF THE OTHER ACCOUNT:"))
    s.append(cutp("The look at both machines after the control runs", "Look at both machines after the control runs", None, r"Also recorded here:"))
    if G.row_time(rows, "Look at both machines after the cache-ways runs"):
        s.append(cutp("The look at both machines after the cache-ways runs", "Look at both machines after the cache-ways runs"))
    s.append(X7["looks"])
    U["s8"] = "".join(s)

    # ---- section 9: wrong predictions and errors ------------------------------------------------------------------------
    rem = lambda rx, title: " ".join("<q>%s</q>" % G.md_inline(x[2]) for x in record_remarks(rows, rx, title)) or "no sentence found in the record."
    note35 = [t for k, t in note_blocks("update7_spec", r"^### 3\.5 Record note") if k == "p"]
    m68 = re.search(r"you computed [^:;()]*? from the thread values", I.text("update6_spec") or "")
    s9 = [
        f2("Load prediction 1, \"the second CPU half alone still shows the delay\": the second half alone gives {r6_halfB_alone} (run 6). The record: ") +
        rem(r"^MY EXPECTATION", "Result of run6 (andoria-07"),
        f2("Load prediction 2, \"reading threads in the other CPU half bring the delay\": they give {r7_other_rng} (run 7). The record: ") +
        cut("Result of run7 (andoria-07", r"MY EXPECTATION WAS WRONG", r"NEW AND LARGE:"),
        f2("Load prediction 3, \"1 lab thread with 7 reading threads in its cache group shows the delay\": {r8_one_lab} (run 8). The record: ") +
        cut("Result of run8 (andoria-07", r"ONE busy cache group does not show it:", r"WHAT FOLLOWS:"),
        f2("Load prediction 4, \"the delay grows with the number of loaded cache groups\": 6 loaded groups give {ld1_g6_pcts}, and all 12 give {ld1_all12_A} in the "
           "first CPU half and {ld1_all12_B} in the second (run 9). The record: ") + cut("Result of run9 (andoria-07", r"NUMBER OF LOADED GROUPS", r"READING:"),
        f2("Load prediction 5, \"any heavy memory traffic gives the delay\" (expectation E2 of run 11): it fails for threads that write with non-temporal stores "
           "({a11_nt_rng}, with the lab visit slowed {a11_nt_m1}). It holds for threads that only write with ordinary stores and for threads that copy. The record: section 7, kinds of stream load."),
        f2("Earlier sentence \"the delay needs load on the cache group\": wrong. 8 busy cores in one cache group show no delay ({small_8}), and one lab thread with 7 "
           "reading threads in its cache group shows no delay ({r8_one_lab}). The corrections row below withdraws the words."),
        f2("Earlier sentence \"the delay is a property of the AMD system\": too wide. A reviewer found that no test had the Intel CPU in a load state that gives the "
           "delay on the AMD CPU. Under a copy load the Intel CPU shows a place effect too ({i_w2560_rng} with W at 2,560). Whether it is the effect behind the AMD delay is not decided."),
        "Earlier sentence \"the Intel CPU shows no slow place\": it held only for the loads tried then. The record: " +
        cut("Result of the second heavy-load test on delphi-3b35", r"WHAT THIS CHANGES:"),
        "The state before the heavy-load tests on the Intel CPU, in the wording that the verifier of the claims gave through the main session: <q>The Intel machine "
        "shows no offset effect in any tested state, also at the row loop time of the AMD run. The AMD machine shows the effect only in some load states of a socket, "
        "and the tests cannot show that an Intel run was in such a state. So the question 'why only on the AMD CPU' is not answered. Ruled out as the reason are the "
        "build and the row loop time of one thread.</q> Its first sentence no longer holds: the heavy-load test and the control run (state rows of %s and %s UTC) show "
        "an offset effect on the Intel CPU under a copy load. Its other sentences stand." % (when("Result of the second heavy-load test on delphi-3b35"),
                                                                                          when("Result of the Intel control run")),
        "The withdrawn sentences on the read rate of the K rows: section 7, limits of the query-row series (last point), and the corrections row below.",
        f2("A reviewer of the code found that the thread records of the first form of the program share cache lines. The program with separate records gives the same "
           "result: {ld_pct2} and {ld_rep_pct2} against {ld_first_pcts} in one block (run 10). The record: ") +
        cut("Reviewer finding on the frame of the C programs", None, r"LAB COPY"),
        f2("Control runs: the swapped pair on the AMD CPU gave {a13_swap}. The range written before the run was {a13_swap_rule}. The value lies {a13_swap_out} outside it."),
        f2("Found by the main session in an earlier version of this page: for the usual list of {km4_threads} threads the page gives {pt_usual_B} for the second CPU "
           "half. That is the mean difference of the threads of that half, divided by their mean visit. ") + (
            ("An earlier version gave other last digits: the mean of the percent values of the threads. The note of the main session%s: <q>%s</q>" % (
                ref(17), G.md_inline(m68.group(0)))) if m68 else ""),
        ("Found after the runs by the check workflow of the main session (state row of %s UTC): the copy mode of the C program is a call of the C library function "
         "memcpy. The record: %s Section 7 quotes the row under the lab copy kvmini4.load3." % (esc(cpy_t[-5:]), cut(CPY_T, r"So the words 'copy with", r"New lab copy")))
        if cpy_t else "",
        ("Corrections in the record after the control runs of the copy load (state rows of %s UTC). For the AMD machine: %s For the comparison of the two "
         "machines: %s This page keeps the values of the earlier runs and puts the correction beside them (finding 2 of part 1, section 7)."
         % (esc(cfix["when"][-5:]), cut(CPY_A, r"CORRECTIONS of earlier rows:"), cut(CPY_I, r"CORRECTION of earlier rows:"))) if cfix else "",
        ("Control runs of the copy load: failed predictions. The record: " + remq(r"X\d FAILS", "Result of the control of the copy load")) if cpy_res else "",
        ("The test of the cache-ways hypothesis (section 6): the prediction for the Intel CPU failed, and values of the validity check lie outside the ranges that "
         "were written before the runs. The record: " + rem(r"\(Pw\) FAILS|does NOT support the hypothesis|range that I wrote", "Result of the cache-ways test"))
        if ways_res else "",
        ("Corrections of earlier rows of the record after the check workflow and the control of the copy load (state row of %s UTC), word for word: %s"
         % (when(X7["T_FIX"]), cut(X7["T_FIX"])) + f2(" Since that row the test of the query row source added two steps with the prefetch request on the AMD machine. "
                                                      "With them the range of point (8) is {c_pf_cut_rng}.")),
        ("Note of the main session on its state row of %s UTC (the first heavy-load test), word for word%s: <q>%s</q>" % (
            when("Result of the first heavy-load test on delphi-3b35"), ref(17), G.md_inline(" ".join(note35)))) if note35 else "",
    ]
    U["s9"] = [x for x in s9 if x]

    # ---- section 10: what was not run -----------------------------------------------------------------------------------
    br = lambda t: t.replace("{", "{{").replace("}", "}}")
    U["s10"] = [
        "The C program on a second AMD machine: not run. It is the first missing run. andoria-07 has the weakest memory system of the AMD machines in the records "
        "({mb07_both} for each socket against {mb11_both} on andoria-11)" + ref(16) + ". So the size of the effect, the number of stream threads that it needs, and "
        "the split of the CPU halves can belong to this machine.",
        ("The capture on the Intel CPU in a state with the Intel effect: run on {ic_day} as a comparison between processes (section 6, The C program under the copy "
         "load). The comparison inside one process gave no result by its rule. The capture tool perf reported throttle events in all {icl_pair_runs} pair runs, "
         "and the rule excludes such a run. A repeat needs root (the administrator account): the kernel limit of the sample rate set back from {ic_limit_after} to "
         "{ic_limit_before} samples for each second before the runs. The kernel lowered that limit by itself during the capture. So a repeat also needs one of two "
         "steps: root turns the lowering off for the runs, or the capture reads the limit before and after every pair run and stops when it falls (capture record, "
         "section 15.10). Neither step was tried on the machine. The machine is shared, so the choice between the two steps is yours."
         if (D.get("p11") or {}).get("load_state") == "done" else
         "The capture on the Intel CPU in a state with the Intel effect: its read-out is missing in this build (note at the top of part 2)."),
        "Four tests that need no input: not run (section 11 gives each with its estimate). A scan of W at several places of the query row source on the Intel "
        "machine. A probe of the memory read time under the copy loads on both machines. The split of the cache groups on the AMD machine under the copy with "
        "ordinary stores. A match of the row loop time of the two machines.",
        "The lab copy with one value for each thread, built with 8 and with 4 query rows: not run.",
        "The C program with its K and V rows on the memory of the other socket (a test of \"latency alone\"): not run.",
        "A page-size run with stream threads, and a run on 2 MiB pages alone: not run.",
        "A run on all 72 cores of the Intel socket: not run. It waits for jhan (section 11). It concerns reading threads and threads that only write with ordinary "
        "stores, which our 48 cores do not bring to the AMD level. Under threads that only write with non-temporal stores the lab visit slows {p8_i_nt_m1}, but that "
        "load gives no delay on the AMD machine either.",
        ("" if ways_res else "The test of the cache-ways hypothesis (H2 of section 6). " + br(ways_txt)),
        ("Control runs of the copy load with fixed copy instructions (design row of %s UTC, section 7 under the lab copy kvmini4.load3): %s"
         % (cpy_t[-5:], br(cpy_state))) if (cpy_t and not cpy_res) else "",
    ]
    U["s10"] = [x for x in U["s10"] if x]
    needs5 = [
        f2("(1) The Intel machine in a load state that gives the delay on the AMD machine: done with the same copy instructions for three copy codes (section 7, "
           "control of the copy load). The choice of the states was made after the results were seen, and the two load measures M1 and M2 do not decide the delay "
           "(section 7, note under the table of the two machines side by side). Without the copy threads the pair gives {q_i_quiet_all}, and it turns its "
           "sign when swapped ({c_i10_swap})."),
        f2("(2) A scan in that state: done for {sc_intel_C_n} offsets of W under the memcpy copy (two different copy codes on the two machines), and for "
           "{q_places_n} places of the query row source (copy with ordinary stores on the Intel machine, copy with non-temporal stores on the AMD machine)."),
        "(3) A second AMD machine: not done.",
        "(4) One named part of the AMD core whose switch-off removes the delay while the fast place keeps its time: not done.",
        "(5) A measurement of the same part on the Intel CPU: not done.",
    ]
    U["s10_needs"] = "<h3>What a proved difference between the two systems needs, and the state of each point</h3><p>The list comes from the reviewer of the " \
                     "mechanism%s.</p>%s<p><b>A proved difference between the two systems is NOT covered.</b> A different size of the effect is the observation. No part and "\
                     "no setting of either system is named and tested as its cause.</p>" % (ref(17), li(needs5))

    # ---- section 11: what waits for jhan --------------------------------------------------------------------------------
    U["s11"] = [
        "Run <code>{sysctl}</code> on delphi-3b35 (back: the value {paranoid_after}). The capture on the Intel CPU needs it. The capture can now run in a state where "
        "the Intel CPU shows the effect: the copy load with W at 2,560 against 1,088. jhan offered to run the command" + ref(1) + ".",
        "Say whether the C program may run on a second AMD machine (andoria-11). It would show whether the size of the AMD effect belongs to andoria-07, whose memory "
        "system is the weakest in the records.",
        ("The test of the cache-ways hypothesis no longer waits for a decision: " + (
            "it has run (section 7, cache-ways test)." if ways_res else "it is designed in the record (section 6).")) if ways_t else
        "Say whether you want the test of the cache-ways hypothesis: a lab copy with extra 4 KiB arrays on the Intel CPU, to see whether its effect grows toward the "
        "AMD size. est. 1 hour.",
    ]

    # ---- references -----------------------------------------------------------------------------------------------------
    U["ref5"] = " The state row of 2026-12-01 18:19 UTC of the record " + nm("mech_record") + " gives the requests of the first-level stream prefetcher in tron."
    U["ref13"] = (" The single program with lab threads and reading threads: source " + nm("kvmini4_load2_src") + " (first form " + nm("kvmini4_load_src") +
                  "), outputs " + ", ".join(nm(k) for k in ("kvmini4_run7_amd", "kvmini4_run8_amd", "kvmini4_run9_amd", "kvmini4_run10_amd")) + ", run scripts " +
                  nm("kvmini4_run9_script") + " and " + nm("kvmini4_run10_script") + ", the matched-load test on the Intel CPU " + nm("kvmini4_run5_intel") +
                  ". The lab copy whose stream threads can write: source " + nm("kvmini4_load3_src") + ", read-outs on the AMD CPU " +
                  ", ".join(nm(k) for k in ("load3_run11_amd", "load3_run12_amd", "load3_run13_amd")) + ", on the Intel CPU " +
                  ", ".join(nm(k) for k in ("load3_run6_intel", "load3_run7_intel", "load3_run8_intel")) + " (the output text of each run lies beside its read-out), "
                  "the scans side by side " + nm("scan_compare") + ". Captures and counters of the long C program under load: samples " + nm("samples_i6") +
                  ", counters " + ", ".join(nm("counters_" + t) for t in ("c7a", "p7a", "c7n", "p7n", "c8n", "p8n", "c8f", "p8f")) + ", load program " +
                  nm("streamw_src") + ".")
    U["ref13"] += X7["ref13"]
    U["ref16"] = " The same test on andoria-11: " + nm("membw_1128_a11") + "."
    U["refs_new"] = [
        "Notes of the main session for this page, with the findings and limits of its reviewers: " + ", ".join(nm(k) for k in ("update6_spec", "update7_spec", "update7b_spec", "update7c_spec", "update7d_spec", "update8_spec", "update9_spec")) + ".",
        "Looks at the machines and checks of our CPU set before and after the runs of 2026-12-04: " + ", ".join(nm(k) for _, _, k in G.looks_all()) + ".",
    ]
    return U

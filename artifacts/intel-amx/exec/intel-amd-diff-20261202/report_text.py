"""intel-amd-diff-20261202: the prose and the page order of the result page. gen_report.py loads this file and calls
build(data, G): data = the stored read-outs by key (see gen_report.py), G = the module gen_report (chart helpers).

Words: side A = the array offset that is slow on the AMD CPU (512), side B = the fast offset (2,304, or 1,280 for
the softmax array alone). Verdict = the word that the rule of a test gives to an interval: "same", "differs" or
"open". Read-out = the stored output of one read-out script.

No number of a test is typed in this file. numbers(data) formats every value from the read-outs, and the sentences
below name them as {name}. A value without a read-out prints as "[no read-out: name]", so a missing test is
visible on the page. The sentences state what the numbers mean. They are written by hand after the last read-out.
"""
TITLE = "Intel AMD Difference Tests"
LIMIT_PCT = 1.17
NAMES = {"intel": "Intel CPU", "amd": "AMD CPU"}

# ---- prose (written by hand; numbers only through {name}) ----------------------------------------------------------
H1 = "Why only the AMD CPU loses time at the slow array offset: not answered, and narrowed to late K rows"
META = ("Tests of the plan <code>muse-glimmer/status/PR5666-intel-amd-difference.md</code> for tron PR 5666, run on "
        "2026-12-02 and 2026-12-03 (UTC) on delphi-3b35 (Intel Xeon 6962P) and andoria-b1a3 (AMD EPYC 9654). "
        "Record: <code>exec/intel-amd-diff-20261202/README.md</code>.")
SHORT = ["tron (the inference program under test) runs one attention layer about 2 % slower on the AMD CPU when one work array starts "
         "0 to 640 bytes after a memory page boundary (the slow offset), and the question why the Intel CPU shows no such loss is "
         "<b>not answered</b>.",
         "The tests rule out the run settings of the Intel runs and the count of users as the cause, and they speak against the pace of the loop "
         "and the size of the caches.",
         "They narrow it to one behaviour: at the slow offset the AMD CPU gets some stored key rows late in the loop that reads them, a prefetch "
         "request in software removes {t10a_T_removed} of the loss, and no test names the part of the AMD core that causes it."]
ANSWER = ["<b>No.</b> The plan counts the question as answered when one change removes the loss on the AMD CPU, or brings it to the Intel CPU, "
          "and that change is a named difference between the two systems [Ref1]. No test of this page reaches that.",
          "<b>Ruled out.</b> The AMD CPU shows the loss with every run setting of the Intel runs: one engine, 55 workers, 16 huge pages. "
          "The Intel CPU shows no loss in any test: with 4 users and with 16 users, with extra load on its first-level cache, and at each of 32 array offsets.",
          "<b>Narrowed.</b> The cost of the slow offset sits in the dot-product loop of the AMD CPU. There a part of the blocks takes longer, "
          "and the workers wait for each other longer. A prefetch request for the K rows removes the block difference between the two offsets: "
          "{t10a_T_D8_blk} with the request, against {t10a_T_D0_blk} without it. Without the request that is {t10a_T_D0_ns} for each key token. "
          "By the design of that test, the extra blocks are blocks whose K rows arrive late [Ref2]. "
          "Sampled reads of the root-cause work agree with it (exploring, two other machines with the same AMD CPU): at the slow offset "
          "8.1 % and 8.9 % of the reads of K rows miss the first-level cache, against 4.4 % and 4.3 % at a fast offset [Ref7].",
          "<b>One condition is new.</b> The AMD CPU shows no block difference with 1 and 2 users. It shows one with 4, 8 and 16 users.",
          "<b>Not known.</b> Which part of the AMD core brings a K row late at the slow offset. The counters of the root-cause work give one lead "
          "(exploring, AMD CPU only): at the slow offset the first-level stream prefetcher, one of the hardware prefetchers of the AMD core, makes "
          "5.5 % fewer requests that find their line in the second-level cache (923 against 977 for each million multiply-add operations "
          "of the loop), and 37 % more lines come into the first-level cache by demand [Ref7]. The counters do not say why that prefetcher "
          "asks for fewer lines, and no counter read of the Intel CPU exists. The test that switches the hardware prefetchers "
          "one by one needs root on an AMD machine [Ref1]. Two more results have no explanation: a layer time difference of {t10a_T_D8_layer} "
          "stays with the request, and the block difference falls from 8 users to 16 users.",
          "The words of the last column of the table. \"Not the difference\": the AMD CPU shows the loss with the value of the Intel runs. "
          "\"Not the difference on the AMD side\": the AMD CPU shows the loss with both values, and the Intel side could not be changed. "
          "\"Not supported\": the test of the explanation behind this item gave a result against its prediction, and the test does not cover "
          "every form of the item. \"Open\": a test fits the item and does not prove it. \"Not tested\": no test ran."]
TAKE = {"layer": "Every Intel dot lies inside the gray band. Every AMD dot lies to the right of zero, and the farthest one is the AMD CPU "
                 "in the set-up of the Intel runs.",
        "split": "On the AMD CPU the compute bars stay near zero. The wait for the other workers and the time between two jobs carry the difference.",
        "pace": "The two Intel marks lie on each other. The AMD dot lies to the right of its ring in both comparisons, and the AMD loop stays the faster one.",
        "slow": "The AMD CPU has a large share of slow blocks at both offsets, and the slow offset adds to it. The Intel CPU has almost none at either offset.",
        "t7": "The row with the wait at every key token lies to the right of the band, as the row without a wait does. "
              "So the pace of the Intel loop does not remove the block difference.",
        "users": "The AMD rows move to the right from 1 user to 8 users and come back with 16 users. Both Intel rows stay at zero.",
        "users_slow": "On the AMD CPU the ring and the dot lie on each other with 1 user and move apart with more users. "
                      "On the Intel CPU they lie on each other with 4 and with 16 users.",
        "hist": "Every AMD panel but the last has a second group at {g_h9a_T_B0_second}, and it shrinks with more users. "
                "The Intel panel with 4 users has its second group much closer to the usual block.",
        "request_pace": "With the request the AMD loop needs the same time per key token at both offsets: the two AMD dots lie at "
                        "{t10a_T_A8_pace} and {t10a_T_B8_pace}. The Intel loop gains a little with 16 users.",
        "request_slow": "The request brings the slow offset of the AMD CPU down to the share of the fast offset. "
                        "{t10a_T_B8_slow} of the AMD blocks stay slow with the request, and the Intel rows do not move.",
        "request_hist": "Without the request the slow offset has more blocks left of the tall group than the other three panels. "
                        "The request removes them. The tall group at {g_h10a_T_B0_second} has the same height in all four panels.",
        "request_split": "Without the request the wait of the workers for each other carries {sp_k0_join_share} of the difference. "
                         "With the request that bar is near zero, and the bar between two jobs stays.",
        "scan": "On the Intel CPU no offset is slow: all {scan_i_count} runs stay between {scan_i_lo} and {scan_i_hi} of their median. "
                "On the AMD CPU the offsets 0 to 640 lie {scan_a_slow_range} above the median on average."}
SECTION = {"layer": ["Each row of the chart is one comparison of one tron build at the slow and at the fast offset, in pairs of runs.",
                     "<b>Intel CPU.</b> All {layer_intel_rows} comparisons give \"same\". With tron as it is, the slow offset changes the layer time by "
                     "{t2i_a_layer} [Ref4]. With 16 KiB of extra load on the first-level cache the change is {t3_XA}. "
                     "16 KiB is the size difference between the first-level caches of the two CPUs.",
                     "<b>AMD CPU.</b> The layer time is longer at the slow offset in all {layer_amd_rows} comparisons. The rule says \"differs\" in "
                     "{layer_amd_differs} of them and \"open\" in {layer_amd_open}. It says \"same\" in none.",
                     "<b>The run settings of the Intel runs do not remove the loss.</b> With one engine the AMD CPU loses {t1_o}. That is \"open\", "
                     "{t1_o_gap} short of the limit. The AMD comparison with the settings of the first Intel group has one engine too, and it gives "
                     "{t2a_a_layer_us}, \"{t2a_a_layer_verdict}\". With one engine, 55 workers and 16 huge pages, which is the full set-up of the "
                     "Intel runs, the loss is {t1b_i}. That is {t1b_i_pct} of the layer time at the fast offset.",
                     "That last loss is {t1b_ratio} times the loss with 70 workers and 44 huge pages. The two values come from two queues, so "
                     "this comparison is exploring. Which of the two settings changes the size is not tested [Ref2]."],
           "split": ["tron's timers split the period of one layer into four parts. The chart shows how much each part grows at the slow offset.",
                     "<b>AMD CPU.</b> The workers do not compute longer: the compute part changes by {sp_a_own} of a layer difference of {sp_a_total}. "
                     "The wait of the workers for each other at the end of a job grows by {sp_a_join} ({sp_a_join_share} of the difference). "
                     "The time between two jobs grows by {sp_a_between} ({sp_a_between_share}).",
                     "The pairs agree. In the comparison with both arrays moved, the wait for the other workers is longer at the slow offset in "
                     "{sp_t1_join_pairs} pairs, and the compute part is longer in {sp_t1_own_pairs} pairs.",
                     "<b>Intel CPU.</b> The whole layer changes by {sp_i_total}. The largest part is the time between two jobs ({sp_i_between}).",
                     "A reading that fits the AMD values, not tested: a slow block delays one worker of a job, and every other worker of the layer "
                     "waits for it. Then a small share of slow blocks costs layer time without more compute time on the mean. The time stamp of "
                     "every section of a job would test this reading, and the statistics file of tron does not hold it [Ref2].",
                     "The test with the prefetch request fits this reading. With the request the extra blocks of the slow offset go, and the "
                     "wait of the workers for each other changes by {t10a_T_RA_join_pct} at the slow offset."],
           "loop": ["The probe build times every block of 16 key tokens inside the dot-product loop. So these two charts show the loop alone, "
                    "without the waits of the layer.",
                    "<b>Pace.</b> The AMD loop needs {t2a_a_pace_b} per key token at the fast offset and {t2a_a_pace_a} at the slow offset. "
                    "The Intel loop with AMX off needs {t2i_a_pace_b} at the fast offset and {t2i_a_pace_a} at the slow offset.",
                    "<b>Slow blocks.</b> On the AMD CPU {t2a_a_slow_b} of the blocks are slow at the fast offset, and {t2a_a_slow_a} at the slow offset. "
                    "On the Intel CPU the shares are {t2i_a_slow_b} and {t2i_a_slow_a}.",
                    "So the two CPUs differ at the fast offset already: one AMD block in {t2a_a_one_in} is slow, against one Intel block in "
                    "{t2i_a_one_in}. The slow offset adds {t2a_a_slow} to the AMD share. The rule says \"{t2a_a_slow_verdict}\" for the AMD CPU "
                    "and \"{t2i_a_slow_verdict}\" for the Intel CPU.",
                    "On the AMD CPU the extra block time is spread evenly over the 4 blocks of a page visit (the pass of the loop over the 64 key "
                    "tokens of one KV page). So it is not tied to the first block after a page boundary [Ref2]."],
           "pace": ["The Intel loop is slower per key token than the AMD loop: {t2i_a_pace_b} against {t2a_a_pace_b}. A slower loop gives the "
                    "hardware prefetchers more time for every K row. The hypothesis of this test: at the pace of the Intel loop the AMD CPU "
                    "shows no block difference between the two offsets.",
                    "The probe build added a fixed wait at every key token. That brought the AMD loop to {t7_T_pace_b} per key token. "
                    "The control added the same total wait once per page visit, outside the blocks.",
                    "With the wait at every key token the block difference is {t7_T_block}, \"{t7_T_block_verdict}\". Without a wait it is "
                    "{t7_base_block}. So the block difference stays at the pace of the Intel loop, against the prediction of the hypothesis.",
                    "The control gives {t7_V_block}, which is \"{t7_V_block_verdict}\". The table of the design asks for \"differs\" in all three "
                    "settings before the result counts against the hypothesis with a valid control. So the formal outcome is \"undecided\" [Ref2].",
                    "The layer time is \"open\" in all three settings: {t7_base}, {t7_T} and {t7_V}."],
           "users": ["More users on one engine give the CPU more K and V rows to read in every decode step: from {t9a_N_rows} with 1 user to "
                     "{t9a_X_rows} with 16 users. The test asks whether the cost of the slow offset depends on that amount.",
                     "The hypothesis of this test: a K row that arrives late costs little when it comes from a cache, and much when it comes from "
                     "memory. One core group of the AMD CPU has 32 MiB of third-level cache for 8 cores. The Intel CPU has 432 MiB for the socket. "
                     "So with 4 users the rows could stay in the caches of the Intel CPU, and not in the caches of the AMD CPU.",
                     "<b>AMD CPU.</b> With 1 user and with 2 users no block difference shows: {t9a_N_blk} and {t9a_D_blk}. With 4 users the block "
                     "difference is {t9a_T_blk}, with 8 users {t9a_K_blk}, and with 16 users {t9a_X_blk}. The layer time follows: {t9a_N_layer}, "
                     "{t9a_D_layer}, {t9a_T_layer}, {t9a_K_layer} and {t9a_X_layer}.",
                     "So on the AMD CPU the slow offset costs nothing at a small load, and its cost grows up to 8 users. That part fits the "
                     "hypothesis. The fall from 8 users to 16 users does not fit it (the rule says \"{t9a_X_K_word}\"), and no measurement of this page explains it.",
                     "<b>Intel CPU.</b> No block difference shows with 4 users: {t9i_T_blk}. None shows with 16 users: {t9i_X_blk}. With 16 users one "
                     "decode step reads {t9i_X_rows} of rows. That is more than the caches of the Intel CPU hold (est. 542 MiB). "
                     "So the Intel CPU shows no cost of the slow offset also when the rows do not fit in its caches.",
                     "By the design of the test, the size of the caches then does not name the difference between the two systems [Ref2]. "
                     "A reading that fits both sides, not proved: on the AMD CPU the slow offset makes some K rows late, and a late row costs time "
                     "when it comes from memory. On the Intel CPU the slow offset makes no row late. The test does not count late rows, and it "
                     "does not measure where a row comes from.",
                     "The AMD side adds one condition of the loss: it needs more load than 2 users on one engine. The Intel runs of this page had "
                     "4 and 16 users, so they tested a load at which the AMD CPU shows the loss.",
                     "A possible reason for the limit between 2 and 4 users, not measured: with 1 and 2 users one decode step reads {t9a_N_rows} "
                     "and {t9a_D_rows} of rows. That is less than the caches of the 70 worker cores hold (est. 358 MiB when the workers fill 9 core "
                     "groups: 1 MiB of second-level cache for each core, and 32 MiB of third-level cache for each group). So the rows may come "
                     "from a cache and not from memory. A counter read on the AMD machine would show it."],
           "hist": ["The block timers sort every block into classes of 256 ticks. The panels show the share of the blocks in each class at the fast offset.",
                    "<b>AMD CPU.</b> The largest class is {g_h9a_T_B0_main}. A second group lies at {g_h9a_T_B0_second}, which is "
                    "{g_h9a_T_B0_second_us} above the largest class. It holds {g_h9a_N_B0_second_share} of the blocks with 1 user, "
                    "{g_h9a_T_B0_second_share} with 4 users and {g_h9a_K_B0_second_share} with 8 users. With 16 users it is gone.",
                    "<b>Intel CPU.</b> With 4 users a second group lies {g_h9i_T_B0_second_us} above the largest class and holds "
                    "{g_h9i_T_B0_second_share} of the blocks. With 16 users it is gone too.",
                    "So both CPUs have a second group with a few percent of the blocks, and both lose it with 16 users. On the AMD CPU the group "
                    "lies {g_ratio_T} times farther from the usual block than on the Intel CPU. What the blocks of this group have in common is not measured.",
                    "The slow offset does not change the second group of the AMD CPU: with 4 users it holds {g_h9a_T_A0_second_share} of the blocks "
                    "at the slow offset and {g_h9a_T_B0_second_share} at the fast offset. The slow offset adds blocks between the limit of a slow "
                    "block and the second group: {g_h9a_T_A0_middle} against {g_h9a_T_B0_middle}.",
                    "So the AMD CPU has two kinds of slow blocks. The second group is there at both offsets. The blocks of middle length are there "
                    "at both offsets too, and the slow offset adds to them. The prefetch request (see the section on the request) removes blocks of middle "
                    "length, and it does not change the second group. These read-outs are exploring: no rule was fixed for them [Ref2]."],
           "request": ["The probe build can add a prefetch request to the dot-product loop. The request asks the CPU to load the K row that the "
                       "loop reads 8 key tokens later. Near the end of a memory page of K rows it also asks for the first V data.",
                       "The hypothesis of this test: a slow block is a block whose K rows arrive late. The AMD core does not load them in time "
                       "by itself, and the Intel core does. The design fixed three outcomes before the runs: the request removes the slow blocks, "
                       "the request removes only the extra blocks of the slow offset, or the request does not act on the blocks [Ref2].",
                       "<b>Result.</b> On the AMD CPU the slow offset adds blocks whose K rows arrive late, and a request in "
                       "software brings these rows in time. On the Intel CPU the slow offset adds no such blocks. So the difference between the two "
                       "systems lies in what makes a K row late at the slow offset. The test does not name that part of the AMD core.",
                       "<b>AMD CPU, the two offsets.</b> Without the request the block difference between the offsets is {t10a_T_D0_blk}, as in the "
                       "tests before. With the request it is {t10a_T_D8_blk}, and the words of the design are \"{t10a_T_D8_word}\". The mean block "
                       "at the slow offset falls from {t10a_T_A0_block} to {t10a_T_A8_block}. The fast offset with the request has {t10a_T_B8_block}. "
                       "So the request closes the gap from the slow side, and it does not slow the fast offset.",
                       "<b>AMD CPU, the slow blocks.</b> The request removes a part of them. At the slow offset {t10a_T_A0_slow} of the blocks are slow "
                       "without the request and {t10a_T_A8_slow} with it. At the fast offset the share goes from {t10a_T_B0_slow} to {t10a_T_B8_slow}. "
                       "The blocks that go lie between the limit of a slow block and the second group (see the section on how long one block takes): their share falls from "
                       "{g_h10a_T_A0_middle} to {g_h10a_T_A8_middle} at the slow offset. The second group itself holds {g_h10a_T_B0_second_share} "
                       "of the blocks without the request and {g_h10a_T_B8_second_share} with it.",
                       "By the predictions of the design this is the second outcome. The cost of the slow offset inside the loop is late K rows. The other slow "
                       "blocks of the AMD CPU, {t10a_T_B8_slow} of all blocks, have another cause, and this test does not name it [Ref2].",
                       "<b>AMD CPU, the layer time.</b> The request changes it by {t10a_T_RA_layer} at the slow offset and by {t10a_T_RB_layer} at the "
                       "fast offset. The wait of the workers for each other changes most: by {t10a_T_RA_join} for each job at the slow offset.",
                       "So the request removes {t10a_T_removed} of the layer time loss of the slow offset: the loss is {t10a_T_D0_layer} without the request. "
                       "A layer time difference of {t10a_T_D8_layer} between the offsets stays with the request. It does not lie in the attention "
                       "job: the time between two jobs carries {sp_k8_between} of it (last chart). The request acts in the dot-product loop only. "
                       "No measurement of this page says what else depends on the offset between two jobs.",
                       "The gain at the fast offset differs from a stored result. The root-cause work found no gain of the request at the fast "
                       "offset (+0.03 us, \"same\") with another probe build and with two engines [Ref7]. No run explains the gap.",
                       "<b>Intel CPU.</b> The request changes the mean block by {t10i_T_RB_blk} with 4 users, which is {t10i_T_RB_blk_pct}. With 16 users "
                       "the change is {t10i_X_RB_blk}, which is {t10i_X_RB_blk_pct}. The share of slow blocks does not fall: {t10i_T_B0_slow} without "
                       "the request and {t10i_T_B8_slow} with it with 4 users. The layer time changes by {t10i_T_RB_layer_pct} with 4 users and by "
                       "{t10i_X_RB_layer_pct} with 16 users. A part of that gain lies after the loop, in the step that sums the V rows: "
                       "{t10i_T_RB_softmax} for each page visit with 4 users. The request for the V data acts there.",
                       "So the Intel loop has almost nothing to gain from the request with 4 users, as the hypothesis says. It gains a little with "
                       "16 users, when the rows do not fit in its caches. My prediction for the Intel CPU (\"not decided\" for the mean block) was wrong."],
           "scan": ["The root-cause work ran one run at each of 32 offsets of the score array on the AMD CPU. That scan showed a slow range "
                    "(0 to 640 bytes after a page boundary), a fast range (768 to 2,048) and a middle level above that [Ref3].",
                    "The pair comparisons test two offsets only. So the same scan ran on the Intel CPU, to see whether it has a slow range "
                    "at other offsets. It has none: {scan_i_above} of the {scan_i_count} offsets lie above the candidate limit of 1.17 % [Ref2]."],
           "load": ["The run script samples the CPU use of the machine for 5 s before every run and writes it to the run record [Ref5].",
                    "<b>AMD machine.</b> Nothing else ran on the machine: {load_amd_all} of all CPUs were busy before the {load_amd_runs} runs of the table. "
                    "The two engines of the nightly test were stopped for the window, and the second CPU socket was idle in the runs with one engine [Ref6].",
                    "One set of the first test was noisy by its reference runs. It ran once more, as the rule of that test says, and its read-out "
                    "uses the sets {t1_sets} [Ref2].",
                    "<b>Intel machine.</b> {load_intel_all} of all CPUs were busy before the {load_intel_runs} runs of the table. That load is the work of "
                    "other users on socket 0 ({load_intel_node0} busy). Our engine runs on socket 1, which was {load_intel_node1} busy.",
                    "The reference runs of the Intel queues stayed inside the limit: {intel_noisy} of the {intel_readouts} Intel read-outs with "
                    "reference runs are marked as noisy [Ref4]."]}
STATUS = {           # key of a candidate row -> (status word, sentence); written by hand after the read-outs
    "engines": ("Not the difference", "The AMD CPU shows the loss with one engine: {t2a_a_layer_us}, \"{t2a_a_layer_verdict}\", in the comparison "
                "with the settings of the Intel runs. The first test of this item gave {t1_o}, which is \"open\", {t1_o_gap} short of the limit."),
    "workers": ("Not the difference", "With 55 workers and 16 huge pages the AMD CPU loses {t1b_i}, \"{t1b_i_verdict}\"."),
    "hugepages": ("Not the difference", "The same runs: the loss shows with 16 huge pages."),
    "socket2": ("Not the difference on the AMD side", "The AMD loss shows with an idle second socket (the runs with one engine) and with a busy one "
                "(two engines: {t1_c}, \"{t1_c_verdict}\"). The Intel runs always had the work of other users on the other socket. We cannot stop that work."),
    "users": ("Not the difference", "With 4 and with 16 users the AMD CPU shows a block difference, and the Intel CPU shows none. "
              "The count of users is a condition of the loss on the AMD CPU: with 1 and 2 users no block difference shows. "
              "The section on 1 to 16 users has the values."),
    "l1": ("Not supported", "With 16 KiB of extra cache load the Intel CPU shows no loss: {t3_XA}, \"{t3_XA_verdict}\". "
           "The test covers this one load, and its AMD side did not run."),
    "pace": ("Not supported", "At {t7_T_pace_b} per key token the block difference stays on the AMD CPU: {t7_T_block}, \"{t7_T_block_verdict}\". "
             "The formal outcome is \"undecided\", because the control is \"{t7_V_block_verdict}\"."),
    "prefetch": ("Open", "A prefetch request in software removes the block difference between the offsets on the AMD CPU: {t10a_T_D8_blk} with the "
                 "request, against {t10a_T_D0_blk} without it. So at the slow offset the AMD core does not bring some K rows in time by itself. "
                 "The test does not show which prefetcher, or which other part of the core, is the cause. A counter read-out of the root-cause work "
                 "points to the first-level stream prefetcher of the AMD core, as a lead and not as a proof [Ref7]. "
                 "No result of this page speaks against this item."),
    "l2l3": ("Not supported", "With 16 users one decode step reads {t9i_X_rows} of rows, which is more than the caches of the Intel CPU hold. "
             "The Intel CPU still shows no block difference: {t9i_X_blk}. On the AMD CPU the block difference shows with 4 users and more, "
             "and not with 1 and 2 users."),
    "memfw": ("Not tested", "The memory speed and the firmware settings of the two machines are not read."),
    "software": ("Not the difference", "A second AMD machine shows the loss with the versions of delphi-3b35 [Ref3]."),
}
LIMITS = [           # what the tests cannot show
    "<b>One machine per CPU model.</b> The runs of this page come from one AMD machine and one Intel machine. An earlier check showed the loss "
    "on a second AMD machine [Ref3]. No second Intel machine was tested.",
    "<b>AMX is off in every Intel run.</b> So both CPUs run the same loop code. The production runs of the Intel machine have AMX on, "
    "which is another loop code.",
    "<b>The second CPU socket.</b> It is idle in the AMD runs with one engine. In the Intel runs it carries the work of other users, "
    "and we cannot stop that work.",
    "<b>The scan has one run per offset.</b> It can point to an offset, and it decides nothing. The stored AMD scan used an older probe build "
    "with two engines, and the Intel scan used the newest probe build with one engine.",
    "<b>Extra reads change two things.</b> They add cache load, and they change the order of the memory reads. Both settings slow both offsets.",
    "<b>A wait changes two things.</b> A wait at every key token gives the hardware prefetchers more time, and it gives every earlier write "
    "more time to complete. The control separates the place of the wait. It does not separate these two effects.",
    "<b>The threads that tron does not pin.</b> They may use 4 CPUs in the AMD runs and 9 CPUs in the Intel runs.",
    "<b>The last three tests are exploring.</b> The tests with more users, with the block time distribution and with the prefetch request "
    "have designs and predictions that were fixed before their runs. They have no limit from earlier data, so their words describe and do not prove.",
    "<b>No hardware prefetcher was switched.</b> A prefetch request in software can stand in for a prefetcher that does not act. "
    "It cannot show which prefetcher of which CPU acts.",
    "<b>The request does two things.</b> It asks for K rows early. Near the end of a memory page of K rows it also asks for the first V data. "
    "The test does not separate the two.",
]
WAITS = [            # what waits for jhan
    "<b>Root on an AMD machine.</b> The test that switches the hardware prefetchers off one by one needs a change of a CPU register. "
    "The rules of andoria-b1a3 forbid that [Ref1].",
    "<b>The budget and the end rule of the plan.</b> Section 8 of the plan is a proposal [Ref1].",
    "<b>One more free window on andoria-b1a3.</b> One fixed design did not run: which of the two settings, 55 workers or 16 huge pages, "
    "makes the loss {t1b_ratio} times larger [Ref2]. Three questions of this page have no design yet: what depends on the offset between two "
    "jobs, why the block difference falls from 8 users to 16 users, and what the second group of slow blocks is.",
    "<b>The fix with a prefetch request.</b> Its draft and its decision belong to the handoff [Ref3]. This page adds two measurements. "
    "On the AMD CPU with 4 users the request changes the layer time by {t10a_T_RA_layer_pct} at the slow offset and by {t10a_T_RB_layer_pct} "
    "at the fast offset. On the Intel CPU with AMX off it changes the layer time by {t10i_T_RB_layer_pct} with 4 users and by "
    "{t10i_X_RB_layer_pct} with 16 users. The production runs of the Intel machine have AMX on, and that case is not measured.",
    "<b>Counter access on delphi-3b35.</b> It is closed for our account. With it the cache and prefetch counters can describe the Intel side.",
    "<b>The 4 FPGA cards of the other user on delphi-3b35.</b> An Intel run with two engines needs them. The tests of this page do not ask for "
    "that run any more: the AMD CPU shows the loss with one engine.",
]
REFS = [             # references, in the order of their numbers
    "The plan: <code>intel-AMX/muse-glimmer/status/PR5666-intel-amd-difference.md</code>. Section 1 says when the question counts as answered. "
    "Sections 4 and 5 hold the tests and the rule of the first test.",
    "The record: <code>intel-AMX/exec/intel-amd-diff-20261202/README.md</code>. It holds the design of every test, fixed before its first run, "
    "with the prediction, and the state table with every start, end and read.",
    "The handoff of 2026-12-01: <code>intel-AMX/muse-glimmer/status/12-1-handoff.md</code>, section 1.3 (what is established about the two systems), "
    "section 1.5 (the differences, their tests, and what counts as a proof) and section 4 (the proposed fix: a prefetch request "
    "for the K rows, with its draft and with what is missing before a pull request).",
    "The read-outs of this page, as text and as JSON, in <code>intel-AMX/exec/results/intel-amd-diff-20261202/</code>: {readout_files}.",
    "The run files: <code>intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2/</code> (AMD machine) and "
    "<code>intel-AMX/exec/results/intel-amd-diff-20261202/delphi-3b35/l2/</code> (Intel machine). Each run record has a line <code>load:</code> "
    "with the CPU use that the run script sampled for 5 s before the run.",
    "The state of the machines: the files <code>andoria-b1a3-state-*.txt</code>, <code>andoria-b1a3-sweep-check-*.txt</code>, "
    "<code>delphi-3b35/load-snapshot-*.txt</code> and <code>delphi-3b35/cleanup-and-load-*.txt</code> in the folder of [Ref4].",
    "The record of the root-cause work: <code>intel-AMX/exec/amd-mech-20261130/README.md</code>, section \"Comparisons P1\" (the probe build with and "
    "without the prefetch request, with the note on what that comparison cannot separate), section \"Result of D1\" (sampled reads of K rows by cache level) "
    "and the state row of 2026-12-01 18:19 UTC (the counter runs C1, by event).",
    "The vendor texts on the hardware prefetchers: <code>~/workspace/ai-runs/intel-prefetch-docs-20261202/SOURCES.txt</code> (Intel Optimization Reference "
    "Manual 248966-051, volume 1, section 2.1.1, for the core of the Xeon 6962P) and <code>intel-AMX/exec/results/amd-mech-20261130/vendor-texts.md</code> "
    "(the AMD texts for the core of the EPYC 9654).",
]
WORDS = [
    "<b>tron</b>: the inference program under test. <b>rinzler</b>: its production server.",
    "<b>Engine</b>: one rinzler process with its 4 FPGA cards (the accelerator cards that run the other parts of the model). "
    "<b>Worker</b>: a CPU thread of an engine that runs the attention code.",
    "<b>Layer time</b>: the time of one software-attention layer (a model layer in which the CPU computes the whole attention) "
    "in microseconds (us), from tron's own timers. It is the mean over the 39 such layers of one engine.",
    "<b>Score array</b>: a work array of 4,096 bytes on the stack of a worker. The dot-product loop writes the attention scores "
    "to it, and the softmax step (the step that turns scores into weights) writes its results to it.",
    "<b>Offset</b>: the start address of the array modulo 4,096 bytes (one memory page). <b>Slow offset</b> (side A): 512. "
    "<b>Fast offset</b> (side B): 2,304, or 1,280 when the softmax step gets an array of its own.",
    "<b>The loss</b>: the longer layer time at the slow offset.",
    "<b>Probe build</b>: a test build of tron that is never merged. It reads the offsets and other switches from the environment.",
    "<b>Key token</b>: one earlier token whose key vector (256 bytes) the dot-product loop reads. <b>Block</b>: 16 key tokens. "
    "<b>Slow block</b>: a block that takes at least 1.5 times the usual block time of its CPU.",
    "<b>Tick</b>: one count of the clock counter of the CPU. It is 0.417 ns on the AMD CPU and 0.370 ns on the Intel CPU. "
    "<b>Class</b>: a range of 256 ticks of block time. The block timers count the blocks of each class.",
    "<b>Block difference</b>: the mean block time at the slow offset minus the mean block time at the fast offset.",
    "<b>K row</b>: the stored key vector of one key token (256 bytes). <b>V row</b>: its stored value vector (256 bytes). "
    "<b>KV page</b>: the stored rows of 64 key tokens. <b>Page visit</b>: the pass of the loop over one KV page, which is 4 blocks.",
    "<b>Decode step</b>: the computation of one new token for every user. <b>Job</b>: the attention work of one layer in one decode step. "
    "The workers of an engine share it, and the job ends when the last worker is done.",
    "<b>The request</b>: a prefetch instruction that a probe build adds to the dot-product loop. It asks the CPU to load the K row "
    "that the loop reads 8 key tokens later.",
    "<b>Pair</b>: one run at the slow offset and one run at the fast offset, one directly after the other. "
    "<b>Round</b>: one run of each of the 4 settings of the last test, one directly after the other.",
    "<b>Interval</b>: the mean of the pair differences plus and minus a factor times their standard deviation "
    "(factor 0.6225 for 16 pairs, 1.00 for 8 pairs, 1.2914 for 6 pairs, 2.09 for 4 pairs). It is a 97.5 % confidence interval.",
    "<b>Limit</b>: half of the loss that the nightly test showed: 2.6 us on the AMD CPU, 1.17 % of the layer time on the Intel CPU.",
    "<b>Verdict</b>: \"differs\" when the whole interval lies beyond the limit, \"same\" when the whole interval lies inside "
    "minus the limit to plus the limit, \"open\" in every other case.",
    "<b>Control</b>: the part of a test that must show the known loss, or the change that the tested explanation says must not matter.",
    "<b>Reference run</b>: a run of a nightly build of rinzler at its default setting. Three reference runs that spread more than the limit "
    "mark their set of runs as noisy, and a noisy set is not used.",
    "<b>AMX off</b>: with <code>TRON_AMX_DISABLE=1</code> the Intel CPU runs the same loop code as the AMD CPU. Every Intel run of this page has AMX off.",
    "<b>Huge page</b>: a memory page of 1 GiB. <b>First-level data cache</b>: the smallest and fastest data cache of a CPU core.",
    "<b>Hardware prefetcher</b>: a part of the CPU that loads data ahead by itself.",
    "<b>Exploring</b>: a read-out that describes the runs and decides nothing.",
]


class Num(dict):
    def __missing__(self, key):
        return "[no read-out: %s]" % key


def ival(r, unit, fmt="%+.2f"):
    return (fmt + " %s (" + fmt + " to " + fmt + " %s)") % (r["mean"], unit, r["lo"], r["hi"], unit)


def numbers(data):
    """Every value that the sentences of the page name, formatted from the read-outs."""
    n = Num()
    n["readout_files"] = ", ".join("<code>%s</code>" % d["_file"].replace(".json", "") for _, d in sorted(data.items()) if "_file" in d)
    t1 = data.get("test1")
    if t1 and t1.get("final"):
        for key, name in (("control", "t1_c"), ("one_engine", "t1_o"), ("loss_c_minus_o", "t1_diff")):
            r = t1[key]
            n[name] = ival(r, "us")
            if "verdict" in r:
                n[name + "_verdict"] = r["verdict"]
                n[name + "_pct"] = "%+.2f %%" % (100.0 * r["mean"] / r["mean_b"])
                n[name + "_a"], n[name + "_b"] = "%.2f us" % r["mean_a"], "%.2f us" % r["mean_b"]
        n["t1_sets"] = ", ".join(str(s) for s in t1["sets"])
        n["t1_o_gap"] = "%.2f us" % (t1["T_us"] - t1["one_engine"]["lo"])
        for key, name in (("join_wait_c", "t1_join_c"), ("join_wait_o", "t1_join_o")):
            r = t1[key]
            n[name] = "%+.1f %%" % (100.0 * r["mean"] / r["mean_b"])
    t1b = data.get("test1b")
    if t1b and t1b.get("final"):
        for key, name in (("control", "t1b_o"), ("workers_55", "t1b_w"), ("intel_setup", "t1b_i")):
            if key in t1b:
                r = t1b[key]
                n[name], n[name + "_verdict"] = ival(r, "us"), r["verdict"]
                n[name + "_pct"] = "%+.2f %%" % (100.0 * r["mean"] / r["mean_b"])
                n[name + "_a"], n[name + "_b"] = "%.2f us" % r["mean_a"], "%.2f us" % r["mean_b"]
                if "loss_shows" in r:
                    n[name + "_shows"] = "a loss shows" if r["loss_shows"] else "no loss shows"
    if t1 and t1.get("final") and t1b and t1b.get("final") and "intel_setup" in t1b:
        n["t1b_ratio"] = "%.1f" % (t1b["intel_setup"]["mean"] / t1["one_engine"]["mean"])
    s2 = data.get("test1b_stage2")
    if s2 and s2.get("final"):
        r = s2["intel_setup"]
        n["t1b_s2"], n["t1b_s2_verdict"] = ival(r, "us"), r["verdict"]
        n["t1b_s2_pct"] = "%+.2f %%" % (100.0 * r["mean"] / r["mean_b"])
        n["t1b_s2_shows"] = "a loss shows" if r["loss_shows"] else "no loss shows"
    for key, name in (("test2_intel", "t2i"), ("test2_amd", "t2a")):
        d = data.get(key)
        for ck in ("A", "U"):
            if d and ck in d:
                c, p = d[ck], "%s_%s" % (name, ck.lower())
                n[p + "_layer"], n[p + "_layer_verdict"] = ival(c["layer"], "%"), c["layer"]["verdict"]
                n[p + "_layer_us"] = ival(c["layer_us"], "us")
                n[p + "_block"], n[p + "_block_verdict"] = ival(c["block"], "%"), c["block"]["verdict"]
                n[p + "_slow"], n[p + "_slow_verdict"] = ival(c["slow"], "points", "%+.3f"), c["slow"]["verdict"]
                n[p + "_slow_a"], n[p + "_slow_b"] = "%.2f %%" % c["slow"]["mean_a"], "%.2f %%" % c["slow"]["mean_b"]
                n[p + "_one_in"] = "%.0f" % (100.0 / c["slow"]["mean_b"])
                f = 1e9 / 16.0 / c["hz"]
                n[p + "_pace_a"], n[p + "_pace_b"] = "%.2f ns" % (c["block"]["mean_a"] * f), "%.2f ns" % (c["block"]["mean_b"] * f)
    for key, name in (("scan_intel", "scan_i"), ("scan_amd", "scan_a"), ("scan_amd_h", "scan_h")):
        d = data.get(key)
        if d:
            dev = {int(o): r["dev_percent"] for o, r in d["table"].items()}
            lo, hi = min(dev, key=dev.get), max(dev, key=dev.get)
            n[name + "_lo"], n[name + "_hi"] = "%+.2f %%" % dev[lo], "%+.2f %%" % dev[hi]
            n[name + "_lo_at"], n[name + "_hi_at"] = "{:,}".format(lo), "{:,}".format(hi)
            n[name + "_count"] = "%d" % len(dev)
            n[name + "_above"] = "%d" % sum(1 for v in dev.values() if v > LIMIT_PCT)
            slow = [v for o, v in dev.items() if o <= 640]
            n[name + "_slow_range"] = "%.2f %%" % (sum(slow) / len(slow))
    ir = [data[k] for k in ("test2_intel", "scan_intel", "test3_intel", "test9_intel", "test10_intel") if k in data and "noisy" in data[k]]
    n["intel_readouts"], n["intel_noisy"] = "%d" % len(ir), "%d" % sum(1 for d in ir if d["noisy"])
    t3 = data.get("test3_intel")
    if t3:
        for s in ("base", "XA", "XB"):
            if s in t3:
                c = t3[s]
                n["t3_" + s], n["t3_%s_verdict" % s] = ival(c["layer"], "%"), c["layer"]["verdict"]
                n["t3_%s_us" % s] = ival(c["layer_us"], "us")
                n["t3_%s_a" % s], n["t3_%s_b" % s] = "%.2f us" % c["layer"]["mean_a"], "%.2f us" % c["layer"]["mean_b"]
                n["t3_%s_slow_verdict" % s] = c["slow"]["verdict"]
                n["t3_%s_block_b" % s] = "{:,.1f} ticks".format(c["block"]["mean_b"])
    t7 = data.get("test7_amd")
    if t7:
        for s in ("base", "T", "V"):
            if s in t7:
                c = t7[s]
                n["t7_" + s], n["t7_%s_verdict" % s] = ival(c["layer"], "us"), c["layer"]["verdict"]
                n["t7_%s_block" % s], n["t7_%s_block_verdict" % s] = ival(c["block"], "ticks", "%+.1f"), c["block"]["verdict"]
                n["t7_%s_a" % s], n["t7_%s_b" % s] = "%.2f us" % c["layer"]["mean_a"], "%.2f us" % c["layer"]["mean_b"]
                n["t7_%s_pace_b" % s] = "%.2f ns" % (c["block"]["mean_b"] / 16.0 / c["hz"] * 1e9)
                n["t7_%s_pace_a" % s] = "%.2f ns" % (c["block"]["mean_a"] / 16.0 / c["hz"] * 1e9)
    for key, name in (("test9_amd", "t9a"), ("test9_intel", "t9i")):
        d = data.get(key)
        if not d:
            continue
        n[name + "_pairs"] = "%d" % d["pairs"]
        for c in d["cells"]:
            if c not in d:
                continue
            r, p = d[c], "%s_%s" % (name, c)
            bd, f = r["block_diff_ticks"], 1e9 / 16.0 / r["hz"]
            n[p + "_blk"] = "%+.1f ticks (%+.1f to %+.1f ticks)" % (bd["mean"], bd["lo"], bd["hi"])
            n[p + "_ns"] = "%+.2f ns" % (bd["mean"] * f)
            n[p + "_pct"] = "%+.2f %%" % r["block"]["mean"]
            n[p + "_word"] = bd["word"]
            n[p + "_rows"] = "{:,.0f} MiB".format(r["rows_mib_per_step"])
            n[p + "_pace"] = "%.2f ns" % (r["block_ticks"]["b"] * f)
            n[p + "_layer"] = ival(r["layer_us"], "us")
            n[p + "_layer_b"] = "%.1f us" % r["layer"]["mean_b"]
            n[p + "_slow"] = ival(r["slow"], "points")
        for k, r in d.get("contrasts", {}).items():
            n["%s_%s" % (name, k.replace(" minus ", "_"))] = "%+.1f ticks (%+.1f to %+.1f ticks)" % (r["mean"], r["lo"], r["hi"])
            n["%s_%s_word" % (name, k.replace(" minus ", "_"))] = r["word"]
    for key, name in (("split_intel_a", "sp_i"), ("split_amd_a", "sp_a"), ("split_amd_t1", "sp_t1"), ("split_amd_t1b", "sp_t1b"),
                      ("split_amd_k10_d0", "sp_k0"), ("split_amd_k10_d8", "sp_k8")):
        d = data.get(key)
        if not d:
            continue
        f = 1e6 / d["hz"]
        total = d["split"]["T4, the layer period on worker 0"]
        n[name + "_total"] = "%+.2f us" % (total["mean"] * f)
        for (part, _), short in zip(SPLIT_PARTS, ("before", "own", "join", "between")):
            r = d["split"][part]
            n["%s_%s" % (name, short)] = "%+.2f us" % (r["mean"] * f)
            n["%s_%s_share" % (name, short)] = "%.0f %%" % (100.0 * r["mean"] / total["mean"])
            n["%s_%s_pairs" % (name, short)] = "%d of %d" % (r["above_zero"], len(total["d"]))
    for key, name in (("test10_amd", "t10a"), ("test10_intel", "t10i")):
        d = data.get(key)
        if not d:
            continue
        for c, v in d["cells"].items():
            p, f = "%s_%s" % (name, c), 1e9 / 16.0 / v["hz"]
            for s, x in v["settings"].items():
                n["%s_%s_slow" % (p, s)] = "%.2f %%" % x["slow"]
                n["%s_%s_block" % (p, s)] = "{:,.0f} ticks".format(x["block"])
                n["%s_%s_pace" % (p, s)] = "%.2f ns" % x["ns_per_token"]
                n["%s_%s_layer" % (p, s)] = "%.2f us" % x["layer_us"]
            for off in ("A", "B"):
                if "ratio_slow_" + off in v:
                    n["%s_ratio_%s" % (p, off)] = "%.2f" % v["ratio_slow_" + off]
            if "D0" in v["contrasts"] and "D8" in v["contrasts"]:
                # The part of the layer time loss of the slow offset that is gone with the request.
                n[p + "_removed"] = "%.0f %%" % (100.0 * (1.0 - v["contrasts"]["D8"]["layer_us"]["mean"] / v["contrasts"]["D0"]["layer_us"]["mean"]))
            for k, c2 in v["contrasts"].items():
                q = "%s_%s" % (p, k)
                n[q + "_blk"] = "%+.1f ticks (%+.1f to %+.1f ticks)" % (c2["block"]["mean"], c2["block"]["lo"], c2["block"]["hi"])
                n[q + "_ns"] = "%+.2f ns" % (c2["block"]["mean"] * f)
                n[q + "_word"] = c2["block"]["word"]
                n[q + "_slow"] = "%+.2f points (%+.2f to %+.2f points)" % (c2["slow"]["mean"], c2["slow"]["lo"], c2["slow"]["hi"])
                n[q + "_slow_word"] = c2["slow"]["word"]
                n[q + "_layer"] = ival(c2["layer_us"], "us")
                n[q + "_layer_word"] = c2["layer_us"]["word"]
                # In percent of the second setting of the contrast (the fast offset, or the setting without the request).
                n[q + "_blk_pct"] = "%+.2f %%" % (100.0 * c2["block"]["mean"] / c2["block"]["mean_second"])
                n[q + "_layer_pct"] = "%+.2f %%" % (100.0 * c2["layer_us"]["mean"] / c2["layer_us"]["mean_second"])
                for part in ("softmax", "loop", "join"):
                    if part in c2:
                        n["%s_%s" % (q, part)] = "{:+,.0f} ticks ({:+,.0f} to {:+,.0f} ticks)".format(c2[part]["mean"], c2[part]["lo"], c2[part]["hi"])
                        n["%s_%s_word" % (q, part)] = c2[part]["word"]
                        n["%s_%s_pct" % (q, part)] = "%+.1f %%" % (100.0 * c2[part]["mean"] / c2[part]["mean_second"])
    return n


# ---- rows of the interval chart -----------------------------------------------------------------------------------
def pct_row(label, machine, c, where=""):
    """Row of the interval chart and of its table from one comparison of a read-out in the format of test 2:
    c["layer"] holds the pair differences in percent of side B, c["layer_us"] the same in us."""
    r, u = c["layer"], c["layer_us"]
    tip = "%s: %+.3f %% of side B, interval %+.3f to %+.3f %%, %d pairs. Verdict of the rule: %s.%s" % (
        label, r["mean"], r["lo"], r["hi"], r["n"], r["verdict"], where)
    return dict(label=label, machine=machine, mean=r["mean"], lo=r["lo"], hi=r["hi"], verdict=r["verdict"], tip=tip, n=r["n"],
                a=r["mean_a"], b=r["mean_b"], us=(u["mean"], u["lo"], u["hi"]), limit="%.2f %%" % r["limit"], limit_pct=r["limit"])


def us_row(label, machine, r, limit_us, where=""):
    """The same from a read-out entry in us (tests 1, 1b and 7). The chart shows it in percent of side B."""
    f = 100.0 / r["mean_b"]
    tip = "%s: %+.2f us (%+.2f %% of side B), interval %+.2f to %+.2f us, %d pairs. Verdict of the rule: %s.%s" % (
        label, r["mean"], f * r["mean"], r["lo"], r["hi"], r["n"], r["verdict"], where)
    return dict(label=label, machine=machine, mean=f * r["mean"], lo=f * r["lo"], hi=f * r["hi"], verdict=r["verdict"], tip=tip,
                n=r["n"], a=r["mean_a"], b=r["mean_b"], us=(r["mean"], r["lo"], r["hi"]),
                limit="%.1f us (%.2f %%)" % (limit_us, f * limit_us), limit_pct=f * limit_us)


T1B_PARTS = (("control", "one engine, 70 workers, 44 huge pages (the control)", "H", "E", 45000),
             ("workers_55", "one engine, 55 workers, 44 huge pages", "H", "B", 43000),
             ("intel_setup", "55 workers and 16 huge pages (the Intel set-up)", "I", "B", 44000))


def layer_groups(data):
    groups = []
    t2 = data.get("test2_intel")
    if t2:
        groups.append(("Intel CPU, one engine (8 pairs each)", [
            pct_row("tron as it is: 512 against 2,304", "intel", t2["A"]),
            pct_row("softmax array alone: 512 against 1,280", "intel", t2["U"])]))
    t3 = data.get("test3_intel")
    if t3 and not t3.get("noisy"):
        rows = []
        for key, label in (("base", "no extra reads"), ("XA", "4 extra reads per key token over 4 memory pages"),
                           ("XB", "4 extra reads per key token in 1 page (the control)")):
            if key in t3:
                rows.append(pct_row(label, "intel", t3[key]))
        groups.append(("Intel CPU with extra load on the first-level cache (8 pairs each)", rows))
    t1 = data.get("test1")
    if t1 and t1.get("final"):
        groups.append(("AMD CPU, both arrays moved: 512 against 2,304 (16 pairs each)", [
            us_row("two engines, 8 users (the control)", "amd", t1["control"], t1["T_us"]),
            us_row("one engine, 4 users", "amd", t1["one_engine"], t1["T_us"])]))
    t1b = data.get("test1b")
    if t1b and t1b.get("final"):
        rows = [us_row(label, "amd", t1b[key], t1b.get("T_us", 2.6)) for key, label, _, _, _ in T1B_PARTS if key in t1b]
        s2 = data.get("test1b_stage2")
        if s2 and s2.get("final"):
            rows.append(us_row("the Intel set-up, second read from 32 pairs", "amd", s2["intel_setup"], s2.get("T_us", 2.6)))
        groups.append(("AMD CPU in the set-up of the Intel runs (16 pairs each)", rows))
    a2 = data.get("test2_amd")
    if a2 and not a2.get("noisy"):
        groups.append(("AMD CPU, one engine, the settings of the first Intel group (8 pairs each)", [
            pct_row("tron as it is: 512 against 2,304", "amd", a2["A"]),
            pct_row("softmax array alone: 512 against 1,280", "amd", a2["U"])]))
    t7 = data.get("test7_amd")
    if t7 and not t7.get("noisy"):
        rows = [us_row(label, "amd", t7[key]["layer"], t7[key]["layer"].get("limit", 2.6)) for key, label in (
            ("base", "no wait"), ("T", "a wait at every key token (the pace of the Intel loop)"),
            ("V", "the same total wait once per page visit (the control)")) if key in t7]
        groups.append(("AMD CPU with a slower loop (8 pairs each)", rows))
    return groups


def layer_table(groups, G):
    """The exact numbers of the interval chart, one row per chart row."""
    rows = []
    for title, items in groups:
        for r in items:
            rows.append([G.esc(title.split(" (")[0]) + ": " + G.esc(r["label"]), "%d" % r["n"], "%.2f" % r["a"], "%.2f" % r["b"],
                         '%+.2f<span class="sub">%+.2f to %+.2f</span>' % r["us"],
                         '%+.2f<span class="sub">%+.2f to %+.2f</span>' % (r["mean"], r["lo"], r["hi"]),
                         r["limit"].replace(" (", '<span class="sub">').replace(")", "</span>"), G.esc(r["verdict"])])
    return G.table(["Comparison", "Pairs", "Slow offset, us", "Fast offset, us", "Difference and its interval, us", "The same in % of the fast offset",
                    "Limit", "Verdict"], rows)


def other_table(data, G):
    """Share of slow blocks and mean block of the read-outs in the format of test 2."""
    rows = []
    for key, where in (("test2_intel", "Intel CPU"), ("test2_amd", "AMD CPU")):
        d = data.get(key)
        for ck, label in CMP:
            if not d or ck not in d:
                continue
            s, bl = d[ck]["slow"], d[ck]["block"]
            rows.append([where + ": " + label, "share of slow blocks, % of the blocks", "%.2f" % s["mean_a"], "%.2f" % s["mean_b"],
                         "%+.3f (%+.3f to %+.3f) points" % (s["mean"], s["lo"], s["hi"]), "%.2f points" % s["limit"], G.esc(s["verdict"])])
            rows.append([where + ": " + label, "mean block of 16 key tokens, ticks", "%.1f" % bl["mean_a"], "%.1f" % bl["mean_b"],
                         "%+.3f (%+.3f to %+.3f) %%" % (bl["mean"], bl["lo"], bl["hi"]), "%.2f %%" % bl["limit"], G.esc(bl["verdict"])])
    t7 = data.get("test7_amd")
    if t7:
        for key, label in (("base", "no wait"), ("T", "a wait at every key token"), ("V", "the same total wait once per page visit")):
            if key in t7:
                bl = t7[key]["block"]
                rows.append(["AMD CPU with a slower loop: " + label, "mean block of 16 key tokens, ticks", "%.1f" % bl["mean_a"], "%.1f" % bl["mean_b"],
                             "%+.1f (%+.1f to %+.1f) ticks" % (bl["mean"], bl["lo"], bl["hi"]), "%.1f ticks" % bl["limit"], G.esc(bl["verdict"])])
    return G.table(["Comparison", "Quantity", "Slow offset", "Fast offset", "Difference with interval", "Limit", "Verdict"], rows, num_from=2) if rows else ""


def run_lists(data):
    """(test, machine, run names) for every read-out that the page shows."""
    out = []

    def pairs(d, keys, cell, arm):
        return ["%s__%s__p%d" % (cell, arm, x) for k in keys if k in d for pair in d[k]["pairs"] for x in pair]
    if "test2_intel" in data:
        out.append(("build Y at two offsets (test 2)", "intel", pairs(data["test2_intel"], ("A", "U"), "H", "Y")))
    if "scan_intel" in data:
        out.append(("the scan of 32 offsets (test 2b)", "intel", ["H__Y__p%d" % (64000 + int(o) // 128) for o in data["scan_intel"]["table"]]))
    if "test3_intel" in data:
        out.append(("extra cache load (test 3)", "intel", pairs(data["test3_intel"], ("base", "XA", "XB"), "H", "Y2")))
    if "test1" in data:
        ks = [k for s in data["test1"]["sets"] for k in range(4 * s - 3, 4 * s + 1)]
        out.append(("two engines (test 1, the control)", "amd", ["G__E__p%d" % (41000 + 2 * k - j) for k in ks for j in (1, 0)]))
        out.append(("one engine (test 1)", "amd", ["H__E__p%d" % (42000 + 2 * k - j) for k in ks for j in (1, 0)]))
    if "test1b" in data:
        ks = [k for s in data["test1b"].get("sets", [1, 2, 3, 4]) for k in range(4 * s - 3, 4 * s + 1)]
        for key, label, cell, arm, base in T1B_PARTS:
            if key in data["test1b"]:
                out.append(("%s (test 1b)" % label.split(" (")[0], "amd", ["%s__%s__p%d" % (cell, arm, base + 2 * k - j) for k in ks for j in (1, 0)]))
    if "test2_amd" in data:
        out.append(("build Y at two offsets (test 2, AMD side)", "amd", pairs(data["test2_amd"], ("A", "U"), "H", "Y")))
    if "scan_amd_h" in data:
        out.append(("the scan of 32 offsets (test 2b, AMD side)", "amd", ["H__Y__p%d" % (65000 + int(o) // 128) for o in data["scan_amd_h"]["table"]]))
    if "test7_amd" in data:
        out.append(("a slower loop (test 7)", "amd", pairs(data["test7_amd"], ("base", "T", "V"), "H", "Y2")))
    for key, machine in (("test9_amd", "amd"), ("test9_intel", "intel")):
        if key in data:
            d = data[key]
            out.append(("1 to 16 users (test 9)" if machine == "amd" else "4 and 16 users (test 9)", machine,
                        ["%s__Y__p%d" % (c, x) for c in d["cells"] if c in d for pair in d[c]["pairs"] for x in pair]))
    for key, machine in (("test10_amd", "amd"), ("test10_intel", "intel")):
        if key in data:
            out.append(("a prefetch request (test 10)", machine,
                        [r if isinstance(r, str) else "%s__Y__p%d" % (c, r)
                         for c, v in data[key]["cells"].items() for st in v["settings"].values() for r in st["runs"]]))
    return out


def load_table(data, G):
    rows = []
    for test, machine, runs in run_lists(data):
        v, n = G.load_range(machine, runs)
        if not n:
            continue
        cell = lambda k: ("%.2f to %.2f" % v[k]) if k in v else "-"
        rows.append([G.NAME[machine] + ": " + test, "%d of %d" % (n, len(runs)), cell("busy_all"), cell("busy_node0"), cell("busy_node1"), cell("foreign_max")])
    return G.table(["Runs", "Run records read", "All CPUs busy, %", "Socket 0 busy, %", "Socket 1 busy, %",
                    "Busiest process of another account, % of one CPU"], rows) if rows else ""


CMP = (("A", "tron as it is: 512 against 2,304"), ("U", "softmax array alone: 512 against 1,280"))


def block_rows(data, what):
    """Rows of the two dumbbell charts from the read-outs in the format of test 2. what = "pace" (mean block as ns
    per key token) or "slow" (share of slow blocks in percent)."""
    rows = []
    for key, machine in (("test2_intel", "intel"), ("test2_amd", "amd")):
        d = data.get(key)
        for ck, label in CMP:
            if not d or ck not in d:
                continue
            c = d[ck]
            if what == "pace":
                f = 1e9 / 16.0 / c["hz"]
                a, b = c["block"]["mean_a"] * f, c["block"]["mean_b"] * f
                note = "%+.2f ns (%+.2f %%)" % (a - b, c["block"]["mean"])
                tip = "%s, %s: %.2f ns per key token at the fast offset, %.2f ns at the slow offset. Verdict of the rule for the mean block: %s." % (
                    NAMES[machine], label, b, a, c["block"]["verdict"])
            else:
                a, b = c["slow"]["mean_a"], c["slow"]["mean_b"]
                note = "%+.2f points" % c["slow"]["mean"]
                tip = "%s, %s: %.2f %% of the blocks are slow at the fast offset, %.2f %% at the slow offset (a slow block has %d ticks or more on this CPU). Verdict of the rule: %s." % (
                    NAMES[machine], label, b, a, c["limit_ticks"], c["slow"]["verdict"])
            rows.append(dict(label=NAMES[machine] + ", " + label, machine=machine, a=a, b=b, note=note, tip=tip))
    return rows


T7_SETTINGS = (("base", "no wait"), ("T", "a wait at every key token (the pace of the Intel loop)"),
               ("V", "the same total wait once per page visit (the control)"))


def t7_block_rows(data):
    """Rows of the interval chart of test 7: the mean block of 16 key tokens, slow offset minus fast offset, in ticks.
    This quantity decides the hypothesis of the test. Returns (rows, limit in ticks)."""
    t7 = data.get("test7_amd")
    if not t7 or t7.get("noisy"):
        return [], None
    rows, limit = [], None
    for key, label in T7_SETTINGS:
        if key not in t7:
            continue
        r, f = t7[key]["block"], 1e9 / 16.0 / t7[key]["hz"]
        limit = r["limit"]
        tip = ("%s: the mean block has %.1f ticks at the slow offset and %.1f ticks at the fast offset (%.2f and %.2f ns per key token). "
               "Difference %+.1f ticks, interval %+.1f to %+.1f ticks, %d pairs. Verdict of the rule: %s." % (
                   label, r["mean_a"], r["mean_b"], r["mean_a"] * f, r["mean_b"] * f, r["mean"], r["lo"], r["hi"], r["n"], r["verdict"]))
        rows.append(dict(label=label, machine="amd", mean=r["mean"], lo=r["lo"], hi=r["hi"], verdict=r["verdict"], tip=tip, n=r["n"],
                         a=r["mean_a"], b=r["mean_b"], pace_a=r["mean_a"] * f, pace_b=r["mean_b"] * f))
    return rows, limit


def t7_table(rows, limit, G):
    return G.table(["Setting", "Pairs", "Slow offset, ticks", "Fast offset, ticks", "Difference and its interval, ticks",
                    "Time per key token at the fast offset, ns", "Limit, ticks", "Verdict"],
                   [[G.esc(r["label"]), "%d" % r["n"], "{:,.1f}".format(r["a"]), "{:,.1f}".format(r["b"]),
                     '%+.1f<span class="sub">%+.1f to %+.1f</span>' % (r["mean"], r["lo"], r["hi"]), "%.2f" % r["pace_b"],
                     "%.1f" % limit, G.esc(r["verdict"])] for r in rows])


T9 = (("test9_amd", "amd"), ("test9_intel", "intel"))
T9_USERS = {"N": 1, "D": 2, "T": 4, "K": 8, "X": 16}


def users_groups(data):
    """Groups of the interval chart of test 9: the block difference (slow offset minus fast offset) of every cell, in
    ns per key token, so that both CPUs share one axis. Returns (groups, lowest end, highest end)."""
    groups, ends = [], [0.0]
    for key, machine in T9:
        d = data.get(key)
        if not d or d.get("noisy"):
            continue
        rows = []
        for c in d["cells"]:
            if c not in d:
                continue
            r = d[c]
            bd, f = r["block_diff_ticks"], 1e9 / 16.0 / r["hz"]
            u = T9_USERS[c]
            label = "%d user%s: %s MiB of rows per decode step" % (u, "" if u == 1 else "s", "{:,.0f}".format(r["rows_mib_per_step"]))
            tip = ("%s, %d user%s: the mean block has %.1f ticks at the slow offset and %.1f ticks at the fast offset. Difference %+.1f ticks "
                   "(%+.2f ns per key token), interval %+.1f to %+.1f ticks, %d pairs. Words of the rule: %s." % (
                       NAMES[machine], u, "" if u == 1 else "s", r["block"]["mean_a"], r["block"]["mean_b"], bd["mean"], bd["mean"] * f,
                       bd["lo"], bd["hi"], bd["n"], bd["word"]))
            rows.append(dict(label=label, machine=machine, mean=bd["mean"] * f, lo=bd["lo"] * f, hi=bd["hi"] * f, verdict=bd["word"], tip=tip))
            ends += [bd["lo"] * f, bd["hi"] * f]
        if rows:
            groups.append(("%s, one engine (%d pairs each)" % (NAMES[machine], d["pairs"]), rows))
    return groups, min(ends), max(ends)


def users_slow_rows(data):
    """Rows of the dumbbell chart of test 9: the share of slow blocks of every cell, ring = fast offset, dot = slow offset."""
    rows = []
    for key, machine in T9:
        d = data.get(key)
        if not d or d.get("noisy"):
            continue
        for c in d["cells"]:
            if c not in d:
                continue
            r, u = d[c], T9_USERS[c]
            sl = r["slow"]
            label = "%s, %d user%s" % (NAMES[machine], u, "" if u == 1 else "s")
            tip = ("%s: %.2f %% of the blocks are slow at the fast offset, %.2f %% at the slow offset (a slow block has %d ticks or more in this cell). "
                   "Difference %+.2f points (%+.2f to %+.2f), %d pairs." % (label, sl["mean_b"], sl["mean_a"], r["limit_ticks"], sl["mean"], sl["lo"], sl["hi"], sl["n"]))
            rows.append(dict(label=label, machine=machine, a=sl["mean_a"], b=sl["mean_b"], note="%+.2f points" % sl["mean"], tip=tip))
    return rows


def users_table(data, G):
    rows = []
    for key, machine in T9:
        d = data.get(key)
        if not d:
            continue
        for c in d["cells"]:
            if c not in d:
                continue
            r = d[c]
            bd, f, s, l = r["block_diff_ticks"], 1e9 / 16.0 / r["hz"], r["slow"], r["layer_us"]
            u = T9_USERS[c]
            rows.append(["%s, %d user%s" % (NAMES[machine], u, "" if u == 1 else "s"), "{:,.0f}".format(r["rows_mib_per_step"]),
                         "%d" % bd["n"], "%.2f" % (r["block_ticks"]["b"] * f),
                         '%+.1f<span class="sub">%+.1f to %+.1f</span>' % (bd["mean"], bd["lo"], bd["hi"]),
                         '%+.2f<span class="sub">%+.2f to %+.2f</span>' % (s["mean"], s["lo"], s["hi"]),
                         '%+.2f<span class="sub">%+.2f to %+.2f</span>' % (l["mean"], l["lo"], l["hi"]),
                         G.esc(bd["word"])])
    return G.table(["Cell", "Rows per decode step, MiB", "Pairs", "Fast offset, ns per key token", "Block difference, ticks",
                    "Slow blocks, points", "Layer time, us", "Words of the rule"], rows) if rows else ""


def users_contrasts(data, G):
    rows = []
    for key, machine in T9:
        d = data.get(key)
        if not d:
            continue
        for k, r in d.get("contrasts", {}).items():
            hi_c, lo_c = k.split(" minus ")
            rows.append(["%s: %d users against %d user%s" % (NAMES[machine], T9_USERS[hi_c], T9_USERS[lo_c], "" if T9_USERS[lo_c] == 1 else "s"),
                         "%+.1f" % r["mean"], "%+.1f to %+.1f" % (r["lo"], r["hi"]), G.esc(r["word"])])
    return G.table(["Two cells of one CPU", "Block difference of the cell with more users minus the other, ticks", "Interval, ticks", "Words of the rule"], rows) if rows else ""


def scan_series(data):
    """Series of the scan chart. With the scan of this plan on the AMD CPU (one engine, the build of the Intel scan)
    the stored AMD scan (two engines, an older probe build) is drawn dashed beside it."""
    out, new = [], "scan_amd_h" in data
    for key, machine, label, dashed in (("scan_amd_h", "amd", "AMD CPU, one engine", False),
                                        ("scan_amd", "amd", "AMD CPU, stored scan" if new else "AMD CPU", new),
                                        ("scan_intel", "intel", "Intel CPU, one engine" if new else "Intel CPU", False)):
        d = data.get(key)
        if d:
            out.append((machine, label, {int(o): (r["dev_percent"], r["layer_us"]) for o, r in d["table"].items()}, dashed))
    return out


# ---- where the difference sits inside a layer (exploring read-outs of sw-own-join.py) --------------------------------
SPLIT_PARTS = (("T3 minus busy per job, the wait before the compute", "before the compute: the wait for the K and V values"),
               ("own ticks per job (T2 minus T5)", "in the job: the workers compute"),
               ("join wait per job (T5)", "in the job: the workers wait for each other"),
               ("T4 minus T3, from the return of the job to the next job", "between two jobs"))
SPLIT_GROUPS = (("split_intel_a", "intel", "Intel CPU, one engine, 55 workers"),
                ("split_amd_a", "amd", "AMD CPU, one engine, 70 workers, the build of the Intel row"),
                ("split_amd_t1", "amd", "AMD CPU, one engine, 70 workers, both arrays moved"),
                ("split_amd_t1b", "amd", "AMD CPU, one engine, 55 workers and 16 huge pages, both arrays moved"))


SPLIT_REQUEST = (("split_amd_k10_d0", "amd", "AMD CPU, 4 users, without the request"),
                 ("split_amd_k10_d8", "amd", "AMD CPU, 4 users, with the request"))


def split_groups(data, spec=None):
    """Groups of the parts chart and the rows of its table. Each read-out holds the four parts of the layer period in
    ticks, pooled over the software-attention layers, as pair differences (slow offset minus fast offset)."""
    groups, rows = [], []
    for key, machine, label in (spec or SPLIT_GROUPS):
        d = data.get(key)
        if not d:
            continue
        f = 1e6 / d["hz"]
        total = d["split"]["T4, the layer period on worker 0"]
        n, items = len(total["d"]), []
        for part, name in SPLIT_PARTS:
            r = d["split"][part]
            us, share = r["mean"] * f, 100.0 * r["mean"] / total["mean"]
            note = ("%.0f %% of the difference" % share) if machine == "amd" else ""
            tip = "%s, %s: %+.3f us (%+.1f ticks), higher at the slow offset in %d of %d pairs. Fast offset %.1f us, slow offset %.1f us." % (
                label, name, us, r["mean"], r["above_zero"], n, r["b"] * f, r["a"] * f)
            items.append(dict(label=name, value=us, note=note, tip=tip))
            rows.append([label + ": " + name, "%.2f" % (r["a"] * f), "%.2f" % (r["b"] * f), "%+.3f" % us, "%d of %d" % (r["above_zero"], n)])
        rows.append(["<b>%s: the whole layer</b>" % label, "%.2f" % (total["a"] * f), "%.2f" % (total["b"] * f), "<b>%+.3f</b>" % (total["mean"] * f),
                     "%d of %d" % (total["above_zero"], n)])
        groups.append(("%s: %+.2f us in the whole layer (%d pairs)" % (label, total["mean"] * f, n), machine, items))
    return groups, rows


# ---- test 10: the block time distributions and the prefetch request ------------------------------------------------
HIST_CPU = (      # machine, (read-out key, cell, setting) in the order of preference, title
    ("amd", (("test9_amd_hist", "N", "B0"),), "AMD CPU, 1 user, fast offset"),
    ("amd", (("test9_amd_hist", "T", "B0"), ("test10_amd", "T", "B0")), "AMD CPU, 4 users, fast offset"),
    ("amd", (("test9_amd_hist", "X", "B0"),), "AMD CPU, 16 users, fast offset"),
    ("intel", (("test9_intel_hist", "T", "B0"), ("test10_intel", "T", "B0")), "Intel CPU, 4 users, fast offset"),
    ("intel", (("test9_intel_hist", "X", "B0"), ("test10_intel", "X", "B0")), "Intel CPU, 16 users, fast offset"),
)
HIST_REQUEST = (  # the AMD runs of the prefetch test
    ("amd", (("test10_amd", "T", "A0"),), "Slow offset, without the request"),
    ("amd", (("test10_amd", "T", "A8"),), "Slow offset, with the request"),
    ("amd", (("test10_amd", "T", "B0"),), "Fast offset, without the request"),
    ("amd", (("test10_amd", "T", "B8"),), "Fast offset, with the request"),
)
T10_ROWS = (  # read-out key, machine, cell, setting without the request, setting with it, contrast, label
    ("test10_amd", "amd", "T", "A0", "A8", "RA", "AMD CPU, 4 users, slow offset"),
    ("test10_amd", "amd", "T", "B0", "B8", "RB", "AMD CPU, 4 users, fast offset"),
    ("test10_intel", "intel", "T", "B0", "B8", "RB", "Intel CPU, 4 users, fast offset"),
    ("test10_intel", "intel", "X", "B0", "B8", "RB", "Intel CPU, 16 users, fast offset"),
)


def block_groups(hp, hz, limit_ticks):
    """Describe a block time distribution: hp = percent of the blocks in each of 32 classes of 256 ticks (the last
    class is open). Main class = the class with the largest share. Second group = the largest class beyond the first
    rise after the main class, with every neighbour class that holds at least half of its share. It counts as a
    group only with a share of 1 % or more in its largest class. Middle = the blocks from the limit of a slow block
    up to the second group."""
    w = 256.0 / hz * 1e9
    main = max(range(31), key=lambda i: hp[i])
    i = main
    while i + 1 <= 30 and hp[i + 1] <= hp[i]:
        i += 1
    out = dict(main_lo=main * w, main_hi=(main + 1) * w, last=hp[31], second=None)
    lim = int(limit_ticks // 256)
    if i + 1 <= 30:
        peak = max(range(i + 1, 31), key=lambda k: hp[k])
        if hp[peak] >= 1.0:
            lo = hi = peak
            while lo - 1 > i and hp[lo - 1] >= 0.5 * hp[peak]:
                lo -= 1
            while hi + 1 <= 30 and hp[hi + 1] >= 0.5 * hp[peak]:
                hi += 1
            out["second"] = dict(lo=lo * w, hi=(hi + 1) * w, share=sum(hp[lo:hi + 1]), dist_us=(peak - main) * w / 1000.0,
                                 middle=sum(hp[lim:lo]) if lo > lim else None)
    return out


HIST_SOURCES = (  # read-out key, machine, name in the sentences, label of the runs
    ("test9_amd_hist", "amd", "h9a", "pairs of the user-count test"),
    ("test9_intel_hist", "intel", "h9i", "pairs of the user-count test"),
    ("test10_amd", "amd", "h10a", "rounds of the prefetch test"),
    ("test10_intel", "intel", "h10i", "pairs of the prefetch test"),
)
SETTING_NAMES = {"A0": "slow offset", "B0": "fast offset", "A8": "slow offset, with the request", "B8": "fast offset, with the request"}


def group_rows(data, n, G):
    """Table of the block time groups for every cell and setting of the read-outs that hold a distribution. It also
    fills the names g_<source>_<cell>_<setting>_<what> of the sentences."""
    rows = []
    for key, machine, name, runs in HIST_SOURCES:
        d = data.get(key)
        if not d:
            continue
        for cell, v in d["cells"].items():
            u = T9_USERS[cell]
            for st in ("B0", "A0", "B8", "A8"):
                if st not in v["settings"]:
                    continue
                x = v["settings"][st]
                g = block_groups(x["hist_percent"], v["hz"], v["limit_ticks"])
                q = "g_%s_%s_%s" % (name, cell, st)
                n[q + "_main"] = "{:,.0f} to {:,.0f} ns".format(g["main_lo"], g["main_hi"])
                n[q + "_slow"] = "%.2f %%" % x["slow"]
                n[q + "_last"] = "%.2f %%" % g["last"]
                sec = g["second"]
                if sec:
                    n[q + "_second"] = "{:,.0f} to {:,.0f} ns".format(sec["lo"], sec["hi"])
                    n[q + "_second_share"] = "%.2f %%" % sec["share"]
                    n[q + "_second_us"] = "%.2f us" % sec["dist_us"]
                    if sec["middle"] is not None:
                        n[q + "_middle"] = "%.2f %%" % sec["middle"]
                rows.append(["%s, %d user%s, %s (%s)" % (NAMES[machine], u, "" if u == 1 else "s", SETTING_NAMES[st], runs),
                             "{:,.0f} to {:,.0f}".format(g["main_lo"], g["main_hi"]),
                             "{:,.0f} to {:,.0f}".format(sec["lo"], sec["hi"]) if sec else "none",
                             ("%.2f" % sec["dist_us"]) if sec else "-", ("%.2f" % sec["share"]) if sec else "-",
                             ("%.2f" % sec["middle"]) if sec and sec["middle"] is not None else "-", "%.2f" % g["last"], "%.2f" % x["slow"]])
    dist = {}
    for key, name in (("test9_amd_hist", "a"), ("test9_intel_hist", "i")):
        v = data.get(key, {}).get("cells", {}).get("T")
        if v and "B0" in v["settings"]:
            g = block_groups(v["settings"]["B0"]["hist_percent"], v["hz"], v["limit_ticks"])
            if g["second"]:
                dist[name] = g["second"]["dist_us"]
    if len(dist) == 2:
        n["g_ratio_T"] = "%.1f" % (dist["a"] / dist["i"])
    return G.table(["Runs", "Largest class, ns", "Second group, ns", "Second group above the largest class, us", "Blocks in the second group, %",
                    "Blocks between the slow limit and the second group, %", "Blocks in the last class, %", "Slow blocks, %"], rows) if rows else ""


def hist_panels(data, spec, slow_only=False):
    """Panels of a histogram chart: the share of blocks by block time, in ns. spec = HIST_CPU or HIST_REQUEST. Each
    panel takes the first read-out of its list that exists. slow_only = draw only the classes at or above the limit of
    a slow block (for a chart with a zoomed vertical axis), with the share of slow blocks in the title."""
    panels = []
    for machine, sources, title in spec:
        for key, cell, st in sources:
            v = data.get(key, {}).get("cells", {}).get(cell)
            if v and st in v["settings"]:
                break
        else:
            continue
        w = 256.0 / v["hz"] * 1e9            # one class of the block timers, in ns
        hp = v["settings"][st]["hist_percent"]
        limit = v["limit_ticks"] / v["hz"] * 1e9
        bars = [(i * w, (i + 1) * w, hp[i]) for i in range(32)]
        if slow_only:
            panels.append(dict(title="%s: %.2f %% of the blocks are slow" % (title, v["settings"][st]["slow"]), machine=machine,
                               bars=[x for x in bars if x[0] >= limit - 1e-6], limit=limit, last_open=True, marks=[]))
            continue
        panels.append(dict(title=title, machine=machine, bars=bars, limit=limit, last_open=True,
                           marks=[(limit, 32 * w, "%.1f %% of the blocks are slow" % v["settings"][st]["slow"])]))
    return panels


def signed(v, unit, fmt="%+.2f"):
    """A signed value with its unit. A value that rounds to zero prints without a sign."""
    t = fmt % v
    return "%s %s" % (t.lstrip("+-") if float(t) == 0 else t, unit)


def request_rows(data, what):
    """Rows of the dumbbell charts of test 10: ring = without the request, dot = with it."""
    rows = []
    for key, machine, cell, s0, s8, ck, label in T10_ROWS:
        v = data.get(key, {}).get("cells", {}).get(cell)
        if not v or s0 not in v["settings"] or s8 not in v["settings"] or ck not in v["contrasts"]:
            continue
        a, b = v["settings"][s8], v["settings"][s0]
        if what == "slow":
            c = v["contrasts"][ck]["slow"]
            rows.append(dict(label=label, machine=machine, b=b["slow"], a=a["slow"], note=signed(c["mean"], "points"),
                             tip="%s: %.2f %% slow blocks without the request, %.2f %% with it. Difference %+.2f points (%+.2f to %+.2f), %d pairs: %s."
                             % (label, b["slow"], a["slow"], c["mean"], c["lo"], c["hi"], c["n"], c["word"])))
        else:
            c, f = v["contrasts"][ck]["block"], 1e9 / 16.0 / v["hz"]
            rows.append(dict(label=label, machine=machine, b=b["ns_per_token"], a=a["ns_per_token"], note=signed(c["mean"] * f, "ns"),
                             tip="%s: %.2f ns per key token without the request, %.2f ns with it. Block difference %+.1f ticks (%+.1f to %+.1f), %d pairs: %s."
                             % (label, b["ns_per_token"], a["ns_per_token"], c["mean"], c["lo"], c["hi"], c["n"], c["word"])))
    return rows


def request_table(data, G):
    rows = []
    names = {"D0": "Slow offset minus fast offset, without the request", "D8": "Slow offset minus fast offset, with the request",
             "RB": "With the request minus without it, fast offset", "RA": "With the request minus without it, slow offset"}
    for key, machine, cells in (("test10_amd", "amd", ("T",)), ("test10_intel", "intel", ("T", "X"))):
        d = data.get(key)
        if not d:
            continue
        for cell in cells:
            v = d["cells"].get(cell)
            if not v:
                continue
            for ck in ("D0", "D8", "RB", "RA"):
                if ck not in v["contrasts"]:
                    continue
                c = v["contrasts"][ck]
                rows.append(["%s, %d users: %s" % (NAMES[machine], T9_USERS[cell], names[ck]), "%d" % c["block"]["n"],
                             "%+.1f (%+.1f to %+.1f)" % (c["block"]["mean"], c["block"]["lo"], c["block"]["hi"]),
                             "%+.2f (%+.2f to %+.2f)" % (c["slow"]["mean"], c["slow"]["lo"], c["slow"]["hi"]),
                             "%+.2f (%+.2f to %+.2f)" % (c["layer_us"]["mean"], c["layer_us"]["lo"], c["layer_us"]["hi"]),
                             G.esc(c["block"]["word"])])
    return G.table(["Contrast", "Rounds or pairs", "Mean block, ticks", "Slow blocks, points", "Layer time, us", "Words of the design for the mean block"],
                   rows) if rows else ""


# ---- the table of the candidate differences -----------------------------------------------------------------------
CANDIDATES = (
    # key, difference, value in the Intel runs, value in the AMD runs, test
    ("engines", "Number of engines on the machine", "1", "2", "One engine against two engines on the AMD CPU (test 1)"),
    ("workers", "Workers of one engine", "55", "70 and 71", "The AMD CPU with 55 workers and 16 huge pages (test 1b)"),
    ("hugepages", "Huge pages of one engine", "16", "44", "The same runs (test 1b)"),
    ("socket2", "Work on the second CPU socket", "work of other users, {load_intel_node0} busy", "our second engine", "One engine on the AMD CPU leaves the second socket idle (test 1)"),
    ("users", "Users on one engine", "4, and 4 and 16 in the last two tests", "4, and 1 to 16 in the test with more users",
     "1, 2, 4, 8 and 16 users on the AMD CPU, 4 and 16 users on the Intel CPU (test 9)"),
    ("l1", "First-level data cache of a core", "48 KiB, 12 ways", "32 KiB, 8 ways", "Extra cache load on the Intel CPU (test 3)"),
    ("pace", "Time of the dot-product loop per key token", "{t2i_a_pace_b}", "{t2a_a_pace_b}", "The AMD loop slowed to the Intel pace (test 7)"),
    ("prefetch", "Hardware prefetchers, as the vendor texts name them [Ref8]. The settings of both machines are not read",
     "a next-page prefetcher, a page prefetcher of the third-level cache, an array-of-pointers prefetcher, and the prefetchers of the earlier Intel cores",
     "L1 Stream, L1 Stride, L1 Region, L2 Stream, L2 Up/Down",
     "A prefetch request for the K rows in software (test 10). The switches of the prefetchers themselves (test 4) need root on an AMD machine and did not run"),
    ("l2l3", "Second-level and third-level cache", "2 MiB, and 432 MiB for 72 cores", "1 MiB, and 32 MiB for 8 cores",
     "1 to 16 users on one engine, which changes the amount of K and V rows that one decode step reads (test 9)"),
    ("memfw", "Memory speed and firmware settings", "not read", "not read", "No test designed"),
    ("software", "Versions of the Linux kernel and the C library", "the versions of delphi-3b35", "the versions of andoria-b1a3", "Before this plan: a second AMD machine with the versions of delphi-3b35"),
)


def candidates_table(n, G):
    rows = []
    for key, what, intel, amd, test in CANDIDATES:
        word, sentence = STATUS.get(key, ("DRAFT", "DRAFT"))
        rows.append([G.esc(what), G.esc(intel.format_map(n)), G.esc(amd.format_map(n)), G.esc(test), "<b>%s</b>. %s" % (G.esc(word), sentence.format_map(n))])
    return G.table(["Difference between the two systems", "Intel runs", "AMD runs", "Test", "Result"], rows, num_from=99)


def share_axis(rows, room=1.4):
    """Top and step of the axis of a dumbbell chart of shares in percent, with room for the value labels at the right."""
    top = room * max(max(r["a"], r["b"]) for r in rows)
    step = 2.0 if top <= 16 else 4.0
    return step * int(top / step + 1), step


def paras(items, n):
    return "".join("<p>%s</p>" % s.format_map(n) for s in items)


def bullets(items, n):
    return "<ul>%s</ul>" % "".join("<li>%s</li>" % s.format_map(n) for s in items) if items else ""


def build(data, G):
    n = numbers(data)
    # CPU use that the run scripts sampled before the runs of the page, as ranges per machine.
    for machine in ("intel", "amd"):
        v, cnt = G.load_range(machine, [r for _, m, rs in run_lists(data) if m == machine for r in rs])
        for k, name in (("busy_all", "all"), ("busy_node0", "node0"), ("busy_node1", "node1")):
            if k in v:
                n["load_%s_%s" % (machine, name)] = "%.2f to %.2f %%" % v[k]
        n["load_%s_runs" % machine] = "%d" % cnt
    parts = ['<section class="short"><h2>Short version</h2>%s</section>' % paras(SHORT, n)]
    parts.append("<details><summary>Words used here</summary><ul>%s</ul></details>" % "".join("<li>%s</li>" % w for w in WORDS))
    answer_at = len(parts)      # the answer section is built at the end, when every number of the page exists
    groups = layer_groups(data)
    for machine in ("intel", "amd"):
        rows = [r for _, items in groups for r in items if r["machine"] == machine]
        n["layer_%s_rows" % machine] = "%d" % len(rows)
        for word in ("same", "open", "differs"):
            n["layer_%s_%s" % (machine, word)] = "%d" % sum(1 for r in rows if r["verdict"].startswith(word))
    if groups:
        ends = [r["hi"] for _, items in groups for r in items]
        chart = G.chart_intervals(groups, "layer time in % of the fast offset", LIMIT_PCT, -1.0, max(3.5, 0.5 * int(max(ends) / 0.5 + 1)), 0.5,
                                  "Layer time difference between the slow and the fast array offset, for every comparison of both CPUs",
                                  fmt="%+.2f", band_text="inside ±1.17 %: the Intel rule says \"same\"")
        parts.append("<section><h2>Layer time at the slow offset against the fast offset</h2>%s%s%s</section>" % (
            paras(SECTION["layer"], n), G.figure(
                chart, TAKE["layer"].format_map(n), "Each row is one comparison: the dot is the mean of the pair differences (slow offset minus fast offset), "
                "and the line is the interval of the rule. The gray band is the range in which the rule of the Intel runs says \"same\". "
                "The rule of the AMD runs has the limit 2.6 us. The short dark mark on an AMD row shows that limit in percent of the row."), layer_table(groups, G)))
        other = other_table(data, G)
        if other:
            parts.append("<details><summary>The other quantities of the block timers</summary>%s</details>" % other)
    sgroups, srows = split_groups(data)
    if sgroups:
        ends = [r["value"] for _, _, rows in sgroups for r in rows]
        hi = float(int(max(ends) + 1.0))
        chart = G.chart_parts(sgroups, "us", -1.0, max(hi, 3.0), 1.0,
                              "The four parts of the layer time difference between the slow and the fast array offset, for one Intel comparison and the AMD comparisons")
        parts.append("<section><h2>Where the difference sits inside a layer</h2>%s%s%s</section>" % (
            paras(SECTION.get("split", []), n), G.figure(
                chart, TAKE.get("split", "DRAFT take-away.").format_map(n),
                "Each bar is one part of the layer time, as the mean difference between the slow and the fast offset. The four parts of a group add up "
                "to the difference of the whole layer. The values come from tron's own timers and are exploring: no rule was fixed for them."),
            "<details><summary>The exact values of the parts</summary>%s</details>" % G.table(
                ["Part of the layer time", "Slow offset, us", "Fast offset, us", "Difference, us", "Pairs with a higher value at the slow offset"], srows)))
    pace, slow = block_rows(data, "pace"), block_rows(data, "slow")
    if pace:
        c1 = G.chart_dumbbell(pace, "mean time per key token inside the dot-product loop, ns", 50.0, 100.0, 10.0,
                              "Mean time per key token at the fast and at the slow array offset, for both CPUs", fmt="%.1f")
        shi, sstep = share_axis(slow)
        c2 = G.chart_dumbbell(slow, "share of slow blocks, % of the blocks of 16 key tokens", 0.0, shi, sstep,
                              "Share of slow blocks at the fast and at the slow array offset, for both CPUs", fmt="%.2f")
        cap = ("Ring: the fast offset. Filled dot: the slow offset. Means over 8 pairs of runs with one engine. "
               "The number at the right is the slow offset minus the fast offset.")
        parts.append("<section><h2>Inside the dot-product loop</h2>%s%s%s</section>" % (
            paras(SECTION["loop"], n), G.figure(c1, TAKE["pace"].format_map(n), cap), G.figure(c2, TAKE["slow"].format_map(n), cap)))
    t7_rows, t7_limit = t7_block_rows(data)
    if t7_rows:
        # Axis: whole steps of 20 ticks around the intervals and the band of the limit.
        ends = [r["lo"] for r in t7_rows] + [r["hi"] for r in t7_rows] + [-t7_limit, t7_limit]
        lo, hi = 20.0 * int(min(ends) // 20 - 1), 20.0 * int(max(ends) // 20 + 1)
        chart = G.chart_intervals([("AMD CPU, mean time of a block of 16 key tokens (8 pairs each)", t7_rows)], "ticks of the CPU clock per block",
                                  t7_limit, lo, hi, 40.0 if hi - lo > 240 else 20.0,
                                  "Difference of the mean block time between the slow and the fast array offset on the AMD CPU, without a wait, "
                                  "with a wait at every key token, and with the same total wait once per page visit",
                                  fmt="%+.1f", band_text="inside ±%.1f ticks: the rule says \"same\"" % t7_limit, short="ticks",
                                  tick_fmt="%+.0f", verdict_dx=92)
        parts.append("<section><h2>The AMD loop at the pace of the Intel loop</h2>%s%s%s</section>" % (
            paras(SECTION.get("pace", []), n), G.figure(
                chart, TAKE.get("t7", "DRAFT take-away.").format_map(n),
                "Each row is one setting of the probe build: the dot is the mean of the pair differences of the block time (slow offset minus fast offset), "
                "and the line is the interval of the rule. The gray band is the range in which the rule says \"same\". "
                "A block is the time that the loop needs for 16 key tokens, with the wait of the setting inside it.", legend=False),
            t7_table(t7_rows, t7_limit, G)))
    ugroups, ulo, uhi = users_groups(data)
    if ugroups:
        lo, hi = 1.0 * int(ulo - 1.0), 1.0 * int(uhi + 1.0)
        chart = G.chart_intervals(ugroups, "ns per key token", None, lo, hi, 1.0 if hi - lo <= 8 else 2.0,
                                  "Difference of the block time between the slow and the fast array offset for 1 to 16 users on the AMD CPU "
                                  "and for 4 and 16 users on the Intel CPU, in ns per key token",
                                  fmt="%+.2f", short="ns", tick_fmt="%+.0f", verdict_dx=70)
        urows = users_slow_rows(data)
        uhi2, ustep2 = share_axis(urows)
        chart2 = G.chart_dumbbell(urows, "share of slow blocks, % of the blocks of 16 key tokens", 0.0, uhi2, ustep2,
                                  "Share of slow blocks at the fast and at the slow array offset for every count of users, for both CPUs", fmt="%.2f")
        parts.append("<section><h2>More users: more K and V rows in every decode step</h2>%s%s%s%s%s</section>" % (
            paras(SECTION.get("users", []), n), G.figure(
                chart, TAKE.get("users", "DRAFT take-away.").format_map(n),
                "Each row is one count of users on one engine, with prompt 2048: the dot is the mean of the pair differences of the block time "
                "(slow offset minus fast offset) per key token, and the line is the interval of the rule. A block is the time that the "
                "dot-product loop needs for 16 key tokens. The rows of one decode step are the stored key and value data that the CPU reads "
                "(512 bytes per key token)."),
            G.figure(chart2, TAKE.get("users_slow", "DRAFT take-away.").format_map(n),
                     "Ring: the fast offset. Filled dot: the slow offset. Means over the pairs of each count of users. The limit of a slow block is "
                     "1.5 times the usual block of the cell. The number at the right is the slow offset minus the fast offset."),
            users_table(data, G), "<details><summary>The cells against each other</summary>%s</details>" % users_contrasts(data, G)))
    gtable = group_rows(data, n, G)
    panels = hist_panels(data, HIST_CPU)
    if panels:
        chart = G.chart_hist(panels, 3500.0, 500.0, "Share of the blocks by the time of one block at the fast offset, for the AMD CPU with 1, 4 and "
                             "16 users and for the Intel CPU with 4 and 16 users")
        parts.append("<section><h2>How long one block takes on each CPU</h2>%s%s%s</section>" % (
            paras(SECTION.get("hist", []), n), G.figure(
                chart, TAKE.get("hist", "DRAFT take-away.").format_map(n),
                "Each bar is one class of the block timers (256 ticks of the CPU clock: 107 ns on the AMD CPU, 95 ns on the Intel CPU). "
                "The height is the share of the blocks of the runs of that setting. The last bar holds every longer block. "
                "The dashed line is the limit of a slow block: 1.5 times the usual block of the CPU."),
            ("<details><summary>The groups of the block times for every count of users and every setting</summary><p>Second group: the largest "
             "class beyond the first rise after the largest class, with every neighbour class that holds at least half of its share. It counts as a "
             "group only when its largest class holds 1 %% of the blocks or more. Exploring: no rule was fixed for these values.</p>%s</details>" % gtable)
            if gtable else ""))
    rslow, rpace = request_rows(data, "slow"), request_rows(data, "pace")
    if rslow:
        hi, rstep = share_axis(rslow)
        c1 = G.chart_dumbbell(rslow, "share of slow blocks, % of the blocks of 16 key tokens", 0.0, hi, rstep,
                              "Share of slow blocks without and with the prefetch request for the K rows, for both CPUs", fmt="%.2f")
        lo2, hi2 = 10.0 * int(min(min(r["a"], r["b"]) for r in rpace) / 10.0), 10.0 * int(max(max(r["a"], r["b"]) for r in rpace) / 10.0 + 2)
        c2 = G.chart_dumbbell(rpace, "mean time per key token inside the dot-product loop, ns", lo2, hi2, 10.0,
                              "Mean time per key token without and with the prefetch request for the K rows, for both CPUs", fmt="%.1f")
        cap = ("Ring: without the request. Filled dot: with the request (the loop asks for the K row that it reads 8 key tokens later). "
               "The number at the right is the value with the request minus the value without it.")
        rpanels = hist_panels(data, HIST_REQUEST, slow_only=True)
        fig3 = G.figure(G.chart_hist(rpanels, 3500.0, 500.0, "Share of the slow blocks by the time of one block on the AMD CPU with 4 users, at both "
                                     "offsets, without and with the prefetch request", y_hi=4.0),
                        TAKE.get("request_hist", "DRAFT take-away.").format_map(n),
                        "Only the slow blocks are drawn, and the vertical axis ends at 4 %. The usual blocks, left of the dashed line, are left "
                        "out (the section on how long one block takes shows them). Each bar is one class of the block timers (256 ticks of the CPU clock, 107 ns). "
                        "The height is the share of all blocks of the runs of that setting. The last bar holds every longer block.") if rpanels else ""
        rgroups, rrows = split_groups(data, SPLIT_REQUEST)
        fig4 = ""
        if rgroups:
            ends = [r["value"] for _, _, items in rgroups for r in items]
            fig4 = G.figure(
                G.chart_parts(rgroups, "us", -1.0, max(float(int(max(ends) + 1.0)), 3.0), 1.0,
                              "The four parts of the layer time difference between the slow and the fast array offset on the AMD CPU with 4 users, "
                              "without and with the prefetch request"),
                TAKE.get("request_split", "DRAFT take-away.").format_map(n),
                "Each bar is one part of the layer time, as the mean difference between the slow and the fast offset over the 4 rounds. The four parts "
                "of a group add up to the difference of the whole layer. The values come from tron's own timers and are exploring.") + (
                "<details><summary>The exact values of the parts, without and with the request</summary>%s</details>" % G.table(
                    ["Part of the layer time", "Slow offset, us", "Fast offset, us", "Difference, us", "Rounds with a higher value at the slow offset"], rrows))
        parts.append("<section><h2>A prefetch request for the K rows</h2>%s%s%s%s%s%s</section>" % (
            paras(SECTION.get("request", []), n), G.figure(c2, TAKE.get("request_pace", "DRAFT take-away.").format_map(n), cap),
            G.figure(c1, TAKE.get("request_slow", "DRAFT take-away.").format_map(n), cap), fig3, fig4,
            "<details><summary>The contrasts of this test with their intervals</summary>%s</details>" % request_table(data, G)))
    series = scan_series(data)
    if series:
        chart = G.chart_scan(series, LIMIT_PCT, -2.0, 2.0,
                             "Layer time over 32 offsets of the array that the softmax step writes, for both CPUs, in percent against the median of each scan",
                             ranges=[(0, 640, "slow on the AMD CPU"), (768, 2048, "fast on the AMD CPU")] if "scan_amd" in data else ())
        parts.append("<section><h2>One run at each of 32 offsets</h2>%s%s</section>" % (paras(SECTION["scan"], n), G.figure(
            chart, TAKE["scan"].format_map(n), "Each point is one run. The value is the layer time of the run against the median of its scan. "
            "Single runs are exploring: an offset above the dashed line is a candidate for a pair comparison.")))
    parts.insert(answer_at, '<section><h2>Is "why only on the AMD CPU" answered?</h2>%s%s</section>' % (paras(ANSWER, n), candidates_table(n, G)))
    load = load_table(data, G)
    if load:
        parts.append("<section><h2>Machine load during the runs</h2>%s%s</section>" % (paras(SECTION["load"], n), load))
    if LIMITS:
        parts.append("<section><h2>What these tests cannot show</h2>%s</section>" % bullets(LIMITS, n))
    if WAITS:
        parts.append("<section><h2>Waits for jhan</h2>%s</section>" % bullets(WAITS, n))
    if REFS:
        parts.append("<section><h2>References</h2><ul>%s</ul></section>" % "".join(
            "<li>[Ref%d] %s</li>" % (i + 1, r.format_map(n)) for i, r in enumerate(REFS)))
    return parts

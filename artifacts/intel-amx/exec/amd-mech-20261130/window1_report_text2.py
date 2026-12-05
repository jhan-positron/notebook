# amd-mech-20261130: the prose and the page frame of the result page of run window 1, second version (read by
# gen_window1_report2.py). The blocks are HTML. A mark [[name]] is filled by the generator from result files.
# State of the text: 2026-12-01, after the builds Z, H, J and K.

SHORT = r"""
  <p>The place of one stack array slows tron on the nightly machine too: one attention layer takes [[g_min]] to [[g_max]] us longer for Muse Glimmer (about 2 %) and [[l_d]] us longer for llama-3.1-8b ([[l_pct]] %).</p>
  <p>The kernel itself is not slower on average (at most 1 % for Muse Glimmer, and 3 % faster for llama-3.1-8b). The time moves between page visits, single visits get much slower, and every worker waits for the one that finishes last.</p>
  <p>The array that decides is the one that the softmax step writes, by the addresses of its rows. A prefetch request for the key rows removes the loss for Muse Glimmer, and the part of the CPU that causes it is not named yet.</p>
"""

WORDS = r"""
  <ul>
    <li><b>tron</b>: the inference program under test. <b>rinzler</b>: its production server. <b>Kernel</b>: the compiled attention function of tron for one model shape, which runs on the CPU.</li>
    <li><b>KV page</b>: 64 stored tokens of one user. <b>K row</b>: the key vector of one stored token, 256 bytes. <b>V data</b>: the value vectors of the same tokens. <b>KV head</b>: one group of query heads that shares its K rows and V data (Muse Glimmer has 2, llama-3.1-8b has 8).</li>
    <li><b>Page visit</b>: one call of the kernel for one KV page and one query token. It has three phases: the fill of the score array and the copies of the query vectors, the dot-product loop over the K rows (<b>the loop</b>), and the softmax step with the sum of the V data.</li>
    <li><b>Score array</b> (<code>s_pages</code>): 16 rows of 64 scores on the stack, 4,096 bytes for Muse Glimmer. <b>Offset</b>: its start address modulo 4,096 (one memory page). <b>Slow offset</b>: 512 (1,280 for llama-3.1-8b). <b>Fast offset</b>: 2,304 (3,072 for llama-3.1-8b).</li>
    <li><b>One array / two arrays</b>: in tron the loop writes the scores to the array that the softmax step then uses. Some probe builds can give the loop an array of its own.</li>
    <li><b>Softmax array</b>: in the probe builds D, C, O and X the softmax step can write an array of its own and only read the score array. That array is the softmax array. <b>Line</b>: a cache line of 64 bytes. <b>Row</b>: the 4 lines of the array that belong to one query head.</li>
    <li><b>Block</b>: 16 key tokens in a row inside the loop. One block reads one memory page of K rows. <b>Slow block</b>: a block of 3,072 ticks and more. The usual block takes 1,536 to 2,047 ticks.</li>
    <li><b>Call</b>: a worker makes its page visits in calls. One call works through one section of KV pages, one visit after the other. <b>Place</b>: the number of a visit in its call (first, second, third, later).</li>
    <li><b>Attention job</b>: the work of one worker thread for one attention layer of one forward. Its stages, in order: wait for the query vectors, <b>ready pass</b> (the visits of the pages that were complete before the forward), wait for the new K/V rows, <b>pending pass</b> (the visits of the pages with the newest token), <b>join</b> (wait until every worker has ended its visits of a KV head, then merge the results).</li>
    <li><b>The last worker</b>: the worker whose visit is the last one of a KV head in a job. The joins of that KV head wait for it.</li>
    <li><b>Layer time</b>: the time of one attention layer, from tron's own timers, in microseconds (us). <b>Tick</b>: one tick of the CPU time stamp counter. 2,400 ticks are 1 us on this machine.</li>
    <li><b>Pilot comparison</b>: side A (slow offset) against side B (fast offset) by the layer time, with 4 pairs of runs. Rule, fixed before the runs: "differs" when the whole 97.5 % interval of the difference lies outside the limit (2.6 us for Muse Glimmer, 5.3 us for llama-3.1-8b), "same" when it lies inside, "open" otherwise. An open comparison gets 4 more pairs once.</li>
    <li><b>Probe build</b>: a test build of tron that is never merged. One binary reads its settings at start. <b>E</b>: the offsets can be set. <b>P</b>: E with an optional prefetch request. <b>Q to W</b>: two arrays, changed order, parts of the request, a memory fence. <b>Z, H, J, K, L</b>: more timers in tron's statistics, added one after the other on 2026-12-01 (Z stages of a job, H phases of a visit, J the last worker, K classes of visits and a shift of the score array by whole memory pages, L blocks of the loop). <b>N</b>: a prefetch request for the score lines. <b>D</b>: an array of its own for the softmax step, and a fence at every key token. <b>C</b>: extra reads directly before or after the softmax array. <b>O</b>: the rows of the softmax array in two pieces. <b>X</b>: build O with a timer for the phases of a visit by its place in the call.</li>
    <li><b>Prefetch request</b>: an instruction that asks the CPU to load a cache line before the program reads it. <b>Hardware prefetcher</b>: a part of the CPU that does this by itself.</li>
    <li><b>Controlled / exploring</b>: a controlled test has its rule fixed before it runs. An exploring read-out gives leads and decides nothing. <b>sd of the pairs</b>: the standard deviation of the differences of the pairs of runs.</li>
    <li><b>andoria-b1a3</b>: the AMD machine of the nightly tests (2 x AMD EPYC 9654, 8 FPGA cards). <b>Cell G</b>: Muse Glimmer 30B, 2 engines of 4 cards, 8 users, prompt length 1,024 tokens, 1,536 generated tokens. <b>Cell L</b>: llama-3.1-8b, 4 engines of 2 cards, 32 users, prompt length 4,096 tokens.</li>
  </ul>
"""

READING = r"""
  <p class="take">Decided: the slow offset costs time whenever one array has both roles, and a request for the K rows removes the cost.</p>
  <ul>
    <li><b>The effect is there in every build with one array.</b> [[n_one]] builds, each with the same pair of offsets. [[n_one_differs]] verdicts say "differs", and [[one_rest]].</li>
    <li><b>A request for the K rows removes it.</b> With the request of build P the two offsets are the "same". The request for the first V data alone changes nothing.</li>
    <li><b>The request costs nothing at the fast offset</b> ("same").</li>
    <li><b>The array that the softmax step writes carries it alone</b>, when that step gets an array of its own (builds D and C, "differs"). Extra reads next to that array change nothing ("differs" with them, "same" for them alone). Section 5 has the details.</li>
    <li><b>In build Q neither array alone brings the effect.</b> There a copy fills the softmax array just before the softmax step. llama-3.1-8b agrees: 2 pairs of that kind show no slower layer (exploring).</li>
    <li><b>Single details do not carry it:</b> the order of the 16 passes of the loop, the order of the softmax step, the order of the fill before the loop, a request for the score lines, and a fence before every key token.</li>
  </ul>
"""

TIME = r"""
<section>
  <h2>2. Where the time goes: into waiting for one worker</h2>
  <p>tron times its attention jobs itself. Build Z added a timer for every stage of a job, and build J added a record of the worker that ends a KV head last. The picture is one layer period of Muse Glimmer, with durations to scale.</p>
  <figure>
    <div class="legend"><span style="--c: [[BLUE]]">own work of the worker</span><span style="--c: [[GRAY]]">dashed: waiting</span><span style="--c: [[RED]]">added by the slow offset</span></div>
    <div class="scroll">[[lanes]]</div>
    <figcaption>Build J, cell G, means over 4 pairs of runs, fast offset. One layer period takes [[f_t4]] ticks ([[f_t4_us]] us). The red slices are to scale too: the slow offset adds [[f_c_end_d]] ticks ([[f_c_end_d_us]] us) to the last worker, and the join of every other worker waits that much longer. Simplified: the short stages of a typical worker are drawn as one block.</figcaption>
  </figure>
  <p class="take">A worker waits [[f_entry_us]] us for the query vectors and works [[f_ready_us]] us. Then it waits for the worker that finishes last, and that wait is what grows.</p>
  <ul>
    <li><b>The workers' own stages change little.</b> The ready pass changes by [[ready_lo]] to [[ready_hi]] ticks per worker in the [[n_stage_builds]] builds of the chart below (at most 1.2 %).</li>
    <li><b>The join stage is longer for every worker</b>, by [[join_lo]] to [[join_hi]] ticks. In build J the wait itself grows by [[f_t5_d]] ticks ([[f_t5_d_us]] us).</li>
    <li><b>The layer period grows by about twice that</b> ([[f_t4_d]] ticks, [[f_t4_d_us]] us). Half lies in the job as worker 0 sees it ([[f_t3_d]] ticks). The other half lies behind it. Hypothesis: Muse Glimmer has 2 KV heads, each with its own last worker, and worker 0 waits for one of them only. No run tested this.</li>
    <li><b>Forwards that work on prompt tokens show no loss</b> (-0.27 % for Muse Glimmer, +0.22 % for llama-3.1-8b, same runs). Their layer period is about 20 times as long. A late visit of 5,000 ticks is 0.04 % of it.</li>
  </ul>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">differs from zero by more than two standard errors</span><span style="--c: [[BLUE]]">does not</span></div>
    <div class="scroll">[[stage_chart]]</div>
    <figcaption>Each stage of an attention job, per worker and layer: slow offset minus fast offset. Dot: mean over the pairs. Line: one standard error to each side. The builds H and K have clock reads inside the kernel.</figcaption>
  </figure>
  <details><summary>The numbers of the stages</summary>[[stage_tab]]</details>
</section>
"""

LAST = r"""
<section>
  <h2>3. The worker that finishes last</h2>
  <p>In two thirds of the cases a KV head is complete when one worker ends its ready pass. Build J files what that worker did.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">differs from zero by more than two standard errors</span><span style="--c: [[BLUE]]">does not</span></div>
    <div class="scroll">[[crit_chart]]</div>
    <figcaption>The worker that completes a KV head in the ready pass: slow offset minus fast offset, in ticks. Line: one standard error to each side.</figcaption>
  </figure>
  <p class="take">At the slow offset the last worker spends [[f_c_ready_d]] ticks more in the kernel ([[f_c_ready_pct]] %), with the same number of page visits. The mean worker spends under 1 % more.</p>
  <ul>
    <li><b>Its last page visit alone is 17 to 21 % longer.</b></li>
    <li><b>Its decrement of the shared section counter takes about 80 ticks.</b> So the wait is not a slow counter, and the others do not see the end late.</li>
    <li><b>The loss is uneven.</b> In build J about 2 % of the ready visits move from the usual duration to a duration about 5,000 ticks longer (table below). A worker that gets one or two of them finishes last.</li>
  </ul>
  <details><summary>The numbers of the last worker</summary>[[crit_tab]]</details>
  <details><summary>Durations of the ready page visits, build J</summary>[[dur_tab]]</details>
</section>
"""

INSIDE = r"""
<section>
  <h2>4. What is slower inside a page visit</h2>
  <p>Build H reads the clock at the edges of the three phases of a visit.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">differs from zero by more than two standard errors</span><span style="--c: [[BLUE]]">does not</span></div>
    <div class="scroll">[[phase_chart]]</div>
    <figcaption>Ready page visits of full pages, per visit: slow offset minus fast offset. A visit takes about 19,000 ticks.</figcaption>
  </figure>
  <p class="take">The dot-product loop is [[loop_min]] to [[loop_max]] % slower at the slow offset. The softmax step takes a part of that back.</p>
  <ul>
    <li><b>The loop is the phase that reads the K rows.</b> This fits the stored samples of step 1, in which the K rows miss the cache twice as often at the slow place.</li>
    <li><b>The softmax step is shorter when the loop is longer.</b> Section 6 shows that the two changes sit in different visits of a call.</li>
    <li><b>The visits of the pages with the newest token are not slower</b> (-0.6 %). They spend two thirds of their time in the softmax step.</li>
  </ul>
  <p>Build K sorts the ready visits by three classes. It also has the score array in another memory page of the stack, and its effect is larger.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">differs from zero by more than two standard errors</span><span style="--c: [[BLUE]]">does not</span></div>
    <div class="scroll">[[class_chart]]</div>
    <figcaption>Build K, loop of a ready page visit: slow offset minus fast offset, by class of the visit. Address class: bits 15 and 16 of the address of the K rows. Age: KV pages between the K rows and the query token.</figcaption>
  </figure>
  <p class="take">The loop is slower in every class. No address class, no user and no age of the page carries the loss alone.</p>
  <details><summary>The numbers of the phases</summary>[[phase_tab]]</details>
  <details><summary>The numbers of the classes</summary>[[class_tab]]</details>
  [[shift]]
  [[blocks]]
  <p>The builds N and D change one detail of the kernel at a time. The chart has the block time for each setting.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">differs from zero by more than two standard errors</span><span style="--c: [[BLUE]]">does not</span></div>
    <div class="scroll">[[setting_chart]]</div>
    <figcaption>One block of 16 key tokens, ready page visits: offset 512 minus offset 2,304, 4 pairs per setting. A memory fence makes the blocks about 60 % longer at both offsets, so its row says little.</figcaption>
  </figure>
  <p class="take">A request for the score lines, the order of the fill and the fence lfence leave the slow blocks. They are gone when the softmax step writes an array of its own.</p>
  <ul>
    <li><b>In tron the softmax step reads a score row, writes it twice, and the V sum reads it again.</b> In build D these two writes and the reads of the V sum can go to an array of their own. The score array then keeps the fill, the score writes of the loop and one read per row.</li>
    <li><b>The fence lfence lets every earlier instruction finish before each key token.</b> The slow blocks stay with it. So a score write that is still unfinished when the next K row is read is not the cause.</li>
  </ul>
  <details><summary>The numbers of the settings</summary>[[setting_tab]]</details>
</section>
"""

SOFT = r"""
<section>
  <h2>5. The array that the softmax step writes decides</h2>
  <p>With an array of its own for the softmax step, the two arrays can be placed one by one. "Softmax array" is that array. A line is a cache line of 64 bytes, and the array has 16 rows of 4 lines, one row per query head.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">differs from zero by more than two standard errors</span><span style="--c: [[BLUE]]">does not</span></div>
    <div class="scroll">[[soft_chart]]</div>
    <figcaption>One block of 16 key tokens, ready page visits: side A minus side B, 4 pairs per comparison. A label of the form "512 | 1,280" gives the value of side A, then the value of side B.</figcaption>
  </figure>
  <p class="take">The slow blocks follow the offset of the softmax array alone. The array that the loop writes can lie anywhere.</p>
  <ul>
    <li><b>In the loop no instruction touches the softmax array.</b> So the softmax step leaves something behind that makes the following loops slower.</li>
    <li><b>The effect is 1.4 to 1.9 times the effect of tron as it is</b>, measured in the same build.</li>
    <li><b>Extra reads next to the array move nothing.</b> Build C can read lines directly after the array or directly before it. With the array at 512 the slow blocks stay when the reads go on for 16 more lines. They do not appear when the reads end 8 lines after a page boundary, and not when they start there. So the lines of the array itself count, and not the place where the access stream of the softmax step starts or ends.</li>
    <li><b>One earlier result is explained by a copy.</b> In build Q the softmax array alone at 512 gave "same". There a copy had written every line of that array just before the softmax step. Hypothesis: the loss needs that the softmax step finds its lines outside the first-level cache. No run tested this.</li>
  </ul>
  <details><summary>The numbers of these comparisons</summary>[[soft_tab]]</details>
  <p>One run per offset of the softmax array gives the curve. The score array and the query copies stay at 2,304.</p>
  <figure>
    <div class="scroll">[[escan_chart]]</div>
    <figcaption>Build D, cell G, [[es_n]] offsets in steps of 128 bytes, one run each (exploring). A point is uncertain by est. 0.5 points.</figcaption>
  </figure>
  <p class="take">The softmax array alone gives the slow range of tron: [[es_hi_min]] to [[es_hi_max]] % slow blocks at the offsets 0 to 640, against [[es_low_min]] to [[es_low_max]] % at the eight best offsets.</p>
  <ul>
    <li><b>The edge lies between 640 and 768</b>, as in the scans of tron as it is.</li>
    <li><b>There is a middle level at 2,176 to 3,328.</b> It starts 128 bytes below the offset of the score array and of the query copies. A comparison with 4 pairs confirms it (1,280 against 2,304: -1.4 to -1.6 points). Hypothesis: this level depends on where those two arrays lie. No run tested this.</li>
  </ul>
  <details><summary>The numbers of the scan</summary>[[escan_tab]]</details>
  [[HALVES]]
</section>
"""

HALVES = r"""
  <p>Build O puts the rows of the softmax array into two pieces: the rows of the query heads 0 to 7 in one array, the rows of the heads 8 to 15 in another. Each piece has its own offset.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">differs from zero by more than two standard errors</span><span style="--c: [[BLUE]]">does not</span></div>
    <div class="scroll">[[half_chart]]</div>
    <figcaption>Build O, cell G, 3 runs per setting (exploring): one block of 16 key tokens against the setting with both pieces at 1,280.</figcaption>
  </figure>
  <p class="take">The rows add up. The first half at the slow place brings a third of the effect, the second half two thirds, and both together bring all of it.</p>
  <ul>
    <li><b>The rows 0 to 7 at 512 lie inside one memory page.</b> So the effect does not need a page boundary inside the array.</li>
    <li><b>The second half holds the rows that cross the page boundary, and the rows that the softmax step writes last.</b> This block does not separate the two.</li>
  </ul>
  <details><summary>The numbers of the settings</summary>[[half_tab]]</details>
  [[XGROWS]]
"""

XGROWS = r"""
  <p>The last two blocks of the window asked four more questions with build Y: which rows count, whether the order in time of the rows counts, whether the softmax step must find its lines outside the first-level cache, and whether the slow offsets move with the other two arrays.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">mean above the range of the reference runs</span><span style="--c: [[BLUE]]">inside or below it</span></div>
    <div class="scroll">[[xg_chart]]</div>
    <figcaption>Build Y, cell G, 2 runs per setting and 3 for the reference (exploring). Gray band: the range of the three reference runs. The score array and the query copies lie at 2,304, except where a group says otherwise.</figcaption>
  </figure>
  <p class="take">The addresses of the rows decide, and not their order in time. The slow offsets are fixed ones. No single row carries the effect.</p>
  <ul>
    <li><b>A rotated order of the query heads changes nothing.</b> The array at 512 stays slow, and the array at 2,560 stays where it was. So it does not matter which row the softmax step writes first or last.</li>
    <li><b>Row 0 alone or row 15 alone at the slow place brings nothing.</b> The rows 12 to 15 bring little. With the halves above, most of the effect of the second half sits in the rows 8 to 11.</li>
    <li><b>Fetching the lines of the array before the softmax step halves the effect</b> and does not remove it. So cache misses of the softmax step on its rows are a part of the cause at most.</li>
    <li><b>The slow offsets do not move with the score array or the query copies.</b> With both at 3,072, the softmax array is still slow at 512 and fast at 1,280. What lies at fixed offsets inside a memory page are the K rows and the V data: the row of key token i starts 256 x (i modulo 16) bytes after a page boundary. So each row of the softmax array is tied to the K and V rows of one class of key tokens. Why that matters is not found.</li>
  </ul>
  <details><summary>The numbers of the settings</summary>[[xg_tab]]</details>
"""

SHIFT = r"""
  <p>Build K can move the score array by whole memory pages. The offset inside the page stays.</p>
  <figure>
    <div class="scroll">[[chart]]</div>
    <figcaption>Build K, cell G, one run per point (exploring). Gray band: the limit of 2.6 us of the pilot comparison.</figcaption>
  </figure>
  <p class="take">The difference is there for each of the [[n]] page shifts, between [[min]] and [[max]] us. So the offset inside the memory page is what counts.</p>
  <p>This speaks against a part of the CPU that is indexed by the page number of the score array. The size changes by about a third between the shifts. Single runs do not say how much of that is drift.</p>
  <details><summary>The numbers of the scan</summary>[[table]]</details>
"""

BLOCKS = r"""
  <p>Build N times the loop in blocks of 16 key tokens. One block reads one memory page of K rows.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">offset 512</span><span style="--c: [[BLUE]]">offset 2,304</span></div>
    <div class="scroll">[[chart]]</div>
    <figcaption>Build N without a switch, ready page visits of full pages, all four blocks together: share of the blocks by their duration.</figcaption>
  </figure>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">more blocks at offset 512</span><span style="--c: [[BLUE]]">fewer blocks at offset 512</span></div>
    <div class="scroll">[[chart2]]</div>
    <figcaption>The same blocks: the share at offset 512 minus the share at 2,304, per class of 256 ticks. The two histograms above differ by this little.</figcaption>
  </figure>
  <p class="take">The loss is made of single slow memory pages: at the slow offset about 2 points more of the blocks take about twice as long. All four blocks of a visit are alike.</p>
  <ul>
    <li><b>A slow block costs about 2,400 ticks more.</b> That is the size of 16 K rows that come by demand, one after the other, when no prefetch runs ahead.</li>
    <li><b>The first block of a visit is as much affected as the others.</b> So the cause is not tied to the start of a visit, and not to the change from one memory page to the next.</li>
    <li><b>A worker reads 12 to 17 such memory pages in its ready pass.</b> The worker that gets two or three slow ones finishes last.</li>
  </ul>
  <details open><summary>The blocks one by one</summary>[[table]]</details>
"""

PLACE = r"""
<section>
  <h2>6. The first visit of a call is faster, the later visits are slower</h2>
  <p>A worker makes its page visits in calls. One call works through one section of KV pages, one visit after the other. The timers of build H file the time of a visit by its place in the call.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">comparison with a slow side A</span><span style="--c: [[GRAY]]">control: the softmax array has one offset on both sides</span></div>
    <div class="scroll">[[place_chart]]</div>
    <figcaption>Ready page visits, cell G. One dot per comparison of 4 pairs: [[n_place]] comparisons with a slow side A and 2 controls. On side B a first visit takes about 25,000 ticks, a second or third one about 17,500, and a later one about 14,000.</figcaption>
  </figure>
  <p class="take">At a slow offset the first visit of a call is faster ([[pm_first]] ticks on average) and the second and the later visits are slower ([[pm_second]] and [[pm_later]] ticks). The third does not move ([[pm_third]]).</p>
  <ul>
    <li><b>The mean visit hides this pattern</b>, because the parts cancel. That is why the mean cost of the kernel changes by 1 % at most (section 2).</li>
    <li><b>By these means a call of two or three visits loses nothing, and each further visit adds a loss.</b> The delay of the last worker (section 3) is larger than these means give. It also needs the single slow blocks of section 4.</li>
    <li><b>The first visit of a call starts cold.</b> The later visits run faster at both offsets. Hypothesis: the K rows of the next visit lie behind the V data of the visit before in memory, and the CPU fetches a part of them ahead while the visit before still sums its V data. At a slow offset it does that less, which saves the first visit time and costs the following visits more. No run tested this.</li>
  </ul>
  <details><summary>The numbers by place</summary>[[place_tab]]</details>
  [[XPLACE]]
</section>
"""

XPLACE = r"""
  <p>Build Y times the phases of a visit by its place. The chart sets a slow setting against a fast one, for the softmax array in two pieces and for tron as it is.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">differs from zero by more than two standard errors</span><span style="--c: [[BLUE]]">does not</span></div>
    <div class="scroll">[[xp_chart]]</div>
    <figcaption>Build Y, cell G, ready page visits, 2 or 3 runs per setting (exploring). Line: one standard error to each side.</figcaption>
  </figure>
  <p class="take">The softmax step of the first visit gets shorter, and the loop of the visit after it gets longer by about the same amount.</p>
  <ul>
    <li><b>The gain sits in the softmax step with the V sum, and mostly in the first visit of a call.</b> That is the visit that reads its V data cold.</li>
    <li><b>The loss sits in the loop, from the second visit on.</b> The loop is the phase that reads the K rows.</li>
    <li><b>This fits a fetch ahead that crosses from one visit to the next</b> and that works less well at a slow offset. It is still a hypothesis: no run switched such a fetch on or off.</li>
  </ul>
  <details><summary>The numbers of the phases by place</summary>[[xp_tab]]</details>
"""

LLAMA = r"""
<section>
  <h2>7. llama-3.1-8b: the kernel is faster at the slow offset, and the layer is slower</h2>
  <p>Cell L ran two comparisons with build X: tron as it is at its slow and its fast offset, and the softmax array alone at these two offsets. The verdicts are in the table of section 1. The timers of the same runs:</p>
  [[llama_timers]]
  <p class="take">The layer is [[ll_one]] us slower at the slow offset, and [[ll_soft]] us slower when only the softmax array lies there. The mean page visit is [[ll_kernel_pct]] % faster. The whole loss is the wait for the last worker, which is [[ll_wait_x]] times as long.</p>
  <ul>
    <li><b>The loss follows the softmax array in this model too.</b> That array alone brings [[ll_share]] % of the loss of tron as it is.</li>
    <li><b>The softmax step is the phase that gets faster</b>, as for Muse Glimmer. The loop does not get slower on average.</li>
    <li><b>The by-place pattern of Muse Glimmer is not there.</b> A call has about 59 visits in this cell, and the visits are faster in every place.</li>
    <li><b>Not explained: why the workers end further apart when each of them is faster on average.</b> tron gives each worker a share of the job by its measured speed. Hypothesis: at the slow offset the time of a worker follows its share less well. No run tested this.</li>
    <li><b>Build X shows a smaller loss than build P</b> (54.6 us for the same offsets). The builds differ in the timers inside the kernel.</li>
  </ul>
</section>
"""

HYPOTHESES = r"""
<section>
  <h2>8. The hypotheses of the day</h2>
  <p>I wrote each hypothesis with its predictions in the record before the runs that tested it.</p>
  <div class="scroll"><table>
    <tr><th>Hypothesis</th><th>Test</th><th>Result</th></tr>
    <tr><td>The K rows arrive late at the slow offset (H1 of the plan)</td><td>Request for K rows only, and clock reads around the loop</td><td>Holds: the request removes the loss, and the loop is [[loop_min]] to [[loop_max]] % slower.</td></tr>
    <tr><td>The place of the score writes of the loop alone decides (H1a, H1b, H1c as worded)</td><td>Two arrays, the array of the loop at 512</td><td>Refuted: "same".</td></tr>
    <tr><td>The first V data waits for the score writes of the first head (H7)</td><td>Softmax step rotated, and a request for the first V data</td><td>Refuted by both.</td></tr>
    <tr><td>My timer "busy time per key token" is the cost of the kernel</td><td>Split of that timer</td><td>Wrong reading: it holds the join wait. Withdrawn at 19:08 UTC.</td></tr>
    <tr><td>The pending pass of one worker is late (W1)</td><td>Stage timers</td><td>Not supported: the pending pass is 1.5 % shorter.</td></tr>
    <tr><td>The card results or the new K/V rows are late (W2, W3)</td><td>Stage timers, and timers per layer</td><td>Not supported: 51 of 52 layers have no card pass, and the wait for new K/V rows is equal.</td></tr>
    <tr><td>One worker has much slower visits (X1)</td><td>Record of the last worker</td><td>Holds: +5,500 to +8,600 ticks in its ready pass.</td></tr>
    <tr><td>The shared section counter or its signal is slow (X2, X3)</td><td>Time of the decrement, and time of the completion</td><td>Refuted: about 80 ticks, and the completion itself is later.</td></tr>
    <tr><td>The slow visits belong to one address class, one user or the newest pages (Y1, Y2)</td><td>Classes of build K</td><td>Not supported: the loop is slower in every class.</td></tr>
    <tr><td>The loss is made of single memory pages of K rows that come without prefetch (Z1)</td><td>Block timers of build N</td><td>Holds: about 2 points more blocks of twice the usual duration.</td></tr>
    <tr><td>The first writes to new score lines, at the key tokens 16, 32 and 48, start it (Z2)</td><td>Request for the score lines, and block 0 against the others</td><td>Not supported: the request changes nothing, and block 0 is as slow.</td></tr>
    <tr><td>One read per row by the softmax step is enough, together with the writes of the loop</td><td>Build D: the softmax step writes an array of its own</td><td>No: the slow blocks are gone in that setting. This is by the block times. The verdict by the layer time is "open".</td></tr>
    <tr><td>The loss needs both the loop and the softmax step on one array ("one array for both roles", my reading of the afternoon)</td><td>Build D: only the array of the softmax step at 512</td><td>Too narrow: that array alone brings the slow blocks.</td></tr>
    <tr><td>What counts is where the access stream of the softmax step ends, or where it starts (S1)</td><td>Build C: extra reads after and before the array</td><td>Refuted: the slow blocks stay with the reads, and reads alone do not bring them.</td></tr>
    <tr><td>The effect needs a memory page boundary inside the array</td><td>Build O: the rows 0 to 7 alone at the slow place, inside one page</td><td>Refuted: they bring a third of the effect.</td></tr>
    <tr><td>Only the row of the first head and the row of the last head count, by their order in time (M)</td><td>Build Y: rotated order, row 0 alone, row 15 alone</td><td>Refuted: the rotated order changes nothing, and neither row alone brings anything.</td></tr>
    <tr><td>The softmax step must find its lines outside the first-level cache</td><td>Build Y: the lines are fetched before the softmax step</td><td>Partly: the fetch halves the effect and does not remove it.</td></tr>
    <tr><td>The slow range lies at fixed offsets, not at a distance from the score array and the query copies</td><td>Build Y: those two arrays moved from 2,304 to 3,072</td><td>[[xs_result]]</td></tr>
    <tr><td>The by-place pattern of Muse Glimmer holds for llama-3.1-8b</td><td>Build X in cell L</td><td>No: there every place of a call is faster at the slow offset.</td></tr>
  </table></div>
</section>
"""

TAIL = r"""
<section>
  <h2>What is open</h2>
  <ul>
    <li><b>The cause inside the CPU.</b> An explanation has to give these facts of Muse Glimmer:
      <ul>
        <li>The loss depends on the addresses of the rows of the softmax array inside their memory page: a high level at the offsets 0 to 640, a middle level at 2,176 to 3,328, a low level elsewhere. These offsets are fixed. They do not move with the score array or the query copies.</li>
        <li>The order in time of the rows has no role. The rows add up, and no single row carries the effect.</li>
        <li>Fetching the lines before the softmax step halves the effect. A copy that fills the array just before that step removes it (build Q).</li>
        <li>The softmax step of the first visit of a call gets shorter, and the loops of the next visits get longer. More single memory pages of K rows arrive without prefetch.</li>
        <li>A prefetch request for the K rows removes the loss.</li>
      </ul>
    </li>
    <li><b>llama-3.1-8b.</b> Why its workers end further apart when each is faster on average. Why its slow offsets (0 to 128, 1,280 to 1,536, 2,304 to 2,560) differ from those of Muse Glimmer.</li>
    <li><b>The second AMD machine of step 5 of the plan.</b></li>
    <li><b>Comparisons that are "open" by the rule</b> and have a right to 4 more pairs.</li>
  </ul>
</section>

<section>
  <h2>What this means for the fix</h2>
  <ul>
    <li><b>The request for K rows is still the candidate that does not depend on the place of any array.</b> It removed the loss in three builds for Muse Glimmer and cost nothing at the fast offset. For llama-3.1-8b it removed two thirds. It still needs the full checks on both CPUs and for both model shapes.</li>
    <li><b>Only the softmax role of the array counts.</b> A fix by placement has to place the rows that the softmax step writes. Where the loop writes its scores does not matter.</li>
    <li><b>Fetching the softmax rows early is not a remedy.</b> It halved the effect in the probe build and cost time at the fast offset.</li>
    <li><b>The loss is a waiting loss.</b> Every worker waits for the slowest one, so rare slow visits cost the whole layer. A check of the mean cost of the kernel does not see it: for llama-3.1-8b that mean even improves.</li>
  </ul>
</section>

<section>
  <h2>Limits</h2>
  <ul>
    <li>One machine, one run window of 14 hours.</li>
    <li>The verdicts of section 1 are the controlled results. The timers, the scans and the blocks of single runs (2 or 3 runs per setting) are exploring read-outs.</li>
    <li>The probe builds read the clock inside the kernel. The mean visit is slower there (+0.6 to +1.1 %) than in build Z, which reads it only around the visit (-0.3 %).</li>
    <li>Layer times of different probe builds are not compared with each other. Each comparison has both sides in one build. The loop of build X differs from the other builds by 9 instructions.</li>
    <li>The llama-3.1-8b queue counts as noisy by the rule: one reference run of nightly file y lay 7.1 us above the others, which is more than the limit of 5.3 us. The two llama-3.1-8b differences are 4 and 6 times that limit.</li>
  </ul>
</section>

<section>
  <h2>References</h2>
  <ul class="meta">
    <li>Record with every run, every design and every prediction: <code>exec/amd-mech-20261130/README.md</code>, state table and the sections "Where the time goes" to "Block XS".</li>
    <li>Results: <code>exec/results/amd-mech-20261130/andoria-b1a3/</code> (verdicts <code>*-G-*.txt</code> and <code>*-L-*.txt</code>, stage tables <code>*-stages.txt</code>, probe tables <code>*-probe.txt</code>, blocks <code>*-blocks.txt</code>, settings <code>*-settings.txt</code>, places <code>*-places.txt</code>, runs under <code>l2/</code>).</li>
    <li>Machine state before and after the window: <code>exec/results/amd-mech-20261130/andoria-b1a3-state-20261201-1145.txt</code> and <code>[[state_after]]</code>. Cache sizes: <code>andoria-b1a3-cache-facts-20261201.txt</code> in the same folder.</li>
    <li>Probe builds: local branches <code>jhan-attn-probe-p</code> to <code>jhan-attn-probe-y</code> of tron, never pushed. Build records, functional tests and listing checks: <code>exec/results/amd-mech-20261130/build/</code>.</li>
    <li>The page of step 1: <a href="https://claude.ai/artifact/FKxqFxVC5Z5tEpbrWyrUMh">desk model, stored samples and first runs of the test program</a>.</li>
  </ul>
</section>
"""

TEMPLATE = r"""<title>Root Cause Run Window 1</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
<style>
/* Layout: one reading column of 900 px, charts at full column width. One light theme. */
:root { --bg: #fbfcfd; --ink: #1b1f24; --muted: #5b6570; --rule: #dfe4ea; --panel: #ffffff; --note: #f3f6f9;
  --body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif; --display: "Space Grotesk", "Inter", system-ui, sans-serif; }
body { background: var(--bg); color: var(--ink); font-family: var(--body); font-size: 15px; line-height: 1.55; }
.wrap { max-width: 900px; margin: 0 auto; padding-block: 28px 56px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); display: flex; flex-direction: column; gap: 26px; }
h1 { font-family: var(--display); font-size: 28px; line-height: 1.2; margin: 0; text-wrap: balance; }
h2 { font-family: var(--display); font-size: 19px; margin: 0 0 8px; text-wrap: balance; }
section { display: flex; flex-direction: column; gap: 10px; }
p { margin: 0; max-width: 72ch; } ul { margin: 0; padding-left: 20px; max-width: 72ch; } li { margin: 3px 0; }
.meta { color: var(--muted); font-size: 13px; }
.short { background: var(--note); border-left: 4px solid [[BLUE]]; padding: 12px 16px; border-radius: 4px; gap: 4px; }
figure { margin: 0; background: var(--panel); border: 1px solid var(--rule); border-radius: 6px; padding: 14px; display: flex; flex-direction: column; gap: 8px; min-width: 0; }
figure svg { width: 100%; height: auto; display: block; font-family: var(--body); font-variant-numeric: tabular-nums; min-width: 640px; }
figcaption { color: var(--muted); font-size: 13px; }
.take { font-weight: 600; }
.legend { display: flex; gap: 18px; flex-wrap: wrap; font-size: 13px; }
.legend span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; background: var(--c); }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; width: 100%; }
th, td { text-align: left; padding: 5px 10px 5px 0; border-bottom: 1px solid var(--rule); vertical-align: top; }
th { font-weight: 600; }
td.num, th.num { text-align: right; }
details { border: 1px solid var(--rule); border-radius: 6px; padding: 8px 14px; background: var(--panel); }
details > section { margin-top: 14px; }
summary { cursor: pointer; font-weight: 600; }
#tip { position: fixed; pointer-events: none; background: var(--ink); color: #ffffff; font-size: 12px; padding: 6px 9px; border-radius: 4px; max-width: 300px; z-index: 5; }
.hit:hover { fill-opacity: 0.06; fill: #1b1f24; }
code { font-size: 12.5px; background: var(--note); padding: 1px 4px; border-radius: 3px; overflow-wrap: anywhere; }
</style>
<div class="wrap">
<header>
  <h1>Where the slow offset costs time: run window 1 on the nightly machine</h1>
  <p class="meta">Root-cause work for tron PR 5666, plan <code>muse-glimmer/status/PR5666-root-cause.md</code>. Runs from 2026-12-01 11:45 UTC to 2026-12-02 01:47 UTC on andoria-b1a3. Page made [[generated]] from the result files.</p>
</header>

<section class="short">
  <h2>Short version</h2>
  [[SHORT]]
</section>

<details>
  <summary>Words used here</summary>
  [[WORDS]]
</details>

<section>
  <h2>1. Every controlled comparison of the day</h2>
  <p>Each row sets a side A against a side B in one setting of a probe build. Side A is offset 512 and side B is offset 2,304, unless the row names other sides. The dot is the mean difference over the pairs, and the line is its 97.5 % interval.</p>
  <figure>
    <div class="legend"><span style="--c: [[ORANGE]]">verdict "differs"</span><span style="--c: [[BLUE]]">verdict "same"</span><span style="--c: [[GRAY]]">verdict "open"</span></div>
    <div class="scroll">[[forest]]</div>
    <figcaption>andoria-b1a3, cell G (Muse Glimmer 30B). [[n_cmp]] comparisons. Machine load before the runs: all CPUs at most [[busy]] % busy, no account logged in.</figcaption>
  </figure>
  [[READING]]
  <p><b>llama-3.1-8b (cell L)</b>, the same kind of comparison with its own offsets and its limit of 5.3 us:</p>
  [[llama]]
  <details><summary>The numbers of every comparison of cell G</summary><div class="scroll"><table>
    <tr><th>Group</th><th>Setting</th><th class=num>Side A, us</th><th class=num>Side B, us</th><th class=num>A - B, us</th><th class=num>97.5 % interval, us</th><th class=num>Pairs</th><th>Verdict</th><th class=num>Span of the reference runs x | y, us</th></tr>
    [[ctab]]
  </table></div></details>
</section>

[[TIME]]
[[LAST]]
[[INSIDE]]
[[SOFT]]
[[PLACE]]
[[LLAMA]]
[[HYPOTHESES]]

<details>
  <summary>Earlier evidence of the day: scans, stored samples, CPU counters, the test program</summary>
  [[earlier]]
</details>

[[TAIL]]
</div>
<div id="tip" hidden></div>
<script>
const tip = document.getElementById("tip");
document.querySelectorAll(".hit").forEach(function (el) {
  el.addEventListener("mousemove", function (ev) {
    tip.textContent = el.dataset.tip; tip.hidden = false;
    tip.style.left = Math.min(ev.clientX + 14, window.innerWidth - 310) + "px"; tip.style.top = (ev.clientY + 14) + "px";
  });
  el.addEventListener("mouseleave", function () { tip.hidden = true; });
});
</script>
"""

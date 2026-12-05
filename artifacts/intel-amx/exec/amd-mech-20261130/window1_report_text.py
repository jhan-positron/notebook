# amd-mech-20261130: the prose blocks of the result page of run window 1 (read by gen_window1_report.py).
# The blocks are HTML. A percent sign is written twice, because the generator fills the page with the % operator.
# State of the text: 2026-12-01, after the queues V1 to VA and before the counter runs.

SHORT = r"""
  <p>The slowdown shows on the machine of the nightly tests too: with the score array at the slow offset one attention layer takes 5.4 us longer (2.4 %%).</p>
  <p>A prefetch request for the key rows removes it, and a request for the value data does not. So at the slow offset the key rows reach the cache late.</p>
  <p>Why they are late is not found. The place of the score writes alone does not do it: the effect needs one array that the loop writes and the softmax step uses.</p>
"""

READING = r"""
  <p class="take">Decided today: the key rows are what arrives late, and the place of the score writes alone is not the reason.</p>
  <ul>
    <li><b>The effect is there.</b> Four builds show it when one array has both roles: +3.4 to +5.4 us at offset 512.</li>
    <li><b>A request for the K rows removes it.</b> With the request of build P the two offsets are the "same" (+0.53 us). Build V takes that request apart: the part for the K rows alone brings the difference down to +0.89 us, and the part for the first V data alone leaves +3.85 us. Both are still "open" by the rule.</li>
    <li><b>The request costs nothing at the fast offset</b> (+0.03 us, "same").</li>
    <li><b>The place of the score writes alone does not count.</b> In build Q the loop writes its scores to an array of its own. With that array at 512 the layer is not slower (-1.33 us, "same").</li>
    <li><b>The array of the softmax step alone does not count either</b> (+1.03 us, "same"). With both arrays at 512 about half of the effect is back (+2.25 us, "open").</li>
    <li><b>The order of the passes of the loop moves half of it</b> (+2.36 us with the passes rotated by 8, "open"). The order of the softmax step moves nothing (+4.04 us).</li>
  </ul>
"""

SECTION2 = r"""
<section>
  <h2>3. How the day narrowed the search</h2>
  <p>Each probe build changes one thing and keeps the dot-product loop as it is. A listing check and a unit test of the kernel passed for each build before it ran on the machine.</p>
  <div class="cols">
    <div class="card"><b>Build P: ask early</b>The loop asks for the K row that it reads 8 tokens later. The effect is gone. Near the end of a page that request also named the first V data, which build V takes apart.</div>
    <div class="card"><b>Build Q: two arrays</b>The loop writes its scores to an array of its own. A copy brings them to the array of the softmax step. Neither array alone at the slow offset brings the effect.</div>
    <div class="card"><b>Build T: one role back</b>A switch lets the loop write the softmax array again: the effect is back (+4.64 us). The fill before the loop on that array is not enough.</div>
    <div class="card"><b>Builds R and U: other order</b>The 16 passes of the loop in a rotated order: half of the effect moves. The softmax step in a rotated order: nothing moves.</div>
    <div class="card"><b>Build V: which request</b>Requests for K rows only, or for the first V data only. The K rows are the ones that count.</div>
  </div>
  <p><b>Hypotheses that the day refuted.</b> I wrote each one with its predictions in the record before the runs that tested it.</p>
  <ul>
    <li>H1a, H1b and H1c of the plan as they were worded: all three speak of the score writes of the loop at a place. Build Q has those writes at the slow place and is not slower.</li>
    <li>H7, my hypothesis of the afternoon: the first V data waits for the score writes of the first query head. It predicted that the rotated softmax step moves the slow offset, and that a request for the first V data removes the effect. Both failed.</li>
    <li>A hypothesis with two parts that I built on H7: three of its three predictions failed.</li>
  </ul>
  <p><b>What holds:</b> H1 of the plan in a sharper form. At the slow offset the K rows arrive late, and a request for them removes the loss.</p>
</section>
"""

TAIL = r"""
<section>
  <h2>What is open</h2>
  <ul>
    <li>The link from the place of the score array to the late K rows. The facts that a link must give: one array for both roles, half of the effect follows the pass order of the loop, and the fill, the softmax order and the V data have no role.</li>
    <li>The three slow ranges of llama-3.1-8b. The comparisons of step 5 for that model have not run yet.</li>
    <li>Eight comparisons are "open" by the rule. Each has a right to 4 more pairs.</li>
  </ul>
</section>

<section>
  <h2>Limits</h2>
  <ul>
    <li>One machine, one day. The second AMD machine of step 5 has not run.</li>
    <li>The limit of 2.6 us comes from the fix work on another machine. Several effects of today lie near it, so the rule calls them "open".</li>
    <li>Layer times of different probe builds are not compared with each other. Each comparison has both sides in one build.</li>
    <li>The scans and the sample table are exploring.</li>
  </ul>
</section>

<section>
  <h2>References</h2>
  <ul class="meta">
    <li>Record with every run and every prediction: <code>exec/amd-mech-20261130/README.md</code>, state table and the sections "Build Q" to "Build V".</li>
    <li>Results: <code>exec/results/amd-mech-20261130/andoria-b1a3/</code> (comparisons <code>*-G-*.txt</code>, runs under <code>l2/</code>). Machine state before the window: <code>exec/results/amd-mech-20261130/andoria-b1a3-state-20261201-1145.txt</code>.</li>
    <li>Probe builds: local branches <code>jhan-attn-probe-p</code> to <code>jhan-attn-probe-v</code> of tron, never pushed. Build records, unit tests and listing checks: <code>exec/results/amd-mech-20261130/build/</code>.</li>
    <li>The page of step 1: <a href="https://claude.ai/artifact/FKxqFxVC5Z5tEpbrWyrUMh">desk model, stored samples and first runs of the test program</a>.</li>
  </ul>
</section>
"""

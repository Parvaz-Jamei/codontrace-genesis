
Post-run analysis, stages 6 and 7 (run chain, `tests/test_jr5_v2_chain.py`, fake stages and a local bare remote):
- With a locked checkout and its anchor the four fake stages ran once each, in the section 8 order, on 40, 30, 80
  and 60 seeds (the whole v2 blocks), with a marker, a results copy and log lines for each; the log opened with the
  lock check and closed with chain completion.
- A failed horizon gate stopped the chain: E1 and main were never called, and a restart called no stage and stopped
  at the same gate, so a failed gate cannot be retried by restarting.
- A crash inside E1 kept the first two markers; the restart ran only E1 and main, so a resume repeats no finished
  stage. An output edited after its marker made the restart refuse.
- With no anchor, or with an anchor but an unlocked constants file, the chain refused before any stage and wrote no
  marker. With the E1 marker removed and E1 refusing, main was not reached; stages given out of order were refused.
- With the default stages (realised-w replaced by a passing fake) the chain stopped at the horizon stage, which has no
  reviewed v2 runner yet, and wrote no marker for horizon, E1 or main. Worker counts 0, 8 and a bool were refused.
- The command has no seed option and refused (exit 2, nothing written) from a checkout that is not a reviewed main
  commit holding a v2 lock.

# JR5 realised-w pilot: blinded run status

This folder holds only the blind outputs of the JR5 realised-w pilot
(PREREG section 7, seeds 13201-13240). The gate decision, the per-seed
estimates, the per-generation series and the runner's own logs are withheld
until the ruling on extinction before T is made. They are committed to here
by SHA-256 only, so they cannot change before they are released.

## Run

- Engine head: `d5c1a3a626549c0a9f131849a26f1e439c78f5e2` (clean worktree)
- Locked plan: `577bd4ac643c02da6ab53976afbdbc216cacce95b5c68ba2a348c24cd226c382`
- Constants: `e27d3d9eae739097b6fa712ba6ae4f12f568c3479197c67db27bef7439fab026`
- Population design: `jr5_e1_population_design:bd493d5bf37018c08613cfa843c1cc76f2755327266c4c869e558acb87059ae0`
- Seeds: 13201-13240 (40 populations), host N 200, horizon 5
- Workers: 1 (serial runner)
- Started 2026-11-28 22:34:24 UTC+3, finished 22:38:05 UTC+3 (03:41)
- Runner exit code: 0

## Blinded counters

- Seeds completed: 40/40
- Failures: 0 (no crash, no non-finite value, no stall, no invariant break)
- Invariant checks reported on every generation: finite, census_positive,
  asexual_within_census, census_within_soft_k, counts_sum_to_census,
  genome_length_conserved, ledger_residual, outcross_fee_zero,
  parents_removed, newborns_kept, no_capacity_refusal,
  census_is_thinned_offspring, generation_step, births_present,
  fixation_absorbing, loss_absorbing, founder_share
- Gate decision written by the runner: yes (withheld)

## Files

- `run.json`: run configuration (design, seeds, versions)
- `manifest.json`: runner manifest, with the SHA-256 of every output file
- `launcher-progress.log`: live launcher log (counters and invariant names only)

## Withheld outputs (SHA-256 commitments)

```
101ba7d4d7e4db1255ca817de410673993e61def007de8fa4fa6dfcb7851c9a5  result.json
02023a25078ab2475d62169b2bf1a2a6c3465908ce736a25a292b83b304f1b65  populations.csv
7d43a72c75dea729258168ca2678c3fb3d869486d167ffb147a7b563f870014e  runner-progress.log
86653f621860c73cc67be9e753aea96a7ede67a027b44562c734dfb724dfe4ac  runner-stdio.log
1aa6d7ae7083e6dc148e47e931ebeca236c787da1fb7dbaf15f9d0016c9b23be  seeds/seed-13201.jsonl
afdb07a92527d3d05e4c47f38ae7abdb4ecf87f6d846d6bcd313b92c79304272  seeds/seed-13202.jsonl
ccf5e2830652f3fbe5e940a058cc57cf0f164f563e554737f40e24b00c0d4fbf  seeds/seed-13203.jsonl
f4d6fadb72864ebd0230479942be40e01490da3c86c6485b0b6606dadefd7e5b  seeds/seed-13204.jsonl
6a4ee76183daa2ce0c3c228c4d48826fbbc8bb68e1fa53d1a937e0e07a8c1ba3  seeds/seed-13205.jsonl
a3e7b4f36d8a52e42a2c810eb918b13116931e95c35b7966bb50bf4da2987435  seeds/seed-13206.jsonl
2f4bef61211e74a528269549ed805a58f1f6e014ea22adcc20c22225c57b05d5  seeds/seed-13207.jsonl
d9e9b4cd343938d7f472aa92a95473f10f9b2f58cab81c27ebd8a590c3462c03  seeds/seed-13208.jsonl
6dec5a088dea48f342b13daf3ecd66540f2bb545d2ea1f959724b047ae7f70cc  seeds/seed-13209.jsonl
69ed46986fd27a59d254ff48479beb751677649fbc56406595c1bfcffbb8075d  seeds/seed-13210.jsonl
9845287fbd3d6cc9bf4321dc45c8335f28fcefe60541516fbca7ab9e2fdc2e66  seeds/seed-13211.jsonl
5cfe12b956d473a58baf8945dc2126e4f112a2e29acc56d82bda45414f236bc1  seeds/seed-13212.jsonl
a910eb442ebc48ad4a4685e7fff7d2e2da9b05fb10f5f5e17b8d7121a8890264  seeds/seed-13213.jsonl
73a72c794d2a52894ef6b107649bea620c116fb70441793099107d13d2fb3b00  seeds/seed-13214.jsonl
3689a3a2ceba3362a840749c2569f9199e864e533422fd5d0cdce1b5e150d19a  seeds/seed-13215.jsonl
2aefb257269e7b731ef3b993eabcefb160dd2ed9942f0555d7dd584af99b65be  seeds/seed-13216.jsonl
0fd03a84a2669f6e2de4248ae30781dcd578c05653c123e48f7860482139c68b  seeds/seed-13217.jsonl
e09f68de72a2c724f06686fe5b1ac69c49140c62219b66aaed12788d216db17f  seeds/seed-13218.jsonl
2fe9771ee4055a25c6ebf70671cd7117195860196f4b5ac2422c5208c767247b  seeds/seed-13219.jsonl
1eee1c6edb5e260fe9d4d0758a2d8d7c0e8e2851d45e95d172085dbc5aba3cc6  seeds/seed-13220.jsonl
9c246493c2f090a6d18eed7f2545db550f3d29fd74a4b71d1ec8e3ff9d3cb576  seeds/seed-13221.jsonl
146f20befc1dff7314c80edb99bd5f74c27b9abdc69359b5fd0b43705ca1f067  seeds/seed-13222.jsonl
4b9e6fc250a53ffcb145f353f00969b96238ca7a763972f6598cb24e5a200750  seeds/seed-13223.jsonl
67e6974b8fbc3e604fd1532188db4d9b1bb09456a8877944d5fb1c754b115156  seeds/seed-13224.jsonl
d9eac0e4851643132bb40fde443c6cc7a4083d643664cb7432ceb7a81f176587  seeds/seed-13225.jsonl
23a97f69148035a9176ab768c7b3242129cd1b06637841010ddaa510baabb70b  seeds/seed-13226.jsonl
4cd74523236023f87434cee55a6abece38d2650f7a402f3de6efa2ea74f3e144  seeds/seed-13227.jsonl
1750470b9480127e972881ff3cd175d1f044481ee1e1e53e25aea091e04edefc  seeds/seed-13228.jsonl
a2c8c58d4569131e19f8f809c4437e33720a0c2723c5574c3ab2be3759163c1e  seeds/seed-13229.jsonl
d9808242f11fddf6a86626ae8aa3f68fac09375d5f012e0d643a21f9bbf412a3  seeds/seed-13230.jsonl
5f4076b9578c90f96d417d1d6390949fd732aadc552c15e6c7ff517ac4722b37  seeds/seed-13231.jsonl
82a378f4bdb7c39cb1422b463a593f75e2fe7e5fcbbe1446caa40b66b75214c4  seeds/seed-13232.jsonl
ab5e65881089e74838a08fbf061d4493678ba07dd193093250c81dbe60a3189a  seeds/seed-13233.jsonl
3357007b5c0a6303d5495a54f486bae7d7e7a5d7f279f040017087caecc393d9  seeds/seed-13234.jsonl
ba0efecdca64ea0f3c72bc3aadfbf0bdbea12a5a2f438751a1f9bd16bbf7fd31  seeds/seed-13235.jsonl
e3a5e866b339a45c721e22f03940d8221af704df6de55b18c381269202a1a621  seeds/seed-13236.jsonl
ff601fa87417ddc8c80c0e001a71aa81f2b65f90f20b76bf7abe96074a0ce2f1  seeds/seed-13237.jsonl
513ef36c18ee337b14b1d65edf3d02bb7a99a43e96e067a8386cf2d9c3c9bbe4  seeds/seed-13238.jsonl
648d2ec6a01429ff11f35694d9b4021bffebb7146fe3ca7bf91a38048feb36e2  seeds/seed-13239.jsonl
8f1a2e303ea50afeeed1f35d5d44d5661880d16b45fef45bb8386f3f9881c4b6  seeds/seed-13240.jsonl
```

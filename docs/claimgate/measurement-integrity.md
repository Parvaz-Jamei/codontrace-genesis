# Evidence checks after b35

This change affects new HE02/HE03 measurements and the interpretation of legacy
bundles. Historical artifacts and preregistration files remain unchanged.
Before confirmatory runs, version and register the revised protocol. Do not
pool v1 and v2 measurements or tag a revised distribution as b35 again.

## Scientific contract

* HE03 v2 counts each classified trace event once, including attempts. It
  does not measure completed work unless the trace itself encodes completion.
  A cost record describes the transition between actions. Adding or removing
  those records must leave the agent-by-task matrix unchanged. Switch counts
  are computed per identity across tick boundaries. Under enabled accounting
  the event-derived count and cost records must agree. A discrepancy invalidates
  the assay. A common task sequence across conditions is not a positive
  specialization result.
* Terminal means use the last generation's records. The secondary isolation
  probe retests the genomes present in the last population, without carrying
  over their learned state. Missing group/solo pairs yield an unavailable
  diagnostic. This is not a controlled estimate of group causation.
* HE02 v2 never assigns a fitness value to receiver ATP. Missing receiver
  data are flagged. Missing signal data have no MI estimate. A failed
  computation raises rather than becoming zero. The information-control
  contrast is required by the live decision rule, as in the v1b rescorer.
  Undefined legacy HE02 contrasts are recomputed from that campaign's rows.
* HE adapters verify ordered seed and arm labels when present. Legacy
  anonymous rows remain positional. Equal outcomes alone do not diagnose
  a failed intervention. The historical HE01 v2 adjudication is retained.
* For supported paired differences, the auditor checks row coverage, the sign
  of mean A minus B and the direction of intervals excluding zero. For
  paired_sign_flip_bca it also checks signed Cohen dz against mean paired
  difference divided by sample SD. A raw difference interval is not a dz
  interval. This does not independently reconstruct every p-value, interval,
  arbitrary user-defined statistic or missing-data process. A verified JR5
  projection uses its matched per-arm blocks, not the union of all study seeds.
* The previous maintenance patch is included. Reservation owner and amount
  continuity apply to the live ATP ledger. Manually prefunded initial balances
  still require a trusted first owner declaration. Backward migration of
  old checkpoints without that ownership history is not assured.

## Methodological basis

- [Gorelick et al. (2004), normalized mutual entropy](https://pubmed.ncbi.nlm.nih.gov/15540157/)
- [Lakens (2013), paired effect sizes](https://doi.org/10.3389/fpsyg.2013.00863)
- [NIST, metamorphic testing for simulation validation](https://www.nist.gov/publications/metamorphic-testing-hybrid-simulation-validation)
- [Lowe et al. (2019), measuring emergent communication](https://arxiv.org/abs/1903.05168)

The invariants and caps here are software policy, not thresholds established
by those references. See tests/test_critical_evidence.py and
tests/test_post_b35_review.py for the regression cases.

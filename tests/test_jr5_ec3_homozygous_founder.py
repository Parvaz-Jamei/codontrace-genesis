"""JR5 EC-3: founder homologs must carry identical coding prefixes (locked text, pending owner decision).

Locked text, docs/prereg/jr5/notes/NOTE.md:325 (EC-3): "Boot assertion: in every
JR5 arm, founder homologs have identical coding prefixes." The same note, :290
(M1): "The fix must cap reproduction events at 1 per lifetime and assert that
founder coding prefixes are homozygous (see EC-3)."

The implemented boot check (jr5_realised_w_pilot.py:948-969,
check_founder_coding_prefixes) only requires the prefix pair to be the same
ACROSS founders and states that "within a founder the two homologs may still
differ". The literal EC-3 check below fails on main and is marked
xfail(strict=True): the v1 founder stays heterozygous (v1 is the historical
record, and its E1 is an instrument failure). PREREG v2 sets the homozygous
founder 111 111 000 000 000 by an opt-in design field; the same check passes for
it in tests/test_jr5_v2_code.py (test_v2_design_boots_homozygous_founders_that_meet_ec3). The other tests pin the token layout facts the proposal
(docs/prereg/jr5/proposals/EC3_HOMOZYGOUS_FOUNDER.md) rests on. Genome
construction only: no engine step, no registered or sealed seed.
"""

from __future__ import annotations

import pytest

from codontrace.campaigns import jr5_realised_w_pilot as P
from codontrace.genesis.birth import fuse_gametes, split_diploid_homologs
from codontrace.genesis.closed_loop_hp_arm01 import FOUNDER_PROGRAM
from codontrace.genesis.organism import GenesisOrganism
from tests.test_jr5_realised_w_pilot import no_engine_boot_on_registered_seeds, spec  # noqa: F401

WIDTH = 3
EXECUTED_TOKENS = 2  # ticks_per_generation = 2 (closed_loop_hp_arm01.py:769), cursor starts at 0 (organism.py:185)
OUTCROSS_TAIL = "001" + "000000"  # mating locus (outcross) + one recognition window, as _tape builds it
PROPOSED_PROGRAM = "111111000000000"
EC3_PENDING = (
    "EC-3 (docs/prereg/jr5/notes/NOTE.md:325) is not met by the v1 founder: heterozygous 101/111 at codon "
    "pair 0. v1 E1 is recorded as an instrument failure; the v2 founder meets EC-3 (tests/test_jr5_v2_code.py)."
)


def homolog_prefixes(bits: str, prefix_bits: int, width: int = WIDTH) -> tuple[str, str]:
    """The coding prefix as carried by each homolog: the first floor(P/2) codons of the even and the odd
    homolog, P = prefix_bits / width, i.e. every codon pair that lies wholly inside the coding prefix."""

    pairs = (prefix_bits // width) // 2
    even, odd = split_diploid_homologs(bits, width)
    return even[: pairs * width], odd[: pairs * width]


def ec3_violations(founders: list[str], prefix_bits: int) -> list[str]:
    out = []
    for index, bits in enumerate(founders):
        even, odd = homolog_prefixes(bits, prefix_bits)
        if even != odd:
            out.append(f"founder {index}: even-homolog prefix {even} != odd-homolog prefix {odd}")
    return out


def tokens(bits: str) -> list[str]:
    organism = GenesisOrganism.from_bits("probe", bits, initial_runtime_atp=48.0)
    return [str(t.action).rsplit(".", 1)[-1] for t in organism.compiled_brain.tokens]


@pytest.mark.xfail(strict=True, reason=EC3_PENDING)
def test_every_founder_has_identical_coding_prefixes_on_both_homologs(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: EC-3, docs/prereg/jr5/notes/NOTE.md:325, read literally: for every founder of the pinned
    pilot design, the even and the odd homolog carry the same coding prefix. The coding prefix is
    FOUNDER_PROGRAM (15 bits = 5 codons, the prefix check_founder_coding_prefixes uses), so the two codon
    pairs (0, 1) and (2, 3) must match. On main they are 101/111 and 000/100, so every one of the 50
    founders fails and the expected violation count is 50; EC-3 requires 0."""

    design = P.PILOT_POPULATION_DESIGN
    assert design is not None
    arm = P.build_population(spec, design, 20101, 50)
    founders = [str(o.genome.to_compact()) for o in arm.runner.population.organisms]
    assert len(founders) == 50
    violations = ec3_violations(founders, len(FOUNDER_PROGRAM))
    assert violations == [], f"{len(violations)} of {len(founders)} founders break EC-3; first: {violations[0]}"


def test_main_founder_executes_eat_then_copy_from_two_different_homologs() -> None:
    """Basis: the tape is FOUNDER_PROGRAM + locus + window (closed_loop_hp_arm01.py:540-545); codons
    101 = EAT_LUMEN and 111 = COPY_SELF (codon.py:258, :260). Only tokens 0 and 1 run in a 2-token life,
    and they are codon pair 0: 101 on the even homolog, 111 on the odd one."""

    bits = FOUNDER_PROGRAM + OUTCROSS_TAIL
    assert tokens(bits)[:EXECUTED_TOKENS] == ["EAT_LUMEN", "COPY_SELF"]
    even, odd = homolog_prefixes(bits, len(FOUNDER_PROGRAM))
    assert (even[:WIDTH], odd[:WIDTH]) == ("101", "111")


def test_interleaving_the_program_into_itself_moves_copy_out_of_the_executed_tokens() -> None:
    """Basis: fuse_gametes puts one gamete on even and one on odd codons (birth.py:1695-1720). Using the
    whole program as both gametes doubles every codon: 101 101 111 111 000 000 ..., so tokens 0-1 are
    EAT_LUMEN, EAT_LUMEN and COPY_SELF sits at tokens 2-3, which a 2-token life never reaches. The
    tape also grows from 15 to 30 program bits, moving the locus and window offsets."""

    doubled = fuse_gametes(FOUNDER_PROGRAM, FOUNDER_PROGRAM, WIDTH, parent_codon_count=10)
    assert len(doubled) == 2 * len(FOUNDER_PROGRAM)
    t = tokens(doubled + OUTCROSS_TAIL)
    assert t[:EXECUTED_TOKENS] == ["EAT_LUMEN", "EAT_LUMEN"]
    assert t.index("COPY_SELF") == 2


def test_proposed_homozygous_program_meets_ec3_and_keeps_copy_in_the_executed_tokens() -> None:
    """Basis: codon pair 0 is tokens 0-1; it must hold one allele twice (EC-3) and contain COPY_SELF
    (the only reproduction action), so the pair is forced to 111/111. Pair (2, 3) is never executed;
    it keeps the WAIT allele (000) the founder already carries at codon 2, and codon 4 keeps 000. The
    program stays 15 bits, so the locus and window offsets do not move."""

    bits = PROPOSED_PROGRAM + OUTCROSS_TAIL
    assert len(PROPOSED_PROGRAM) == len(FOUNDER_PROGRAM)
    assert ec3_violations([bits], len(PROPOSED_PROGRAM)) == []
    assert tokens(bits)[:EXECUTED_TOKENS] == ["COPY_SELF", "COPY_SELF"]
    a, b = split_diploid_homologs(bits, WIDTH)
    child = fuse_gametes(a, b, WIDTH, parent_codon_count=len(bits) // WIDTH)
    assert child == bits
    for own in (a, b):
        for mate in (a, b):
            child = fuse_gametes(own, mate, WIDTH, parent_codon_count=len(bits) // WIDTH)
            assert tokens(child)[:EXECUTED_TOKENS] == ["COPY_SELF", "COPY_SELF"]

"""Replay digest policy registry for public digest-bearing dataclasses.

This module is intentionally conservative. A dataclass that exposes a
``digest`` or ``*_digest`` field is not automatically scientific evidence.
It must either be listed as replay-critical with strict construction-time
validation, or explicitly listed as a non-replay-critical reference/summary
object that cannot by itself grant scientific claims.
"""

from __future__ import annotations

import ast
import hashlib
import pkgutil
from dataclasses import dataclass
from importlib import import_module, invalidate_caches
from inspect import isclass
from pathlib import Path
from typing import Any

from codontrace.errors import ConfigurationError


@dataclass(frozen=True)
class ReplayDigestClassPolicy:
    """Policy for one public dataclass with digest-like fields."""

    class_path: str
    digest_fields: tuple[str, ...]
    replay_role: str
    evidence_role: str
    validation_mode: str
    rationale: str

    @property
    def replay_critical(self) -> bool:
        return self.replay_role == "replay_critical"


STRICT_REPLAY_CRITICAL_DIGEST_CLASSES: tuple[str, ...] = (
    "codontrace.genesis.adf_runtime.MacroPruningDecision",
    "codontrace.genesis.adf_runtime.MacroUtilityRecord",
    "codontrace.genesis.adf_runtime.ADFUsefulnessControlReport",
    "codontrace.genesis.causal_validation.InterventionResult",
    "codontrace.genesis.causal_validation.PredictiveProbeResult",
    "codontrace.genesis.claim_gate.ClaimDecision",
    "codontrace.genesis.claim_gate.ClaimGatePolicy",
    "codontrace.genesis.discovery_witness.DiscoveryWitness",
    "codontrace.genesis.event_graph.EventGraphEdge",
    "codontrace.genesis.final_release_manifest.FinalReleaseManifest",
    "codontrace.genesis.innovation_protection.InnovationRecord",
    "codontrace.genesis.qd_search.QDCandidate",
    "codontrace.genesis.qd_search.QDSchedulerState",
    "codontrace.genesis.quality_diversity.QDArchivePolicy",
    "codontrace.genesis.quality_diversity.QDArchiveRejectedCandidate",
    "codontrace.genesis.quality_diversity.QDElite",
    "codontrace.genesis.scientific_evidence.ScientificEvidencePack",
    "codontrace.genesis.statistical_protocol.OEEMetricsReport",
    "codontrace.genesis.multi_generation.MultiGenerationEvidencePack",
    "codontrace.genesis.tokyo_type1.TokyoType1MeasurementProtocol",
    "codontrace.genesis.tokyo_type1.TokyoType1MeasurementCampaign",
    "codontrace.genesis.empirical_systematics.EmpiricalSystematicsShadowRun",
    "codontrace.genesis.logic9.Logic9ReactionPack",
    "codontrace.genesis.learning_payoff.LearningCausalPayoffPack",
    "codontrace.genesis.collective_deme.CollectiveDemePayoffPack",
    "codontrace.genesis.collective_deme.CollectiveDemePayoffCampaign",
    "codontrace.genesis.benchmark_suite.ChannonAvidaModesShadowSuite",
    "codontrace.genesis.phase_e.AvidaParityProtocolSpec",
    "codontrace.genesis.phase_e.PhaseEEvidencePack",
    "codontrace.genesis.phase_e.PhenotypeTranscriptomeEvidence",
    "codontrace.genesis.phase_e.PlasticityProtocolSpec",
    "codontrace.genesis.materials.MaterialsEvidencePack",
    "codontrace.genesis.structural_mutation.GenomeProgram",
    "codontrace.genesis.structural_mutation.StructuralMutationRecord",
    "codontrace.genesis.translation_profile.SemanticProxyReport",
    "codontrace.genesis.translation_profile.TranslationProfile",
    "codontrace.genesis.translation_profile.TranslationUpdateRecord",
)

NON_REPLAY_CRITICAL_DIGEST_CLASSES: tuple[str, ...] = (
    "codontrace.genesis.adf.ADFDetectionResult",
    "codontrace.genesis.adf_runtime.ADFCostBenefitReport",
    "codontrace.genesis.adf_runtime.ADFNullControlReport",
    "codontrace.genesis.adf_runtime.ADFPermutationControlReport",
    "codontrace.genesis.artifacts.ReplayBundle",
    "codontrace.genesis.benchmark_suite.BenchmarkComparisonReport",
    "codontrace.genesis.birth.GenomeGrammarPatch",
    "codontrace.genesis.birth.MaterialSemanticsPatch",
    "codontrace.genesis.birth.PhysicsPatch",
    "codontrace.genesis.campaign.CrossPartnerEvaluationResult",
    "codontrace.genesis.capsule.CapsuleAdoptionResult",
    "codontrace.genesis.capsule.CapsuleReadResult",
    "codontrace.genesis.capsule.CapsuleTransferConfig",
    "codontrace.genesis.capsule.CapsuleTransferResult",
    "codontrace.genesis.capsule_validation.PacketDelayedOutcomeRecord",
    "codontrace.genesis.causal_graph.CausalGraphUpdateResult",
    "codontrace.genesis.causal_runtime.CausalUpdateResult",
    "codontrace.genesis.closed_loop_p1.ClosedLoopP1Session",
    "codontrace.genesis.closed_loop_p2.ClosedLoopP2Session",
    "codontrace.genesis.closed_loop_p3.ClosedLoopP3Session",
    "codontrace.genesis.closed_loop_p4.DualArmResult",
    "codontrace.genesis.closed_loop_p5.ClosedLoopP5Session",
    "codontrace.genesis.collective_intelligence.CollectiveEvidenceReport",
    "codontrace.genesis.collective_intelligence.JointTaskProgressReport",
    "codontrace.genesis.collective_intelligence.PartnerHeldoutReport",
    "codontrace.genesis.collective_intelligence.RoleComplementarityReport",
    "codontrace.genesis.contribution_ledger.MultiAgentContributionLedger",
    "codontrace.genesis.contribution_ledger.MultiAgentCreditLedger",
    "codontrace.genesis.curriculum.CurriculumStepRecord",
    "codontrace.genesis.diagnostics.DigestInstabilityReason",
    "codontrace.genesis.diagnostics.PostCapsuleBehaviorRecord",
    "codontrace.genesis.evidence_bundle.EvidenceBundleValidationResult",
    "codontrace.genesis.evidence_lineage.EvidenceLineageNode",
    "codontrace.genesis.evidence_lineage.ReproducibilitySummary",
    "codontrace.genesis.evidence_registry.EvidenceRegistryEntry",
    "codontrace.genesis.evidence_validation.EvidenceArtifactRegistry",
    "codontrace.genesis.evidence_validation.EvidenceValidationContext",
    "codontrace.genesis.final_release_manifest.FinalClaimValidationResult",
    "codontrace.genesis.final_release_manifest.FinalExamplesMatrix",
    "codontrace.genesis.final_release_manifest.FinalExamplesMatrixSummary",
    "codontrace.genesis.final_release_manifest.FinalGateSummary",
    "codontrace.genesis.final_release_manifest.FinalNonClaimStatement",
    "codontrace.genesis.frames.EngineFrame",
    "codontrace.genesis.host_parasite_contingency.ContingencyCampaignResult",
    "codontrace.genesis.host_parasite_genome_zaman.GenomeZamanArmResult",
    "codontrace.genesis.intervention.CounterfactualReplayIntervention",
    "codontrace.genesis.memory.DelayedRewardTrace",
    "codontrace.genesis.memory.MemoryAppendAudit",
    "codontrace.genesis.memory.MemoryUseEvidence",
    "codontrace.genesis.memory.MemoryWriteResult",
    "codontrace.genesis.multiseed.MultiSeedRunResult",
    "codontrace.genesis.multiseed.SeedRunResult",
    "codontrace.genesis.open_endedness.OEEArtifactSequence",
    "codontrace.genesis.open_endedness.OpenEndednessMetrics",
    "codontrace.genesis.phase_b_scientific_maturity.AblationMatrixArtifact",
    "codontrace.genesis.phase_b_scientific_maturity.AblationPlan",
    "codontrace.genesis.phase_b_scientific_maturity.AblationResult",
    "codontrace.genesis.phase_b_scientific_maturity.ActionPluginSpec",
    "codontrace.genesis.phase_b_scientific_maturity.BenchmarkLeaderboardArtifact",
    "codontrace.genesis.phase_b_scientific_maturity.ChallengeNoveltyReport",
    "codontrace.genesis.phase_b_scientific_maturity.CheckpointResumeAudit",
    "codontrace.genesis.phase_b_scientific_maturity.ClaimDowngradeReport",
    "codontrace.genesis.phase_b_scientific_maturity.ConfidenceIntervalReport",
    "codontrace.genesis.phase_b_scientific_maturity.CurriculumStepRecord",
    "codontrace.genesis.phase_b_scientific_maturity.D0BaselineReport",
    "codontrace.genesis.phase_b_scientific_maturity.DiscoveryCandidate",
    "codontrace.genesis.phase_b_scientific_maturity.DiscoveryClaimEligibilityResult",
    "codontrace.genesis.phase_b_scientific_maturity.DiscoveryPersistenceReport",
    "codontrace.genesis.phase_b_scientific_maturity.DiscoveryWitness",
    "codontrace.genesis.phase_b_scientific_maturity.DistanceToD0Result",
    "codontrace.genesis.phase_b_scientific_maturity.EffectSizeReport",
    "codontrace.genesis.phase_b_scientific_maturity.EnvironmentAgentTransferRecord",
    "codontrace.genesis.phase_b_scientific_maturity.EnvironmentLineageRecord",
    "codontrace.genesis.phase_b_scientific_maturity.EnvironmentMutationSpec",
    "codontrace.genesis.phase_b_scientific_maturity.EvidenceLineageDAG",
    "codontrace.genesis.phase_b_scientific_maturity.FinalClaimManifest",
    "codontrace.genesis.phase_b_scientific_maturity.FitnessPluginSpec",
    "codontrace.genesis.phase_b_scientific_maturity.GeneralizationMatrix",
    "codontrace.genesis.phase_b_scientific_maturity.HeldoutEvaluationSpec",
    "codontrace.genesis.phase_b_scientific_maturity.HeldoutLeakageAudit",
    "codontrace.genesis.phase_b_scientific_maturity.InterventionComparisonReport",
    "codontrace.genesis.phase_b_scientific_maturity.InterventionResult",
    "codontrace.genesis.phase_b_scientific_maturity.LearnabilityReport",
    "codontrace.genesis.phase_b_scientific_maturity.LineageSnapshot",
    "codontrace.genesis.phase_b_scientific_maturity.LongHorizonRunManifest",
    "codontrace.genesis.phase_b_scientific_maturity.MultipleComparisonAudit",
    "codontrace.genesis.phase_b_scientific_maturity.MutationPluginSpec",
    "codontrace.genesis.phase_b_scientific_maturity.NegativeResultReport",
    "codontrace.genesis.phase_b_scientific_maturity.NoveltyTrajectory",
    "codontrace.genesis.phase_b_scientific_maturity.OEECandidateMetrics",
    "codontrace.genesis.phase_b_scientific_maturity.PairedSeedComparison",
    "codontrace.genesis.phase_b_scientific_maturity.PartnerGroupSpec",
    "codontrace.genesis.phase_b_scientific_maturity.PersistenceReport",
    "codontrace.genesis.phase_b_scientific_maturity.Phase3ScientificSummary",
    "codontrace.genesis.phase_b_scientific_maturity.PluginManifest",
    "codontrace.genesis.phase_b_scientific_maturity.PluginSpec",
    "codontrace.genesis.phase_b_scientific_maturity.PolicyPluginSpec",
    "codontrace.genesis.phase_b_scientific_maturity.PopulationSnapshot",
    "codontrace.genesis.phase_b_scientific_maturity.PreregisteredMetricSpec",
    "codontrace.genesis.phase_b_scientific_maturity.ReleaseEvidencePack",
    "codontrace.genesis.phase_b_scientific_maturity.ReplayBundleIndex",
    "codontrace.genesis.phase_b_scientific_maturity.ReplayableEvaluationSpec",
    "codontrace.genesis.phase_b_scientific_maturity.ResourceBudgetPolicy",
    "codontrace.genesis.phase_b_scientific_maturity.ScaleBenchmarkSpec",
    "codontrace.genesis.phase_b_scientific_maturity.SeedSweepReport",
    "codontrace.genesis.phase_b_scientific_maturity.ShadowBaselineReport",
    "codontrace.genesis.phase_b_scientific_maturity.SteppingStoneTransferReport",
    "codontrace.genesis.phase_b_scientific_maturity.TaskGeneratorSpec",
    "codontrace.genesis.phase_b_scientific_maturity.WorldPluginSpec",
    "codontrace.genesis.phase_b_scientific_maturity.WorldSnapshot",
    "codontrace.genesis.phase_e.CapsuleMemoryConfig",
    "codontrace.genesis.phase_e.CapsuleSlot",
    "codontrace.genesis.phase_e.Deme",
    "codontrace.genesis.phase_e.DemeConfig",
    "codontrace.genesis.phase_e.DemeMessage",
    "codontrace.genesis.phase_e.DemeReplicationEvent",
    "codontrace.genesis.phase_e.DifferentiationRole",
    "codontrace.genesis.phase_e.PhaseERuntimeEvent",
    "codontrace.genesis.phase_e.PhaseESubstrateConfig",
    "codontrace.genesis.phase_e.PlasticityConfig",
    "codontrace.genesis.phase_e.RoleDifferentiationConfig",
    "codontrace.genesis.phase_e.SensoryCue",
    "codontrace.genesis.plugins.PluginSandboxPolicy",
    "codontrace.genesis.plugins.PluginSpec",
    "codontrace.genesis.population.RuntimeResourceEvent",
    "codontrace.genesis.qd_descriptors.QDSelectionFeedbackConfig",
    "codontrace.genesis.qd_search.QDAskResult",
    "codontrace.genesis.qd_search.QDTellResult",
    "codontrace.genesis.quality_diversity.DescriptorDriftReport",
    "codontrace.genesis.quality_diversity.EliteReplacementAudit",
    "codontrace.genesis.quality_diversity.EmitterAudit",
    "codontrace.genesis.quality_diversity.ParetoFrontReport",
    "codontrace.genesis.quality_diversity.QDUpdateResult",
    "codontrace.genesis.replay_integrity.ReplayDigestClassPolicy",
    "codontrace.genesis.research_validation.ValidationBundle",
    "codontrace.genesis.scale_performance.LongRunStabilityReport",
    "codontrace.genesis.scale_performance.MemoryFootprintReport",
    "codontrace.genesis.scale_performance.ThroughputReport",
    "codontrace.genesis.schema.HypothesisAssessment",
    "codontrace.genesis.selection.QDParentFeedback",
    "codontrace.genesis.selection.QDSelectionAuditRecord",
    "codontrace.genesis.social.CompetitionEvent",
    "codontrace.genesis.social.CooperationEvent",
    "codontrace.genesis.social.PartnerInteractionEvent",
    "codontrace.genesis.social.ResourceSharingEvent",
    "codontrace.genesis.swarm_metrics.ScalingCurveReport",

    "codontrace.genesis.ablation.AblationRunRecord",
    "codontrace.genesis.adf_runtime.ADFExpansionResult",
    "codontrace.genesis.adf_runtime.ADFMacroDefinition",
    "codontrace.genesis.api_audit.ActionWiringRecord",
    "codontrace.genesis.api_audit.CompatibilitySnapshot",
    "codontrace.genesis.artifacts.AgentSnapshot",
    "codontrace.genesis.artifacts.DiscoveryRecord",
    "codontrace.genesis.artifacts.PopulationSnapshot",
    "codontrace.genesis.artifacts.RawEventSchema",
    "codontrace.genesis.artifacts.ReplayVerificationResult",
    "codontrace.genesis.artifacts.ReviewStatus",
    "codontrace.genesis.artifacts.RunManifest",
    "codontrace.genesis.birth.ADFInheritanceRecord",
    "codontrace.genesis.birth.AIBirthInterventionRecord",
    "codontrace.genesis.birth.BirthEvent",
    "codontrace.genesis.birth.BirthRequest",
    "codontrace.genesis.birth.ChildGenomeResult",
    "codontrace.genesis.birth.LearningInheritanceRecord",
    "codontrace.genesis.birth.MutationAuditResult",
    "codontrace.genesis.birth.MutationPlan",
    "codontrace.genesis.birth.SkillCompressionRecord",
    "codontrace.genesis.birth.WorldLawPatch",
    "codontrace.genesis.benchmark_suite.BenchmarkScenarioSpec",
    "codontrace.genesis.controls.ControlGenome",
    "codontrace.genesis.capsule.CapsuleTransferMetric",
    "codontrace.genesis.death.DeathClassificationRecord",
    "codontrace.genesis.diagnostics.CapsuleUtilityRecord",
    "codontrace.genesis.diagnostics.DeathReasonRecord",
    "codontrace.genesis.diagnostics.EnergyAccountingRecord",
    "codontrace.genesis.diagnostics.EngineDigestAuditRecord",
    "codontrace.genesis.diagnostics.ExportWrittenFile",
    "codontrace.genesis.capsule.CausalCapsule",
    "codontrace.genesis.campaign.EliteLineage",
    "codontrace.genesis.campaign.EliteReplayResult",
    "codontrace.genesis.campaign.EliteSelectionResult",
    "codontrace.genesis.campaign.EvolutionCampaign",
    "codontrace.genesis.campaign.HeldoutEvaluationResult",
    "codontrace.genesis.capsule.CapsuleShuffleRecord",
    "codontrace.genesis.evidence.EvidenceManifest",
    "codontrace.genesis.phase1_runtime_maturity.ADFUsefulnessAuditRecord",
    "codontrace.genesis.phase1_runtime_maturity.CapsuleControlAuditRecord",
    "codontrace.genesis.phase1_runtime_maturity.CausalInterventionAuditRecord",
    "codontrace.genesis.phase1_runtime_maturity.DeathEnergyDiagnosticRecord",
    "codontrace.genesis.phase1_runtime_maturity.MutationOperatorAuditRecord",
    "codontrace.genesis.phase1_runtime_maturity.Phase1FeatureMaturityStatus",
    "codontrace.genesis.phase1_runtime_maturity.Phase1RuntimeMaturityReport",
    "codontrace.genesis.phase1_runtime_maturity.ReproductionGateAuditRecord",
    "codontrace.genesis.phase1_runtime_maturity.RuntimeQDAuditRecord",
    "codontrace.genesis.phase1_runtime_maturity.RuntimeRoleEvidenceRecord",
    "codontrace.genesis.phase1_runtime_maturity.ToolchainPreconditionAuditRecord",
    "codontrace.genesis.fitness.FitnessLandscapeScore",
    "codontrace.genesis.fitness.SelectionFitnessScore",
    "codontrace.genesis.frames.EventFrame",
    "codontrace.genesis.frames.WorldFrame",
    "codontrace.genesis.generalization.GeneralizationResult",
    "codontrace.genesis.generalization.HeldoutWorldSpec",
    "codontrace.genesis.role.RoleAssignment",
    "codontrace.genesis.role.RoleContribution",
    "codontrace.genesis.selection.NoveltyScore",
    "codontrace.genesis.selection.QDSelectionFeedback",
    "codontrace.genesis.capsule.NexusSignal",
    "codontrace.genesis.causal_runtime.CausalPrediction",
    "codontrace.genesis.causal_validation.CausalValidationReport",
    "codontrace.genesis.claim_gate.ClaimRequest",
    "codontrace.genesis.claim_gate.StrongClaimLadderResult",
    "codontrace.genesis.contribution_ledger.ContributionLedger",
    "codontrace.genesis.contribution_ledger.MicroAblationAttributionRecord",
    "codontrace.genesis.discovery.DiscoveryWitnessStub",
    "codontrace.genesis.discovery_gate.AblationMatrixResult",
    "codontrace.genesis.discovery_gate.D0CalibrationRun",
    "codontrace.genesis.discovery_gate.DiscoveryGateResult",
    "codontrace.genesis.discovery_gate.ShadowRunResult",
    "codontrace.genesis.discovery_protocol.D0ExecutableBaseline",
    "codontrace.genesis.discovery_protocol.ShadowRun",
    "codontrace.genesis.discovery_runner.DiscoveryCandidateFromQD",
    "codontrace.genesis.discovery_runner.DiscoveryDetectionResult",
    "codontrace.genesis.discovery_runner.DiscoveryReviewPack",
    "codontrace.genesis.discovery_witness.D0BaselineRun",
    "codontrace.genesis.discovery_witness.D0CalibrationResult",
    "codontrace.genesis.discovery_witness.DiscoveryCandidate",
    "codontrace.genesis.discovery_witness.DiscoveryWitnessConfig",
    "codontrace.genesis.discovery_witness.DistanceToD0Result",
    "codontrace.engine_results.GenesisRun",
    "codontrace.engine_results.GenesisRunSummary",
    "codontrace.engine_results.GenesisSnapshot",
    "codontrace.genesis.evidence_bundle.EvidenceRecord",
    "codontrace.genesis.evidence_lineage.MatureAlphaReadinessResult",
    "codontrace.genesis.example_smoke.ExampleSmokeResult",
    "codontrace.genesis.fitness.FitnessBreakdown",
    "codontrace.genesis.intervention.CounterfactualProbe",
    "codontrace.genesis.limitations.FailureModeRecord",
    "codontrace.genesis.learning.MemoryConsolidationResult",
    "codontrace.genesis.mature_alpha.DocumentationAuditResult",
    "codontrace.genesis.mature_alpha.SecurityEvidenceRecord",
    "codontrace.genesis.memory.EpisodicEvent",
    "codontrace.genesis.multiseed.SeedRunRecord",
    "codontrace.genesis.odd.GenesisODDReport",
    "codontrace.genesis.paper_companion.ExternalReplicationRecord",
    "codontrace.genesis.paper_companion.PaperEvidenceBundle",
    "codontrace.genesis.population.GenerationResult",
    "codontrace.genesis.population.LineageRecord",
    "codontrace.genesis.population.MutationResult",
    "codontrace.genesis.population.OrganismStepRecord",
    "codontrace.genesis.qd_descriptors.DescriptorSchema",
    "codontrace.genesis.qd_search.QDEvaluateResult",
    "codontrace.genesis.qd_search.QDParentSelection",
    "codontrace.genesis.qd_search.QDSearchStepResult",
    "codontrace.genesis.quality_diversity.DiscoveryCandidateFromQD",
    "codontrace.genesis.quality_diversity.QDArchiveBatchUpdateResult",
    "codontrace.genesis.quality_diversity.QDArchiveItemUpdateRecord",
    "codontrace.genesis.quality_diversity.QDArchiveSummary",
    "codontrace.genesis.quality_diversity.QDArchiveUpdateResult",
    "codontrace.genesis.release_candidate.ReleaseCandidateChecklist",
    "codontrace.genesis.release_candidate.ReleaseGateRecord",
    "codontrace.genesis.release_readiness.DocsConsistencyRecord",
    "codontrace.genesis.research_validation.ValidationRunRecord",
    "codontrace.genesis.research_validation.ValidationScenario",
    "codontrace.genesis.review.ExternalReviewRecord",
    "codontrace.genesis.review.HumanReviewDecision",
    "codontrace.genesis.review.LLMReviewResult",
    "codontrace.genesis.review.ReviewArtifact",
    "codontrace.genesis.review.ReviewFinding",
    "codontrace.genesis.ribosome.CodonExecutionRecord",
    "codontrace.genesis.rules.ApprovedRuleApplicationResult",
    "codontrace.genesis.rules.HumanApprovalRecord",
    "codontrace.genesis.rules.RuleValidationResult",
    "codontrace.genesis.scientific_evidence.AblationEvidenceSummary",
    "codontrace.genesis.scientific_evidence.D0EvidenceSummary",
    "codontrace.genesis.scientific_evidence.QDEvidenceSummary",
    "codontrace.genesis.scientific_evidence.WitnessEvidenceSummary",
    "codontrace.genesis.selection.EvolutionSelectionResult",
    "codontrace.genesis.social.SocialInteractionEvent",
    "codontrace.genesis.statistical_report.StatisticalExperimentReport",
    "codontrace.genesis.toolchain.ToolChainRecord",
    "codontrace.replay.ReplayResult",
    "codontrace.replay.TimelineReplayResult",
    "codontrace.scenario.Scenario",
    "codontrace.simulation.SimulationResult",
    "codontrace.trace.TraceEvent",
)

_DIGEST_FIELDS_BY_CLASS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.adf.ADFDetectionResult": ("vocabulary_digest_before", "vocabulary_digest_after"),
    "codontrace.genesis.adf_runtime.ADFCostBenefitReport": ("source_map_digest", "runtime_effect_digest"),
    "codontrace.genesis.adf_runtime.ADFNullControlReport": ("source_map_digest", "runtime_effect_digest"),
    "codontrace.genesis.adf_runtime.ADFPermutationControlReport": ("source_map_digest", "runtime_effect_digest"),
    "codontrace.genesis.artifacts.ReplayBundle": ("generation_digests",),
    "codontrace.genesis.benchmark_suite.BenchmarkComparisonReport": ("run_digests",),
    "codontrace.genesis.birth.GenomeGrammarPatch": ("old_digest", "new_digest", "controller_digest", "claim_gate_decision_digest"),
    "codontrace.genesis.birth.MaterialSemanticsPatch": ("old_digest", "new_digest", "controller_digest", "claim_gate_decision_digest"),
    "codontrace.genesis.birth.PhysicsPatch": ("old_digest", "new_digest", "controller_digest", "claim_gate_decision_digest"),
    "codontrace.genesis.campaign.CrossPartnerEvaluationResult": ("evaluation_digest", "train_digest", "heldout_digest"),
    "codontrace.genesis.capsule.CapsuleAdoptionResult": ("graph_digest_before", "graph_digest_after", "memory_digest_before", "memory_digest_after"),
    "codontrace.genesis.capsule.CapsuleReadResult": ("store_digest_before", "store_digest_after"),
    "codontrace.genesis.capsule.CapsuleTransferConfig": ("require_graph_digest_match",),
    "codontrace.genesis.capsule.CapsuleTransferResult": ("capsule_store_digest_before", "capsule_store_digest_after"),
    "codontrace.genesis.capsule_validation.PacketDelayedOutcomeRecord": ("window_digest", "policy_digest", "compared_control_digest", "record_digest"),
    "codontrace.genesis.causal_graph.CausalGraphUpdateResult": ("graph_digest_before", "graph_digest_after"),
    "codontrace.genesis.causal_runtime.CausalUpdateResult": (),
    "codontrace.genesis.closed_loop_p1.ClosedLoopP1Session": ("history_digests",),
    "codontrace.genesis.closed_loop_p2.ClosedLoopP2Session": ("history_digests",),
    "codontrace.genesis.closed_loop_p3.ClosedLoopP3Session": ("history_digests",),
    "codontrace.genesis.closed_loop_p4.DualArmResult": (),
    "codontrace.genesis.closed_loop_p5.ClosedLoopP5Session": ("history_digests",),
    "codontrace.genesis.collective_intelligence.CollectiveEvidenceReport": ("familiar_partner_digest", "unfamiliar_partner_digest", "replay_digest", "digest"),
    "codontrace.genesis.collective_intelligence.JointTaskProgressReport": ("stable_role_digest", "heldout_digest"),
    "codontrace.genesis.collective_intelligence.PartnerHeldoutReport": ("stable_role_digest", "heldout_digest"),
    "codontrace.genesis.collective_intelligence.RoleComplementarityReport": ("evidence_digest",),
    "codontrace.genesis.contribution_ledger.MultiAgentContributionLedger": ("digest_value",),
    "codontrace.genesis.contribution_ledger.MultiAgentCreditLedger": (),
    "codontrace.genesis.curriculum.CurriculumStepRecord": ("environment_digest_before", "environment_digest_after"),
    "codontrace.genesis.diagnostics.DigestInstabilityReason": (),
    "codontrace.genesis.diagnostics.PostCapsuleBehaviorRecord": ("behavior_digest_before", "behavior_digest_after"),
    "codontrace.genesis.evidence_bundle.EvidenceBundleValidationResult": ("missing_trace_digests", "missing_config_digests"),
    "codontrace.genesis.evidence_lineage.EvidenceLineageNode": (),
    "codontrace.genesis.evidence_lineage.ReproducibilitySummary": ("config_digest_count", "trace_digest_count", "replay_digest_count", "missing_digest_count"),
    "codontrace.genesis.evidence_registry.EvidenceRegistryEntry": (),
    "codontrace.genesis.evidence_validation.EvidenceArtifactRegistry": ("validated_digests",),
    "codontrace.genesis.evidence_validation.EvidenceValidationContext": ("validated_digests", "intervention_protocol_digests", "paired_seed_protocol_digests", "replay_capture_digests"),
    "codontrace.genesis.final_release_manifest.FinalClaimValidationResult": ("invalid_digest_fields",),
    "codontrace.genesis.final_release_manifest.FinalExamplesMatrix": (),
    "codontrace.genesis.final_release_manifest.FinalExamplesMatrixSummary": (),
    "codontrace.genesis.final_release_manifest.FinalGateSummary": (),
    "codontrace.genesis.final_release_manifest.FinalNonClaimStatement": (),
    "codontrace.genesis.frames.EngineFrame": (),
    "codontrace.genesis.host_parasite_contingency.ContingencyCampaignResult": ("seed_digests_are_distinct",),
    "codontrace.genesis.host_parasite_genome_zaman.GenomeZamanArmResult": ("distinct_parasite_final_digests",),
    "codontrace.genesis.intervention.CounterfactualReplayIntervention": ("base_replay_digest",),
    "codontrace.genesis.memory.DelayedRewardTrace": ("control_digest",),
    "codontrace.genesis.memory.MemoryAppendAudit": ("evicted_event_digests",),
    "codontrace.genesis.memory.MemoryUseEvidence": ("control_digest",),
    "codontrace.genesis.memory.MemoryWriteResult": ("memory_digest_before", "memory_digest_after", "evicted_event_digests"),
    "codontrace.genesis.multiseed.MultiSeedRunResult": ("result_digests",),
    "codontrace.genesis.multiseed.SeedRunResult": ("manifest_digest", "replay_digest", "evidence_digest", "qd_archive_digest"),
    "codontrace.genesis.open_endedness.OEEArtifactSequence": ("artifact_digests",),
    "codontrace.genesis.open_endedness.OpenEndednessMetrics": ("baseline_digest", "negative_control_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.AblationMatrixArtifact": ("phase1_runtime_maturity_digest", "discovery_digest", "ablation_digest", "generalization_digest", "oee_digest", "statistical_digest", "replay_bundle_digest", "claim_manifest_digest", "evidence_lineage_dag_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.AblationPlan": ("baseline_run_digest", "treatment_run_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.AblationResult": ("baseline_run_digest", "treatment_run_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ActionPluginSpec": ("config_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.BenchmarkLeaderboardArtifact": ("phase1_runtime_maturity_digest", "discovery_digest", "ablation_digest", "generalization_digest", "oee_digest", "statistical_digest", "replay_bundle_digest", "claim_manifest_digest", "evidence_lineage_dag_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ChallengeNoveltyReport": ("parent_environment_digest", "task_spec_digest", "agent_transfer_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.CheckpointResumeAudit": ("checkpoint_digest", "resume_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ClaimDowngradeReport": ("phase1_runtime_maturity_digest", "discovery_digest", "ablation_digest", "generalization_digest", "oee_digest", "statistical_digest", "replay_bundle_digest", "claim_manifest_digest", "evidence_lineage_dag_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ConfidenceIntervalReport": ("preregistered_metric_digest", "multiple_comparison_audit_digest", "negative_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.CurriculumStepRecord": ("parent_environment_digest", "task_spec_digest", "agent_transfer_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.D0BaselineReport": ("world_digest", "candidate_behavior_digest", "baseline_d0_digest", "shadow_run_digest", "ablation_witness_digest", "source_package_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.DiscoveryCandidate": ("world_digest", "candidate_behavior_digest", "baseline_d0_digest", "shadow_run_digest", "ablation_witness_digest", "source_package_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.DiscoveryClaimEligibilityResult": ("world_digest", "candidate_behavior_digest", "baseline_d0_digest", "shadow_run_digest", "ablation_witness_digest", "source_package_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.DiscoveryPersistenceReport": ("world_digest", "candidate_behavior_digest", "baseline_d0_digest", "shadow_run_digest", "ablation_witness_digest", "source_package_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.DiscoveryWitness": ("world_digest", "candidate_behavior_digest", "baseline_d0_digest", "shadow_run_digest", "ablation_witness_digest", "source_package_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.DistanceToD0Result": ("world_digest", "candidate_behavior_digest", "baseline_d0_digest", "shadow_run_digest", "ablation_witness_digest", "source_package_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.EffectSizeReport": ("preregistered_metric_digest", "multiple_comparison_audit_digest", "negative_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.EnvironmentAgentTransferRecord": ("parent_environment_digest", "task_spec_digest", "agent_transfer_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.EnvironmentLineageRecord": ("parent_environment_digest", "task_spec_digest", "agent_transfer_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.EnvironmentMutationSpec": ("parent_environment_digest", "task_spec_digest", "agent_transfer_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.EvidenceLineageDAG": ("phase1_runtime_maturity_digest", "discovery_digest", "ablation_digest", "generalization_digest", "oee_digest", "statistical_digest", "replay_bundle_digest", "claim_manifest_digest", "evidence_lineage_dag_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.FinalClaimManifest": ("phase1_runtime_maturity_digest", "discovery_digest", "ablation_digest", "generalization_digest", "oee_digest", "statistical_digest", "replay_bundle_digest", "claim_manifest_digest", "evidence_lineage_dag_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.FitnessPluginSpec": ("config_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.GeneralizationMatrix": ("source_run_digest", "lineage_digest", "world_digest", "partner_group_digest", "heldout_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.HeldoutEvaluationSpec": ("source_run_digest", "lineage_digest", "world_digest", "partner_group_digest", "heldout_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.HeldoutLeakageAudit": ("source_run_digest", "lineage_digest", "world_digest", "partner_group_digest", "heldout_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.InterventionComparisonReport": ("baseline_run_digest", "treatment_run_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.InterventionResult": ("baseline_run_digest", "treatment_run_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.LearnabilityReport": ("novelty_baseline_digest", "heldout_learnability_digest", "stepping_stone_source_digest", "stepping_stone_target_digest", "negative_control_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.LineageSnapshot": ("source_run_digest", "lineage_digest", "world_digest", "partner_group_digest", "heldout_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.LongHorizonRunManifest": ("checkpoint_digest", "resume_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.MultipleComparisonAudit": ("preregistered_metric_digest", "multiple_comparison_audit_digest", "negative_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.MutationPluginSpec": ("config_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.NegativeResultReport": ("preregistered_metric_digest", "multiple_comparison_audit_digest", "negative_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.NoveltyTrajectory": ("novelty_baseline_digest", "heldout_learnability_digest", "stepping_stone_source_digest", "stepping_stone_target_digest", "negative_control_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.OEECandidateMetrics": ("novelty_baseline_digest", "heldout_learnability_digest", "stepping_stone_source_digest", "stepping_stone_target_digest", "negative_control_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.PairedSeedComparison": ("preregistered_metric_digest", "multiple_comparison_audit_digest", "negative_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.PartnerGroupSpec": ("source_run_digest", "lineage_digest", "world_digest", "partner_group_digest", "heldout_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.PersistenceReport": ("novelty_baseline_digest", "heldout_learnability_digest", "stepping_stone_source_digest", "stepping_stone_target_digest", "negative_control_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.Phase3ScientificSummary": ("phase1_runtime_maturity_digest", "discovery_digest", "ablation_digest", "generalization_digest", "oee_digest", "statistical_digest", "replay_bundle_digest", "claim_manifest_digest", "evidence_lineage_dag_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.PluginManifest": ("config_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.PluginSpec": ("config_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.PolicyPluginSpec": ("config_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.PopulationSnapshot": ("source_run_digest", "lineage_digest", "world_digest", "partner_group_digest", "heldout_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.PreregisteredMetricSpec": ("preregistered_metric_digest", "multiple_comparison_audit_digest", "negative_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ReleaseEvidencePack": ("phase1_runtime_maturity_digest", "discovery_digest", "ablation_digest", "generalization_digest", "oee_digest", "statistical_digest", "replay_bundle_digest", "claim_manifest_digest", "evidence_lineage_dag_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ReplayBundleIndex": ("phase1_runtime_maturity_digest", "discovery_digest", "ablation_digest", "generalization_digest", "oee_digest", "statistical_digest", "replay_bundle_digest", "claim_manifest_digest", "evidence_lineage_dag_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ReplayableEvaluationSpec": ("source_run_digest", "lineage_digest", "world_digest", "partner_group_digest", "heldout_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ResourceBudgetPolicy": ("checkpoint_digest", "resume_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ScaleBenchmarkSpec": ("checkpoint_digest", "resume_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.SeedSweepReport": ("checkpoint_digest", "resume_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ShadowBaselineReport": ("world_digest", "candidate_behavior_digest", "baseline_d0_digest", "shadow_run_digest", "ablation_witness_digest", "source_package_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.SteppingStoneTransferReport": ("novelty_baseline_digest", "heldout_learnability_digest", "stepping_stone_source_digest", "stepping_stone_target_digest", "negative_control_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.TaskGeneratorSpec": ("parent_environment_digest", "task_spec_digest", "agent_transfer_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.WorldPluginSpec": ("config_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.WorldSnapshot": ("source_run_digest", "lineage_digest", "world_digest", "partner_group_digest", "heldout_result_digest", "record_digest"),
    "codontrace.genesis.phase_e.CapsuleMemoryConfig": (),
    "codontrace.genesis.phase_e.CapsuleSlot": (),
    "codontrace.genesis.phase_e.Deme": (),
    "codontrace.genesis.phase_e.DemeConfig": (),
    "codontrace.genesis.phase_e.DemeMessage": (),
    "codontrace.genesis.phase_e.DemeReplicationEvent": (),
    "codontrace.genesis.phase_e.DifferentiationRole": (),
    "codontrace.genesis.phase_e.PhaseERuntimeEvent": (),
    "codontrace.genesis.phase_e.PhaseESubstrateConfig": (),
    "codontrace.genesis.phase_e.PlasticityConfig": (),
    "codontrace.genesis.phase_e.RoleDifferentiationConfig": (),
    "codontrace.genesis.phase_e.SensoryCue": (),
    "codontrace.genesis.plugins.PluginSandboxPolicy": ("config_digest",),
    "codontrace.genesis.plugins.PluginSpec": (),
    "codontrace.genesis.population.RuntimeResourceEvent": ("world_digest_before", "world_digest_after"),
    "codontrace.genesis.qd_descriptors.QDSelectionFeedbackConfig": ("archive_digest_required",),
    "codontrace.genesis.qd_search.QDAskResult": ("scheduler_state_digest_before", "scheduler_state_digest_after", "rng_state_digest_before", "rng_state_digest_after"),
    "codontrace.genesis.qd_search.QDTellResult": ("archive_digest_before", "archive_digest_after"),
    "codontrace.genesis.quality_diversity.DescriptorDriftReport": ("archive_digest",),
    "codontrace.genesis.quality_diversity.EliteReplacementAudit": ("archive_digest_before", "archive_digest_after"),
    "codontrace.genesis.quality_diversity.EmitterAudit": ("archive_digest_before", "archive_digest_after"),
    "codontrace.genesis.quality_diversity.ParetoFrontReport": ("archive_digest",),
    "codontrace.genesis.quality_diversity.QDUpdateResult": ("archive_digest_before", "archive_digest_after"),
    "codontrace.genesis.replay_integrity.ReplayDigestClassPolicy": (),
    "codontrace.genesis.research_validation.ValidationBundle": ("evidence_digests",),
    "codontrace.genesis.scale_performance.LongRunStabilityReport": ("spec_digest", "semantics_digest"),
    "codontrace.genesis.scale_performance.MemoryFootprintReport": ("spec_digest", "semantics_digest"),
    "codontrace.genesis.scale_performance.ThroughputReport": ("spec_digest", "semantics_digest"),
    "codontrace.genesis.schema.HypothesisAssessment": ("evidence_digests",),
    "codontrace.genesis.selection.QDParentFeedback": ("archive_digest_before", "archive_digest_after", "descriptor_digest", "fitness_scores_digest", "novelty_scores_digest"),
    "codontrace.genesis.selection.QDSelectionAuditRecord": ("config_digest", "fitness_scores_digest", "novelty_scores_digest", "descriptor_digest"),
    "codontrace.genesis.social.CompetitionEvent": ("world_state_before_digest", "world_state_after_digest"),
    "codontrace.genesis.social.CooperationEvent": ("world_state_before_digest", "world_state_after_digest"),
    "codontrace.genesis.social.PartnerInteractionEvent": ("world_state_before_digest", "world_state_after_digest"),
    "codontrace.genesis.social.ResourceSharingEvent": ("world_state_before_digest", "world_state_after_digest"),
    "codontrace.genesis.swarm_metrics.ScalingCurveReport": ("perturbation_digest", "control_digest"),

    "codontrace.genesis.ablation.AblationRunRecord": (
        "config_digest",
        "trace_digest",
        "behavior_digest",
        "witness_digest",
        "qd_archive_digest",
    ),
    "codontrace.genesis.adf_runtime.ADFExpansionResult": ("expansion_digest",),
    "codontrace.genesis.adf_runtime.ADFMacroDefinition": (
        "source_pattern_digest",
        "definition_digest",
    ),
    "codontrace.genesis.adf_runtime.MacroPruningDecision": ("digest",),
    "codontrace.genesis.adf_runtime.MacroUtilityRecord": ("contribution_ledger_digest", "digest"),
    "codontrace.genesis.adf_runtime.ADFUsefulnessControlReport": ("source_map_digest", "digest"),
    "codontrace.genesis.api_audit.ActionWiringRecord": ("runtime_validation_digest",),
    "codontrace.genesis.api_audit.CompatibilitySnapshot": (
        "config_defaults_digest",
        "metadata_digest",
    ),
    "codontrace.genesis.artifacts.AgentSnapshot": (
        "genome_digest",
        "causal_graph_digest",
        "memory_digest",
    ),
    "codontrace.genesis.artifacts.DiscoveryRecord": ("manifest_digest",),
    "codontrace.genesis.artifacts.PopulationSnapshot": ("population_digest", "nexus_digest"),
    "codontrace.genesis.artifacts.RawEventSchema": ("event_digest",),
    "codontrace.genesis.artifacts.ReplayVerificationResult": ("manifest_digest", "bundle_digest"),
    "codontrace.genesis.artifacts.ReviewStatus": ("decision_digest",),
    "codontrace.genesis.artifacts.RunManifest": (
        "replay_digest",
        "source_digest",
        "rng_state_digest",
        "seed_schedule_digest",
        "archive_digest",
        "qd_scheduler_digest",
        "benchmark_scenario_digest",
        "execution_source_digest",
        "claim_gate_decision_digest",
        "evidence_digests_used",
    ),
    "codontrace.genesis.birth.ADFInheritanceRecord": (
        "parent_adf_digest",
        "child_adf_digest",
    ),
    "codontrace.genesis.birth.AIBirthInterventionRecord": (
        "input_evidence_digest",
        "decision_digest",
    ),
    "codontrace.genesis.birth.BirthEvent": (
        "parent_genome_digest",
        "child_genome_digest",
        "mutation_digest",
        "birth_policy_digest",
        "reproduction_gate_digest",
    ),
    "codontrace.genesis.birth.BirthRequest": (
        "parent_genome_digest",
        "policy_digest",
        "intent_digest",
    ),
    "codontrace.genesis.birth.ChildGenomeResult": (
        "parent_genome_digest",
        "child_genome_digest",
        "mutation_digest",
        "second_parent_genome_digest",
        "recombination_digest",
    ),
    "codontrace.genesis.birth.LearningInheritanceRecord": (
        "source_lifetime_evidence_digest",
        "compressed_skill_digest",
        "child_received_skill_digest",
    ),
    "codontrace.genesis.birth.MutationAuditResult": (
        "child_genome_digest",
        "mutation_digest",
        "rng_state_digest_after",
    ),
    "codontrace.genesis.birth.MutationPlan": ("parent_genome_digest", "rng_state_digest_before", "controller_digest"),
    "codontrace.genesis.birth.SkillCompressionRecord": (
        "successful_behavior_trace_digest",
        "compressed_skill_digest",
    ),
    "codontrace.genesis.birth.WorldLawPatch": (
        "old_digest",
        "new_digest",
        "controller_digest",
        "claim_gate_decision_digest",
    ),
    "codontrace.genesis.benchmark_suite.BenchmarkScenarioSpec": (
        "baseline_config_digest",
        "treatment_config_digest",
    ),
    "codontrace.genesis.controls.ControlGenome": ("action_filter_policy_digest",),
    "codontrace.genesis.capsule.CapsuleTransferMetric": (
        "pre_behavior_digest",
        "post_behavior_digest",
        "pre_graph_digest",
        "post_graph_digest",
    ),
    "codontrace.genesis.death.DeathClassificationRecord": ("death_policy_digest",),
    "codontrace.genesis.diagnostics.CapsuleUtilityRecord": (
        "target_behavior_digest_before",
        "target_behavior_digest_after",
        "utility_protocol_digest",
    ),
    "codontrace.genesis.diagnostics.DeathReasonRecord": ("death_policy_digest",),
    "codontrace.genesis.diagnostics.EnergyAccountingRecord": ("death_policy_digest",),
    "codontrace.genesis.diagnostics.EngineDigestAuditRecord": ("digest",),
    "codontrace.genesis.diagnostics.ExportWrittenFile": ("header_digest", "file_digest"),
    "codontrace.genesis.capsule.CausalCapsule": ("source_graph_digest", "source_fitness_digest"),
    "codontrace.genesis.campaign.EliteLineage": (
        "lineage_digest",
        "replay_digest",
        "behavior_digest",
    ),
    "codontrace.genesis.campaign.EliteReplayResult": ("replay_digest", "elite_digests"),
    "codontrace.genesis.campaign.EliteSelectionResult": ("selection_digest",),
    "codontrace.genesis.campaign.EvolutionCampaign": ("train_digest",),
    "codontrace.genesis.campaign.HeldoutEvaluationResult": (
        "evaluation_digest",
        "train_digest",
        "heldout_digest",
    ),
    "codontrace.genesis.capsule.CapsuleShuffleRecord": (
        "real_capsule_digest",
        "shuffled_capsule_digest",
    ),
    "codontrace.genesis.evidence.EvidenceManifest": (
        "config_digest",
        "source_digest",
        "protocol_digest",
        "artifact_digests",
        "artifact_digest_map",
    ),
    "codontrace.genesis.phase1_runtime_maturity.ADFUsefulnessAuditRecord": (
        "source_trace_digest",
        "source_map_digest",
        "record_digest",
    ),
    "codontrace.genesis.phase1_runtime_maturity.CapsuleControlAuditRecord": ("record_digest",),
    "codontrace.genesis.phase1_runtime_maturity.CausalInterventionAuditRecord": (
        "baseline_digest",
        "treatment_digest",
        "event_graph_digest",
        "causal_graph_digest",
        "record_digest",
    ),
    "codontrace.genesis.phase1_runtime_maturity.DeathEnergyDiagnosticRecord": ("record_digest",),
    "codontrace.genesis.phase1_runtime_maturity.MutationOperatorAuditRecord": (
        "before_genome_digest",
        "after_genome_digest",
        "codon_table_digest",
        "operator_parameters_digest",
        "record_digest",
    ),
    "codontrace.genesis.phase1_runtime_maturity.Phase1FeatureMaturityStatus": ("evidence_digests", "record_digest"),
    "codontrace.genesis.phase1_runtime_maturity.Phase1RuntimeMaturityReport": (
        "run_digest",
        "source_digest",
        "record_digest",
    ),
    "codontrace.genesis.phase1_runtime_maturity.ReproductionGateAuditRecord": (
        "parent_genome_digest",
        "child_genome_digest",
        "record_digest",
    ),
    "codontrace.genesis.phase1_runtime_maturity.RuntimeQDAuditRecord": (
        "objective_vector_digest",
        "record_digest",
    ),
    "codontrace.genesis.phase1_runtime_maturity.RuntimeRoleEvidenceRecord": (
        "contribution_digest",
        "record_digest",
    ),
    "codontrace.genesis.phase1_runtime_maturity.ToolchainPreconditionAuditRecord": ("record_digest",),
    "codontrace.genesis.fitness.FitnessLandscapeScore": ("landscape_digest",),
    "codontrace.genesis.fitness.SelectionFitnessScore": ("breakdown_digest", "alive_gate_digest"),
    "codontrace.genesis.frames.EventFrame": ("digest",),
    "codontrace.genesis.frames.WorldFrame": ("world_digest",),
    "codontrace.genesis.generalization.GeneralizationResult": ("train_digest", "heldout_digest"),
    "codontrace.genesis.generalization.HeldoutWorldSpec": ("world_digest",),
    "codontrace.genesis.role.RoleAssignment": ("action_distribution_digest",),
    "codontrace.genesis.role.RoleContribution": ("evidence_digest",),
    "codontrace.genesis.selection.NoveltyScore": ("descriptor_digest",),
    "codontrace.genesis.selection.QDSelectionFeedback": (
        "archive_digest_before",
        "archive_digest_after",
        "descriptor_digest",
        "fitness_scores_digest",
        "novelty_scores_digest",
    ),
    "codontrace.genesis.capsule.NexusSignal": ("signal_digest",),
    "codontrace.genesis.causal_runtime.CausalPrediction": ("graph_digest",),
    "codontrace.genesis.causal_validation.CausalValidationReport": ("manifest_digest",),
    "codontrace.genesis.causal_validation.InterventionResult": (
        "baseline_digest",
        "treatment_digest",
        "digest",
    ),
    "codontrace.genesis.causal_validation.PredictiveProbeResult": ("digest",),
    "codontrace.genesis.claim_gate.ClaimDecision": ("evidence_digests_used", "digest"),
    "codontrace.genesis.claim_gate.ClaimGatePolicy": ("digest",),
    "codontrace.genesis.claim_gate.ClaimRequest": ("manifest_digest", "evidence_digests"),
    "codontrace.genesis.claim_gate.StrongClaimLadderResult": ("digest",),
    "codontrace.genesis.contribution_ledger.ContributionLedger": ("digest",),
    "codontrace.genesis.contribution_ledger.MicroAblationAttributionRecord": ("contribution_ledger_digest", "digest"),
    "codontrace.genesis.discovery.DiscoveryWitnessStub": (
        "behavior_digest",
        "graph_digest",
        "vocabulary_digest",
        "capsule_store_digest",
    ),
    "codontrace.genesis.discovery_gate.AblationMatrixResult": ("matrix_digest",),
    "codontrace.genesis.discovery_gate.D0CalibrationRun": ("baseline_digest",),
    "codontrace.genesis.discovery_gate.DiscoveryGateResult": ("manifest_digest",),
    "codontrace.genesis.discovery_gate.ShadowRunResult": ("shadow_digest",),
    "codontrace.genesis.discovery_protocol.D0ExecutableBaseline": ("manifest_digest",),
    "codontrace.genesis.discovery_protocol.ShadowRun": ("manifest_digest",),
    "codontrace.genesis.discovery_runner.DiscoveryCandidateFromQD": ("archive_digest",),
    "codontrace.genesis.discovery_runner.DiscoveryDetectionResult": ("candidate_digest",),
    "codontrace.genesis.discovery_runner.DiscoveryReviewPack": ("manifest_digest",),
    "codontrace.genesis.discovery_witness.D0BaselineRun": (
        "config_digest",
        "behavior_digest",
        "trace_digest",
        "population_digest",
        "graph_digest",
        "vocabulary_digest",
        "capsule_store_digest",
    ),
    "codontrace.genesis.discovery_witness.D0CalibrationResult": ("baseline_digest",),
    "codontrace.genesis.discovery_witness.DiscoveryCandidate": ("behavior_digest",),
    "codontrace.genesis.discovery_witness.DiscoveryWitness": (
        "baseline_digest",
        "trace_digest",
        "replay_digest",
        "graph_digest",
        "vocabulary_digest",
        "capsule_store_digest",
        "statistical_protocol_digest",
        "qd_archive_digest",
    ),
    "codontrace.genesis.discovery_witness.DiscoveryWitnessConfig": (
        "require_trace_digest",
        "require_replay_digest",
        "require_baseline_digest",
    ),
    "codontrace.genesis.discovery_witness.DistanceToD0Result": ("baseline_digest",),
    "codontrace.engine_results.GenesisRun": ("spec_digest",),
    "codontrace.engine_results.GenesisRunSummary": ("tick_digests", "manifest_digest"),
    "codontrace.engine_results.GenesisSnapshot": (
        "world_digest",
        "qd_archive_digest",
        "element_grid_digest",
    ),
    "codontrace.genesis.event_graph.EventGraphEdge": ("validation_digest", "digest"),
    "codontrace.genesis.evidence_bundle.EvidenceRecord": (
        "config_digest",
        "trace_digest",
        "replay_digest",
        "behavior_digest",
        "graph_digest",
        "qd_archive_digest",
        "witness_digest",
    ),
    "codontrace.genesis.evidence_lineage.MatureAlphaReadinessResult": (
        "release_decision_digest",
        "scientific_evidence_validation_digest",
        "evidence_quality_digest",
        "claim_audit_digest",
        "api_audit_digest",
    ),
    "codontrace.genesis.example_smoke.ExampleSmokeResult": ("stdout_digest",),
    "codontrace.genesis.final_release_manifest.FinalReleaseManifest": (
        "source_zip_digest",
        "wheel_digest",
        "sdist_digest",
        "api_stability_map_digest",
        "compatibility_policy_digest",
        "documentation_audit_digest",
        "claim_audit_digest",
        "scientific_evidence_validation_digest",
        "mature_alpha_readiness_digest",
        "release_decision_digest",
        "citation_digest",
        "security_evidence_digest",
        "limitations_digest",
    ),
    "codontrace.genesis.fitness.FitnessBreakdown": ("config_digest",),
    "codontrace.genesis.innovation_protection.InnovationRecord": ("contribution_digest", "digest"),
    "codontrace.genesis.intervention.CounterfactualProbe": (
        "control_digest",
        "intervention_digest",
    ),
    "codontrace.genesis.limitations.FailureModeRecord": ("trace_digest",),
    "codontrace.genesis.learning.MemoryConsolidationResult": (
        "memory_digest_before",
        "memory_digest_after",
        "evicted_event_digests",
        "consolidation_event_digest",
    ),
    "codontrace.genesis.mature_alpha.DocumentationAuditResult": (
        "claim_audit_digest",
        "api_coverage_digest",
    ),
    "codontrace.genesis.mature_alpha.SecurityEvidenceRecord": ("evidence_url_or_digest",),
    "codontrace.genesis.memory.EpisodicEvent": ("world_digest_before", "trace_event_digest"),
    "codontrace.genesis.multiseed.SeedRunRecord": (
        "manifest_digest",
        "replay_digest",
        "evidence_digest",
        "qd_archive_digest",
    ),
    "codontrace.genesis.odd.GenesisODDReport": ("spec_digest",),
    "codontrace.genesis.paper_companion.ExternalReplicationRecord": (
        "scenario_digest",
        "evidence_digest",
    ),
    "codontrace.genesis.paper_companion.PaperEvidenceBundle": (
        "scenario_suite_digest",
        "evidence_pack_digest",
        "validation_matrix_digest",
        "reproducibility_summary_digest",
        "limitations_digest",
        "claim_audit_digest",
    ),
    "codontrace.genesis.population.GenerationResult": ("world_before_digest", "world_after_digest"),
    "codontrace.genesis.population.LineageRecord": ("genome_digest", "recombination_digest"),
    "codontrace.genesis.population.MutationResult": ("rng_digest",),
    "codontrace.genesis.population.OrganismStepRecord": (
        "trace_digest",
        "world_before_digest",
        "world_after_digest",
        "genome_digest",
        "runtime_ledger_digest_before",
        "runtime_ledger_digest_after",
        "learning_ledger_digest_before",
        "learning_ledger_digest_after",
        "memory_digest_before",
        "memory_digest_after",
        "causal_graph_digest_before",
        "causal_graph_digest_after",
        "capsule_store_digest_before",
        "capsule_store_digest_after",
    ),
    "codontrace.genesis.qd_descriptors.DescriptorSchema": ("digest",),
    "codontrace.genesis.qd_search.QDCandidate": (
        "genome_digest",
        "genome_program_digest",
        "macro_registry_digest",
        "translation_profile_digest",
        "mutation_record_digest",
    ),
    "codontrace.genesis.qd_search.QDEvaluateResult": ("fitness_breakdown_digest",),
    "codontrace.genesis.qd_search.QDParentSelection": ("parent_candidate_digest",),
    "codontrace.genesis.qd_search.QDSchedulerState": (
        "archive_digest",
        "emitter_state_digest",
        "descriptor_schema_digest",
        "parent_selection_feedback_digest",
        "rng_state_digest",
        "digest",
    ),
    "codontrace.genesis.qd_search.QDSearchStepResult": ("archive_digest",),
    "codontrace.genesis.quality_diversity.DiscoveryCandidateFromQD": ("archive_digest",),
    "codontrace.genesis.quality_diversity.QDArchiveBatchUpdateResult": (
        "archive_before_digest",
        "archive_after_digest",
    ),
    "codontrace.genesis.quality_diversity.QDArchiveItemUpdateRecord": (
        "candidate_digest",
        "previous_elite_digest",
        "new_elite_digest",
        "archive_digest_after",
    ),
    "codontrace.genesis.quality_diversity.QDArchivePolicy": (
        "require_behavior_digest",
        "require_trace_digest",
    ),
    "codontrace.genesis.quality_diversity.QDArchiveRejectedCandidate": (
        "candidate_digest",
        "existing_elite_digest",
    ),
    "codontrace.genesis.quality_diversity.QDArchiveSummary": (
        "archive_digest",
        "best_elite_digest",
    ),
    "codontrace.genesis.quality_diversity.QDArchiveUpdateResult": (
        "candidate_digest",
        "previous_elite_digest",
    ),
    "codontrace.genesis.quality_diversity.QDElite": (
        "genome_digest",
        "trace_digest",
        "behavior_digest",
    ),
    "codontrace.genesis.release_candidate.ReleaseCandidateChecklist": (
        "api_snapshot_digest",
        "claim_audit_digest",
        "validation_bundle_digest",
        "compatibility_snapshot_digest",
        "citation_digest",
        "limitations_digest",
    ),
    "codontrace.genesis.release_candidate.ReleaseGateRecord": ("evidence_digest",),
    "codontrace.genesis.release_readiness.DocsConsistencyRecord": ("claim_audit_digest",),
    "codontrace.genesis.research_validation.ValidationRunRecord": (
        "trace_digest",
        "behavior_digest",
        "qd_archive_digest",
        "witness_digest",
        "ablation_digest",
        "statistical_protocol_digest",
    ),
    "codontrace.genesis.research_validation.ValidationScenario": ("config_digest",),
    "codontrace.genesis.review.ExternalReviewRecord": ("request_digest", "result_digest"),
    "codontrace.genesis.review.HumanReviewDecision": ("review_result_digest",),
    "codontrace.genesis.review.LLMReviewResult": ("request_digest",),
    "codontrace.genesis.review.ReviewArtifact": ("digest",),
    "codontrace.genesis.review.ReviewFinding": ("artifact_digest",),
    "codontrace.genesis.ribosome.CodonExecutionRecord": ("context_digest",),
    "codontrace.genesis.rules.ApprovedRuleApplicationResult": (
        "spec_digest_before",
        "spec_digest_after",
        "approved_rule_set_digest",
    ),
    "codontrace.genesis.rules.HumanApprovalRecord": ("proposal_digest", "validation_digest"),
    "codontrace.genesis.rules.RuleValidationResult": ("proposal_digest",),
    "codontrace.genesis.scientific_evidence.AblationEvidenceSummary": ("comparison_digest",),
    "codontrace.genesis.scientific_evidence.D0EvidenceSummary": ("baseline_digest",),
    "codontrace.genesis.scientific_evidence.QDEvidenceSummary": (
        "archive_digest",
        "descriptor_schema_digest",
    ),
    "codontrace.genesis.scientific_evidence.ScientificEvidencePack": (
        "validation_matrix_digest",
        "claim_audit_digest",
        "replay_digest",
    ),
    "codontrace.genesis.social.SocialInteractionEvent": (
        "world_state_before_digest",
        "world_state_after_digest",
    ),
    "codontrace.genesis.scientific_evidence.WitnessEvidenceSummary": (
        "witness_digest",
        "baseline_digest",
        "trace_digest",
        "replay_digest",
        "ablation_validation_digest",
    ),
    "codontrace.genesis.selection.EvolutionSelectionResult": (
        "config_digest",
        "fitness_scores_digest",
        "novelty_scores_digest",
        "descriptor_digest",
    ),
    "codontrace.genesis.statistical_protocol.OEEMetricsReport": ("threshold_digest", "digest"),
    "codontrace.genesis.multi_generation.MultiGenerationEvidencePack": ("run_digest", "digest"),
    "codontrace.genesis.tokyo_type1.TokyoType1MeasurementProtocol": (
        "shadow_digest",
        "source_pack_digest",
        "digest",
    ),
    "codontrace.genesis.tokyo_type1.TokyoType1MeasurementCampaign": (
        "shadow_digest",
        "digest",
    ),
    "codontrace.genesis.tokyo_type1.TokyoType1StepResult": ("shadow_digest",),
    "codontrace.genesis.tokyo_type1.TokyoType1SeedRecord": ("pack_digest",),
    "codontrace.genesis.statistical_report.StatisticalExperimentReport": ("protocol_digest",),
    "codontrace.genesis.toolchain.ToolChainRecord": (
        "state_digest",
        "world_state_before_digest",
        "world_state_after_digest",
        "effect_digest",
    ),
    "codontrace.genesis.structural_mutation.GenomeProgram": (
        "macro_registry_digest",
        "structural_mutation_digest",
        "digest",
        "identity_digest",
        "provenance_digest",
        "artifact_digest",
    ),
    "codontrace.genesis.structural_mutation.StructuralMutationRecord": (
        "parent_genome_digest",
        "child_genome_digest",
        "payload_digest",
        "rng_state_digest_before",
        "rng_state_digest_after",
        "digest",
        "child_genome_identity_digest",
        "child_genome_provenance_digest",
        "before_tokens_digest",
        "after_tokens_digest",
    ),
    "codontrace.genesis.translation_profile.SemanticProxyReport": (
        "behavior_delta_digest",
        "digest",
    ),
    "codontrace.genesis.translation_profile.TranslationProfile": ("genome_spec_digest", "digest"),
    "codontrace.genesis.translation_profile.TranslationUpdateRecord": ("digest",),
    "codontrace.replay.ReplayResult": ("trace_digest", "world_digest", "agent_digest"),
    "codontrace.replay.TimelineReplayResult": (
        "trace_digest",
        "bundle_digest",
        "world_digest",
        "frames_digest",
    ),
    "codontrace.scenario.Scenario": ("initial_world_digest", "initial_agent_digest"),
    "codontrace.simulation.SimulationResult": ("world_digest", "trace_digest"),
    "codontrace.trace.TraceEvent": ("genome_digest", "world_digest_before"),
}


# Phase 2 strict AI-team feature-gap surfaces: these dataclasses carry digest-like
# fields and must be explicitly accounted for by replay policy sweeps. They are
# currently reference/protocol objects rather than replay-critical proof artifacts
# unless wrapped by validated manifests, ClaimGate decisions, or executed pilots.
_PHASE2_FEATURE_GAP_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.causal_validation.InterventionSpec": (
        "baseline_config_digest",
        "treatment_config_digest",
        "seed_family_digest",
    ),
    "codontrace.genesis.causal_validation.CounterfactualReplaySpec": (
        "baseline_replay_digest",
        "expected_treatment_digest",
    ),
    "codontrace.genesis.causal_validation.CausalInterventionRunPair": (
        "baseline_digest",
        "treatment_digest",
    ),
    "codontrace.genesis.checkpointing.RunCheckpoint": (
        "manifest_digest",
        "snapshot_digest",
        "rng_state_digest",
    ),
    "codontrace.genesis.checkpointing.CheckpointResumeSpec": (
        "checkpoint_digest",
        "expected_continuation_digest",
    ),
    "codontrace.genesis.checkpointing.SeedSweepSpec": ("scenario_digest",),
    "codontrace.genesis.checkpointing.SeedSweepResult": ("spec_digest", "per_seed_manifest_digests"),
    "codontrace.genesis.checkpointing.LongRunIntegrityReport": (
        "checkpoint_digest",
        "resume_digest",
        "per_seed_artifact_manifest_digest",
    ),
    "codontrace.genesis.collective_intelligence.CollectiveTaskSpec": (
        "heldout_partner_protocol_digest",
    ),
    "codontrace.genesis.collective_intelligence.RoleComplementarityRecord": (
        "evidence_digest",
    ),
    "codontrace.genesis.collective_intelligence.CollectiveAblationRecord": (
        "baseline_digest",
        "ablated_digest",
    ),
    "codontrace.genesis.collective_intelligence.CollectiveIntelligenceEvidenceReport": (
        "familiar_partner_digest",
        "unfamiliar_partner_digest",
        "replay_digest",
        "digest",
    ),
    "codontrace.genesis.curriculum.EnvironmentLineageRecord": (
        "parent_environment_digest",
        "child_environment_digest",
        "mutation_spec_digest",
    ),
    "codontrace.genesis.curriculum.ChallengeNoveltyReport": (
        "challenge_digest",
        "baseline_digest",
    ),
    "codontrace.genesis.curriculum.EnvironmentAgentTransferRecord": (
        "agent_digest",
        "source_environment_digest",
        "target_environment_digest",
    ),
    "codontrace.genesis.open_endedness.OEECandidateMetrics": ("replay_digest", "d0_baseline_digest", "shadow_digest", "digest"),
    "codontrace.genesis.quality_diversity.ParetoEliteRecord": ("artifact_digest",),
    "codontrace.genesis.quality_diversity.QDTradeoffReport": ("archive_digest",),
    "codontrace.genesis.swarm_metrics.SwarmMetricReport": ("digest",),
}

for _path, _fields in _PHASE2_FEATURE_GAP_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields



# Phase 3 maximum scientific validation surfaces. These are protocol/manifest
# objects; their digest fields are explicit references and are not sufficient to
# unlock claims unless the referenced artifact itself is validated.
_PHASE3_MAX_VALIDATION_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.adf_runtime.ADFCompressionReport": ("source_map_digest", "runtime_effect_digest"),
    "codontrace.genesis.campaign.Phase3CampaignManifest": ("campaign_spec_digest", "run_records_digest", "summary_digest", "claim_manifest_digest", "replay_bundle_digest"),
    "codontrace.genesis.campaign.Phase3CampaignResult": ("claim_manifest_digest", "replay_bundle_digest"),
    "codontrace.genesis.campaign.Phase3ExperimentLedger": (
        "campaign_digest",
        "run_record_digests",
        "evidence_lineage_digest",
        "claim_manifest_digest",
    ),
    "codontrace.genesis.campaign.Phase3RunRecord": ("manifest_digest", "replay_bundle_digest"),
    "codontrace.genesis.campaign.Phase3ScenarioSpec": ("config_digest", "world_digest"),
    "codontrace.genesis.checkpointing.CheckpointRecord": ("behavior_digest",),
    "codontrace.genesis.checkpointing.ResumeValidationRecord": ("checkpoint_digest", "continuous_digest", "resumed_digest"),
    "codontrace.genesis.collective_intelligence.DivisionOfLaborReport": ("stable_role_digest", "heldout_digest"),
    "codontrace.genesis.final_release_manifest.FinalClaimManifest": ("replay_bundle_digest", "claim_gate_decision_digest"),
    "codontrace.genesis.final_release_manifest.ReleaseEvidencePack": ("replay_bundle_index_digest", "ablation_matrix_digest", "validation_result_digest"),
    "codontrace.genesis.final_release_manifest.ReplayBundleIndex": (
        "replay_bundle_digests",
        "seed_plan_digest",
        "config_digest",
    ),
    "codontrace.genesis.final_release_manifest.BenchmarkLeaderboardArtifact": ("seed_policy_digest",),
    "codontrace.genesis.final_release_manifest.AblationMatrixArtifact": (
        "baseline_digest",
        "treatment_digest",
        "negative_control_digests",
    ),
    "codontrace.genesis.final_release_manifest.ClaimDowngradeReport": ("claim_gate_digest",),
    "codontrace.genesis.final_release_manifest.NegativeResultReport": ("claim_gate_digest", "replay_digest"),
    "codontrace.genesis.final_release_manifest.Phase3ScientificSummary": (
        "replay_bundle_index_digest",
        "benchmark_leaderboard_digest",
        "ablation_matrix_digest",
        "negative_result_digests",
    ),
    "codontrace.genesis.open_endedness.LearnabilityReport": ("heldout_digest", "replay_digest"),
    "codontrace.genesis.open_endedness.PersistenceReport": ("persistence_digest",),
    "codontrace.genesis.open_endedness.SteppingStoneTransferReport": ("source_environment_digest", "target_environment_digest"),
    "codontrace.genesis.open_endedness.CurriculumCoEvolutionReport": ("curriculum_digest", "agent_population_digest"),
    "codontrace.genesis.open_endedness.D0ShadowBaselineReport": ("d0_baseline_digest", "shadow_digest"),
    "codontrace.genesis.open_endedness.TaskGeneratorSpec": ("generator_digest",),
    "codontrace.genesis.open_endedness.EnvironmentMutationRecord": ("source_environment_digest", "mutated_environment_digest"),
    "codontrace.genesis.plugins.PluginValidationReport": ("plugin_digest",),
    "codontrace.genesis.quality_diversity.CoverageReport": ("archive_digest",),
    "codontrace.genesis.quality_diversity.QDScoreReport": ("archive_digest",),
    "codontrace.genesis.replay.ReplayBundleManifest": (
        "config_digest",
        "seed_digest",
        "source_digest",
        "artifact_digests",
        "environment_digest",
    ),
    "codontrace.genesis.replay.ReplayEquivalenceReport": ("continuous_digest", "resumed_digest"),
    "codontrace.genesis.scale_performance.ScaleBenchmarkReport": ("spec_digest", "semantics_digest"),
    "codontrace.genesis.statistical_protocol.PairedComparisonResult": ("baseline_values_digest", "treatment_values_digest", "paired_seed_digest"),
    "codontrace.genesis.swarm_metrics.SwarmResilienceReport": ("perturbation_digest", "control_digest"),
}
for _path, _fields in _PHASE3_MAX_VALIDATION_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_PHASE2_FEATURE_GAP_DIGEST_FIELDS, *_PHASE3_MAX_VALIDATION_DIGEST_FIELDS))
)


_PLUGIN_SAFETY_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.plugins.PluginManifest": ("config_digest",),
    "codontrace.genesis.plugins.PluginValidationResult": ("plugin_digest",),
}
for _path, _fields in _PLUGIN_SAFETY_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_PLUGIN_SAFETY_DIGEST_FIELDS))
)

# Final Phase-B runtime/scientific evidence surfaces. These are linked into
# GenesisRunResult exports and EvidenceManifest; the digest fields are explicit
# record/artifact identities and never grant claims without ClaimGate review.
_PHASE_B_SCIENTIFIC_MATURITY_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.phase_b_scientific_maturity.PhaseBFeatureMaturityStatus": ("record_digest",),
    "codontrace.genesis.phase_b_scientific_maturity.DiscoveryEvent": ("world_digest", "candidate_behavior_digest", "baseline_d0_digest", "shadow_run_digest", "ablation_witness_digest", "source_package_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.AblationWitness": ("baseline_run_digest", "treatment_run_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.HeldoutEvaluationResult": ("source_run_digest", "lineage_digest", "world_digest", "partner_group_digest", "heldout_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.CollectiveSwarmEvidenceLadder": ("record_digest",),
    "codontrace.genesis.phase_b_scientific_maturity.OEEClaimEligibilityResult": ("novelty_baseline_digest", "heldout_learnability_digest", "stepping_stone_source_digest", "stepping_stone_target_digest", "negative_control_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.CurriculumEnvironmentRecord": ("parent_environment_digest", "task_spec_digest", "agent_transfer_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ScaleBenchmarkReport": ("checkpoint_digest", "resume_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.StatisticalClaimValidationResult": ("preregistered_metric_digest", "multiple_comparison_audit_digest", "negative_result_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.PluginValidationResult": ("config_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.ReleaseEvidencePackSample": ("phase1_runtime_maturity_digest", "discovery_digest", "ablation_digest", "generalization_digest", "oee_digest", "statistical_digest", "replay_bundle_digest", "claim_manifest_digest", "evidence_lineage_dag_digest", "record_digest"),
    "codontrace.genesis.phase_b_scientific_maturity.PhaseBScientificMaturityReport": ("source_result_digest", "phase1_runtime_maturity_digest", "record_digest"),
}
for _path, _fields in _PHASE_B_SCIENTIFIC_MATURITY_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_PHASE_B_SCIENTIFIC_MATURITY_DIGEST_FIELDS))
)

# Phase D multi-generation evidence surfaces. Digests identify measurement
# records; they do not grant OEE/instinct/intelligence claims.
_PHASE_D_MULTIGEN_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.multi_generation.OrganismCensusRecord": ("genome_digest",),
    "codontrace.genesis.multi_generation.FitnessTrajectory": ("run_digest",),
    "codontrace.genesis.multi_generation.InstinctAblationControl": (
        "treatment_run_digest",
        "control_run_digest",
    ),
    "codontrace.genesis.birth.IncipientOffspring": ("genome_digest",),
    "codontrace.genesis.birth.RecombinationRecord": (
        "parent_a_genome_digest",
        "parent_b_genome_digest",
        "child_genome_digest",
        "rng_digest",
    ),
    "codontrace.genesis.environment.DynamicEnvironmentObservation": (
        "environment_config_digest",
        "trajectory_digest",
    ),
    "codontrace.genesis.environment.EnvironmentReplayVerification": (
        "expected_digest",
        "observed_digest",
    ),
    "codontrace.genesis.memory.SignalActionLink": ("control_digest",),
    "codontrace.genesis.runtime_profiles.LifeLoopObservation": ("replay_digest",),
}
for _path, _fields in _PHASE_D_MULTIGEN_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_PHASE_D_MULTIGEN_DIGEST_FIELDS))
)

# Phase E capsule/memory/role/deme/plasticity protocol surfaces. Digests identify
# runtime observations; they do not grant collective-intelligence or plasticity claims.
_PHASE_E_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.phase_e.AvidaParityProtocolSpec": ("digest",),
    "codontrace.genesis.phase_e.PhaseEEvidencePack": ("run_digest", "digest"),
    "codontrace.genesis.phase_e.PhaseEObservation": ("replay_digest",),
    "codontrace.genesis.phase_e.PhenotypeTranscriptomeEvidence": ("capsule_digest", "digest"),
    "codontrace.genesis.phase_e.PlasticityProtocolSpec": ("digest",),
}
for _path, _fields in _PHASE_E_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

# Scientific-gaps 2026 surfaces (shadow / Logic-9 / payoff / Tokyo campaign).
_SCIENTIFIC_GAPS_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.empirical_systematics.EmpiricalSystematicsShadowRun": (
        "shadow_digest",
        "observed_digest",
        "digest",
    ),
    "codontrace.genesis.logic9.Logic9ReactionEvent": ("genome_digest",),
    "codontrace.genesis.logic9.Logic9ReactionPack": ("digest",),
    "codontrace.genesis.learning_payoff.CueActionPayoffRecord": (
        "run_digest",
        "ablation_run_digest",
        "digest",
    ),
    "codontrace.genesis.learning_payoff.LearningCausalPayoffPack": ("digest",),
    "codontrace.genesis.collective_deme.DemePayoffRecord": ("contribution_digest",),
    "codontrace.genesis.collective_deme.CollectiveDemePayoffPack": ("digest",),
    "codontrace.genesis.collective_deme.DemeDivisionOfLaborObservation": ("digest",),
    "codontrace.genesis.collective_deme.CollectiveDemeSeedRecord": (
        "pack_digest",
        "ledger_digest",
    ),
    "codontrace.genesis.collective_deme.GroupVsIndividualContrast": (
        "ledger_digest",
        "digest",
    ),
    "codontrace.genesis.collective_deme.CollectiveDemePayoffCampaign": ("digest",),
    "codontrace.genesis.benchmark_suite.PersistenceWindowSweepPoint": (
        "modes_digest",
        "tokyo_protocol_digest",
    ),
    "codontrace.genesis.benchmark_suite.ChannonAvidaModesShadowSuite": (
        "shadow_digest",
        "digest",
    ),
}
for _path, _fields in _SCIENTIFIC_GAPS_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys(
        (
            *NON_REPLAY_CRITICAL_DIGEST_CLASSES,
            "codontrace.genesis.phase_e.PhaseEObservation",
            "codontrace.genesis.tokyo_type1.TokyoType1StepResult",
            "codontrace.genesis.tokyo_type1.TokyoType1SeedRecord",
            "codontrace.genesis.logic9.Logic9ReactionEvent",
            "codontrace.genesis.learning_payoff.CueActionPayoffRecord",
            "codontrace.genesis.collective_deme.DemePayoffRecord",
            "codontrace.genesis.collective_deme.DemeDivisionOfLaborObservation",
            "codontrace.genesis.collective_deme.CollectiveDemeSeedRecord",
            "codontrace.genesis.collective_deme.GroupVsIndividualContrast",
            "codontrace.genesis.benchmark_suite.PersistenceWindowSweepPoint",
        )
    )
)

# Phase G named-materials / chemistry-effect surfaces. Digests identify runtime
# observations; they do not grant realistic-chemistry or wet-lab claims.
_PHASE_G_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.materials.MaterialsEvidencePack": ("run_digest", "digest"),
    "codontrace.genesis.materials.MaterialsObservation": (
        "materials_config_digest",
        "trajectory_digest",
        "replay_digest",
    ),
    "codontrace.genesis.materials.MaterialsReplayVerification": (
        "expected_digest",
        "observed_digest",
    ),
}
for _path, _fields in _PHASE_G_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

_CLOSED_LOOP_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.closed_loop_p6.MatchArmRecord": ("digest",),
    "codontrace.genesis.closed_loop_p6.SharedModifierRecord": ("digest",),
    "codontrace.genesis.closed_loop_hp_arm01.FrequencyClock": ("digest",),
    "codontrace.genesis.closed_loop_hp_arm01.ThreeArmCampaignReport": ("digest",),
    "codontrace.genesis.closed_loop_hp_arm01_confirm.SlowinskiSeedResult": ("digest",),
    "codontrace.genesis.closed_loop_hp_arm01_confirm.SlowinskiConfirmReport": (
        "design_digest",
        "document_digest",
        "digest",
    ),
    "codontrace.genesis.closed_loop_hp_arm01_demography_tune.DemographySeedResult": ("digest",),
    "codontrace.genesis.closed_loop_hp_arm01_demography_tune.DemographyCellReport": (
        "design_digest",
        "digest",
    ),
    "codontrace.genesis.closed_loop_hp_arm01_mating.MatingSeedResult": ("digest",),
    "codontrace.genesis.closed_loop_hp_arm01_mating.MatingConfirmReport": (
        "design_digest",
        "document_digest",
        "digest",
    ),
    "codontrace.genesis.closed_loop_hp_arm01_persistence.PersistenceSeedResult": ("digest",),
    "codontrace.genesis.closed_loop_hp_arm01_persistence.PersistenceConfirmReport": (
        "design_digest",
        "document_digest",
        "digest",
    ),
    "codontrace.genesis.closed_loop_hp_arm01_rq_earn.RQEarnReportStub": ("design_digest", "digest"),
    "codontrace.genesis.closed_loop_hp_arm01_rq_earn_confirm.RQEarnConfirmSeedResult": ("digest",),
    "codontrace.genesis.closed_loop_hp_arm01_rq_earn_confirm.RQEarnConfirmCampaignReport": (
        "design_digest",
        "document_digest",
        "digest",
    ),
    "codontrace.genesis.closed_loop_hp_arm01_selfing_hold.SelfingHoldSeedResult": (
        "digest",
        "baseline_series_digest",
    ),
    "codontrace.genesis.closed_loop_hp_arm01_selfing_hold.SelfingHoldConfirmReport": (
        "design_digest",
        "document_digest",
        "digest",
        "baseline_series_digest_campaign",
    ),
    "codontrace.genesis.closed_loop_hp_arm01_structural_rq.StructuralRQSeedResult": ("digest",),
    "codontrace.genesis.closed_loop_hp_arm01_structural_rq.StructuralRQCampaignReport": (
        "design_digest",
        "document_digest",
        "digest",
    ),
    "codontrace.genesis.closed_loop_hp_arm01_structural_rq_confirm.StructuralRQConfirmSeedResult": ("digest",),
    "codontrace.genesis.closed_loop_hp_arm01_structural_rq_confirm.StructuralRQConfirmCampaignReport": (
        "design_digest",
        "document_digest",
        "digest",
    ),
}
for _path, _fields in _CLOSED_LOOP_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys(
        (
            *NON_REPLAY_CRITICAL_DIGEST_CLASSES,
            *_CLOSED_LOOP_DIGEST_FIELDS,
        )
    )
)

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys(
        (
            *NON_REPLAY_CRITICAL_DIGEST_CLASSES,
            "codontrace.genesis.materials.MaterialsObservation",
            "codontrace.genesis.materials.MaterialsReplayVerification",
        )
    )
)


def build_replay_digest_class_policy(class_path: str) -> ReplayDigestClassPolicy:
    """Return the explicit replay/evidence policy for a digest-bearing class."""

    fields = _DIGEST_FIELDS_BY_CLASS[class_path]
    if class_path in STRICT_REPLAY_CRITICAL_DIGEST_CLASSES:
        return ReplayDigestClassPolicy(
            class_path=class_path,
            digest_fields=fields,
            replay_role="replay_critical",
            evidence_role="validated_artifact_or_gate_input",
            validation_mode="constructor_or_factory_must_validate_digest",
            rationale=(
                "This object can participate in replay identity, scientific claim gates, "
                "or artifact evidence. Caller-supplied digest values must be recomputed "
                "or rejected by construction/factory logic."
            ),
        )
    if class_path in NON_REPLAY_CRITICAL_DIGEST_CLASSES:
        return ReplayDigestClassPolicy(
            class_path=class_path,
            digest_fields=fields,
            replay_role="non_replay_critical",
            evidence_role="reference_or_summary_only_not_scientific_evidence",
            validation_mode="excluded_from_claim_granting_without_validated_artifact",
            rationale=(
                "Digest-like fields here are references, snapshots, summaries, or externally "
                "computed identifiers. They are explicitly not sufficient to grant scientific "
                "claims unless wrapped by a validated replay-critical artifact."
            ),
        )
    raise KeyError(f"No replay digest policy registered for {class_path}")


def replay_digest_class_policies() -> tuple[ReplayDigestClassPolicy, ...]:
    """Return all explicit digest-class policies in deterministic order."""

    paths = sorted((*STRICT_REPLAY_CRITICAL_DIGEST_CLASSES, *NON_REPLAY_CRITICAL_DIGEST_CLASSES))
    return tuple(build_replay_digest_class_policy(path) for path in paths)


def public_dataclass_digest_fields(class_obj: type[Any], class_path: str | None = None) -> tuple[str, ...]:
    """Return digest-like dataclass field names for a class object."""
    fields = getattr(class_obj, "__dataclass_fields__", {})
    return tuple(
        name for name in fields if not name.startswith("_") and (name == "digest" or "_digest" in name)
    )


# Registry keys kept for classes that moved; each maps to the class's current path.
_CLASS_PATH_ALIASES: dict[str, str] = {
    "codontrace.claimgate.adapters.esp32_bridge.STRDisparityResult":
        "codontrace.genesis.transferability.STRDisparityResult",
}


def resolve_class_path(class_path: str) -> type[Any]:
    """Import and return a class from its fully qualified path."""

    if "." not in class_path:
        raise ValueError(f"Invalid class path (no module separator): {class_path!r}")

    # Moved classes: resolve the old path to the new one without importing the
    # old module (it may be a module-side shim the engine must not load).
    class_path = _CLASS_PATH_ALIASES.get(class_path, class_path)
    module_name, _, class_name = class_path.rpartition(".")
    if not module_name or not class_name:
        raise ValueError(f"Invalid class path: {class_path!r}")

    module = import_module(module_name)
    cls = getattr(module, class_name)
    if not isclass(cls):
        raise TypeError(f"{class_path} does not resolve to a class")
    return cls


def codontrace_package_root() -> Path:
    """Return the filesystem root of the imported ``codontrace`` package."""

    import codontrace

    package_file = codontrace.__file__
    if package_file is None:
        raise FileNotFoundError("codontrace has no __file__; cannot scan digest dataclasses")
    return Path(package_file).resolve().parent


_TreeStamp = tuple[tuple[str, int, str], ...]
_DIGEST_PATH_CACHE: dict[Path, tuple[_TreeStamp, frozenset[str]]] = {}
_IMPORT_PACKAGE_CACHE: dict[
    tuple[str, ...], tuple[tuple[tuple[str, _TreeStamp], ...], tuple[str, ...]]
] = {}


def _python_tree_fingerprint(root: Path) -> _TreeStamp:
    """Sorted (relative path, byte length, blake2b hex digest) of ``*.py`` files under ``root``.

    The stamp is the process-cache key for the AST scan and the package walk,
    so a file added, removed, or rewritten under an otherwise unchanged root
    or ``__path__`` entry is a cache miss, including a same-size rewrite
    whose mtime does not change. The digest and length are taken from the
    raw file bytes, so the same bytes give the same stamp; a CRLF checkout
    of the same tree has different bytes and a different stamp (the stamp
    is an in-process key, never compared across machines). The 16-byte
    blake2b digest is a change fingerprint, not a security check.
    ``FULL_RESTORE`` files are skipped, matching
    ``public_digest_dataclass_paths``. A missing directory yields an
    empty stamp.
    """

    if not root.is_dir():
        return ()
    entries: list[tuple[str, int, str]] = []
    for path in root.rglob("*.py"):
        if path.is_file() and "FULL_RESTORE" not in path.name:
            data = path.read_bytes()
            digest = hashlib.blake2b(data, digest_size=16).hexdigest()
            entries.append((str(path.relative_to(root)), len(data), digest))
    return tuple(sorted(entries))


def public_digest_dataclass_paths(package_root: Path) -> set[str]:
    """AST-discover public dataclasses with a ``digest`` or ``*_digest`` field.

    ``package_root`` is the ``codontrace`` directory (the folder that contains
    ``__init__.py``). Raises ``FileNotFoundError`` if that tree contains no
    Python files, so a wrong path cannot produce an empty set and a silent pass.
    A successful scan is cached in this process for the resolved root together
    with the tree fingerprint (relative path, byte length, and blake2b digest
    of each ``*.py`` file). A copy is returned so callers cannot mutate the
    cache. Failed scans are not cached. A later change to the tree, including
    a same-size rewrite, is a cache miss.
    """

    root = package_root.resolve()
    stamp = _python_tree_fingerprint(root)
    cached = _DIGEST_PATH_CACHE.get(root)
    if cached is not None and cached[0] == stamp:
        return set(cached[1])
    files = [path for path in root.rglob("*.py") if path.is_file() and "FULL_RESTORE" not in path.name]
    if not files:
        raise FileNotFoundError(f"no Python files found under {root} for the public digest-class scan")
    paths: set[str] = set()
    for source in files:
        relative = source.relative_to(root)
        if source.name == "__init__.py":
            parts = relative.parent.parts
            module = "codontrace" + (("." + ".".join(parts)) if parts else "")
        else:
            module = "codontrace." + ".".join(relative.with_suffix("").parts)
        tree = ast.parse(source.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            is_dataclass = False
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Name) and decorator.id == "dataclass":
                    is_dataclass = True
                if isinstance(decorator, ast.Call):
                    fn = decorator.func
                    if isinstance(fn, ast.Name) and fn.id == "dataclass":
                        is_dataclass = True
                    if isinstance(fn, ast.Attribute) and fn.attr == "dataclass":
                        is_dataclass = True
            if not is_dataclass:
                continue
            digest_fields = [
                item.target.id
                for item in node.body
                if isinstance(item, ast.AnnAssign)
                and isinstance(item.target, ast.Name)
                and not item.target.id.startswith("_")
                and (item.target.id == "digest" or item.target.id.endswith("_digest"))
            ]
            if digest_fields:
                paths.add(f"{module}.{node.name}")
    _DIGEST_PATH_CACHE[root] = (stamp, frozenset(paths))
    return set(paths)


def _record_optional_import_error(module_name: str, exc: BaseException, records: list[str]) -> None:
    """Keep an explicit record of an optional-extra import failure, or re-raise."""

    missing = getattr(exc, "name", None)
    if isinstance(missing, str) and missing.startswith("codontrace"):
        raise exc
    record = f"optional_import_error:{module_name}:{type(exc).__name__}:{missing or exc}"
    if record not in records:
        records.append(record)


def import_codontrace_package() -> tuple[str, ...]:
    """Import every ``codontrace`` module so consumer digest registrations run.

    ``pkgutil.walk_packages`` ignores package import errors when ``onerror`` is
    omitted; this walk always supplies ``onerror`` and records the exception.
    An ``ImportError`` or ``ModuleNotFoundError`` whose missing name is a
    third-party (optional extra) dependency is recorded as
    ``optional_import_error:<module>:<exc_class>:<missing>`` and the walk
    continues. A missing ``codontrace.*`` module, or any other exception,
    is raised. Returned records are unique (a failing package can be seen
    both by the explicit import loop and by ``onerror``). A successful walk
    is cached in this process for the current ``codontrace.__path__`` together
    with the tree fingerprint of each path entry. A changed path, or a file
    added, removed, or rewritten under an unchanged path, is walked again,
    including a same-size rewrite whose mtime does not change.
    ``importlib.invalidate_caches`` runs on a miss so a newly written module
    is visible to the finders.
    """

    import codontrace

    cache_key = tuple(str(item) for item in codontrace.__path__)
    stamp = tuple((entry, _python_tree_fingerprint(Path(entry))) for entry in cache_key)
    cached = _IMPORT_PACKAGE_CACHE.get(cache_key)
    if cached is not None and cached[0] == stamp:
        return cached[1]
    invalidate_caches()

    records: list[str] = []

    def onerror(name: str) -> None:
        try:
            import_module(name)
        except (ImportError, ModuleNotFoundError) as exc:
            _record_optional_import_error(name, exc, records)
        # Other exceptions propagate: they are not optional-extra failures.

    prefix = codontrace.__name__ + "."
    for info in pkgutil.walk_packages(codontrace.__path__, prefix, onerror=onerror):
        if "FULL_RESTORE" in info.name:
            continue
        try:
            import_module(info.name)
        except (ImportError, ModuleNotFoundError) as exc:
            _record_optional_import_error(info.name, exc, records)
    result = tuple(dict.fromkeys(records))
    _IMPORT_PACKAGE_CACHE[cache_key] = (stamp, result)
    return result


def audit_replay_digest_policy_registry() -> tuple[str, ...]:
    """Validate that the explicit registry matches importable dataclass fields.

    Returns an empty tuple when the registry is complete. Each returned string is
    a deterministic human-readable audit finding. After the registered classes
    are checked, any public digest-bearing dataclass discovered by AST under
    the imported ``codontrace`` package but missing from the registry is
    reported as ``unregistered_digest_class:<class_path>``. The audit first
    calls ``import_codontrace_package()`` so consumer registration hooks have
    run; optional-extra import records are not findings.
    """

    import_codontrace_package()
    findings: list[str] = []
    all_paths = (*STRICT_REPLAY_CRITICAL_DIGEST_CLASSES, *NON_REPLAY_CRITICAL_DIGEST_CLASSES)
    if len(set(all_paths)) != len(all_paths):
        findings.append("duplicate_class_policy")
    registered = set(all_paths)
    for path in sorted(all_paths):
        try:
            cls = resolve_class_path(path)
        except Exception as exc:  # pragma: no cover - defensive audit branch
            findings.append(f"unresolvable:{path}:{exc.__class__.__name__}")
            continue
        actual = public_dataclass_digest_fields(cls, path)
        expected = _DIGEST_FIELDS_BY_CLASS.get(path)
        if actual != expected:
            findings.append(f"digest_field_mismatch:{path}:expected={expected}:actual={actual}")
        policy = build_replay_digest_class_policy(path)
        if policy.replay_critical and not hasattr(cls, "__post_init__"):
            findings.append(f"replay_critical_without_post_init:{path}")
    try:
        source_paths = public_digest_dataclass_paths(codontrace_package_root())
    except FileNotFoundError as exc:
        findings.append(f"digest_source_unreadable:{exc}")
    else:
        for path in sorted(source_paths - registered):
            findings.append(f"unregistered_digest_class:{path}")
    return tuple(findings)

# Integration integration/reference/evidence hardening surfaces.  These audit records
# are not claim-positive by themselves; they make package integrity, public API,
# runtime wiring, and evidence consistency replay-visible.
_PLAN_C_HARDENING_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.public_api_manifest.IntegrationPublicAPISymbol": ("schema_digest",),
    "codontrace.genesis.runtime_wiring_audit.RuntimeWiringFeature": ("record_digest",),
    "codontrace.genesis.evidence_consistency.EvidenceConsistencyIssue": ("record_digest",),
}
for _path, _fields in _PLAN_C_HARDENING_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_PLAN_C_HARDENING_DIGEST_FIELDS))
)

_CAUSAL_MECHANISM_HARDENING_DIGEST_FIELDS: tuple[str, ...] = (
    "codontrace.genesis.capsule_validation.CapsuleAblationPolicy",
    "codontrace.genesis.capsule_validation.CapsuleOutcomeWindow",
    "codontrace.genesis.capsule_validation.CapsuleDelayedOutcomeRecord",
    "codontrace.genesis.memory.SignalMemoryCausalLinkRecord",
    "codontrace.genesis.memory.SourceReputationMemory",
    "codontrace.genesis.birth.SkillCompressionAblationPolicy",
    "codontrace.genesis.birth.ChildOutcomeAuditRecord",
    "codontrace.genesis.role.RoleMechanicsPolicy",
    "codontrace.genesis.role.TerritoryMechanicsConfig",
    "codontrace.genesis.role.TerritoryDefenseRecord",
    "codontrace.genesis.collective_intelligence.CollectiveTaskNode",
    "codontrace.genesis.collective_intelligence.RoleDependencyEdge",
    "codontrace.genesis.collective_intelligence.CollectiveTaskGraph",
    "codontrace.genesis.collective_intelligence.JointTaskProgressRecord",
    "codontrace.genesis.collective_intelligence.RoleAblationProtocol",
    "codontrace.genesis.generalization.HeldoutPartnerEvaluationProtocol",
    "codontrace.genesis.generalization.HeldoutPartnerEvaluationRecord",
    "codontrace.genesis.contribution_ledger.MultiAgentContributionRecord",
    "codontrace.genesis.contribution_ledger.MultiAgentContributionLedger",
    "codontrace.genesis.intervention.CounterfactualReplayProtocol",
    "codontrace.genesis.intervention.CounterfactualReplayResult",
    "codontrace.genesis.open_endedness.OEEExtendedMetrics",
)
NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_CAUSAL_MECHANISM_HARDENING_DIGEST_FIELDS))
)
_CAUSAL_MECHANISM_HARDENING_DIGEST_FIELD_MAP: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.capsule_validation.CapsuleAblationPolicy": (),
    "codontrace.genesis.capsule_validation.CapsuleOutcomeWindow": (),
    "codontrace.genesis.capsule_validation.CapsuleDelayedOutcomeRecord": ("window_digest", "policy_digest", "compared_control_digest", "record_digest"),
    "codontrace.genesis.memory.SignalMemoryCausalLinkRecord": (
        "behavior_digest_before",
        "behavior_digest_after",
        "memory_record_digest",
        "action_record_digest",
        "control_digest",
        "record_digest",
    ),
    "codontrace.genesis.memory.SourceReputationMemory": (),
    "codontrace.genesis.birth.SkillCompressionAblationPolicy": (),
    "codontrace.genesis.birth.ChildOutcomeAuditRecord": ("compression_digest", "control_digest", "record_digest"),
    "codontrace.genesis.role.RoleMechanicsPolicy": (),
    "codontrace.genesis.role.TerritoryMechanicsConfig": (),
    "codontrace.genesis.role.TerritoryDefenseRecord": ("evidence_digest", "record_digest"),
    "codontrace.genesis.collective_intelligence.CollectiveTaskNode": (),
    "codontrace.genesis.collective_intelligence.RoleDependencyEdge": (),
    "codontrace.genesis.collective_intelligence.CollectiveTaskGraph": ("single_agent_baseline_digest",),
    "codontrace.genesis.collective_intelligence.JointTaskProgressRecord": ("graph_digest", "evidence_digest"),
    "codontrace.genesis.collective_intelligence.RoleAblationProtocol": (),
    "codontrace.genesis.generalization.HeldoutPartnerEvaluationProtocol": (),
    "codontrace.genesis.generalization.HeldoutPartnerEvaluationRecord": ("protocol_digest", "familiar_partner_digest", "unfamiliar_partner_digest", "record_digest"),
    "codontrace.genesis.contribution_ledger.MultiAgentContributionRecord": ("evidence_digest",),
    "codontrace.genesis.contribution_ledger.MultiAgentContributionLedger": (),
    "codontrace.genesis.intervention.CounterfactualReplayProtocol": ("base_replay_digest",),
    "codontrace.genesis.intervention.CounterfactualReplayResult": ("protocol_digest", "base_replay_digest", "counterfactual_replay_digest", "intervention_manifest_digest", "record_digest"),
    "codontrace.genesis.open_endedness.OEEExtendedMetrics": ("baseline_digest", "negative_control_digest", "record_digest"),
}
for _path, _fields in _CAUSAL_MECHANISM_HARDENING_DIGEST_FIELD_MAP.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields
# Only dataclasses with public digest-like fields belong in replay policy sweeps.
# Digest-capable pure policy/config objects with no *_digest field stay importable
# and deterministic via .digest(), but are not part of the dataclass digest-field
# registry used by the strict sweep.
_CAUSAL_MECHANISM_POLICY_ONLY_CLASSES = {
    "codontrace.genesis.capsule_validation.CapsuleAblationPolicy",
    "codontrace.genesis.capsule_validation.CapsuleOutcomeWindow",
    "codontrace.genesis.birth.SkillCompressionAblationPolicy",
    "codontrace.genesis.role.RoleMechanicsPolicy",
    "codontrace.genesis.role.TerritoryMechanicsConfig",
    "codontrace.genesis.collective_intelligence.CollectiveTaskNode",
    "codontrace.genesis.collective_intelligence.RoleDependencyEdge",
    "codontrace.genesis.collective_intelligence.RoleAblationProtocol",
    "codontrace.genesis.generalization.HeldoutPartnerEvaluationProtocol",
    "codontrace.genesis.memory.SourceReputationMemory",
    "codontrace.genesis.contribution_ledger.MultiAgentContributionLedger",
}
NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    path for path in NON_REPLAY_CRITICAL_DIGEST_CLASSES if path not in _CAUSAL_MECHANISM_POLICY_ONLY_CLASSES
)
for _path in _CAUSAL_MECHANISM_POLICY_ONLY_CLASSES:
    _DIGEST_FIELDS_BY_CLASS.pop(_path, None)

# Phase H–L measurement objects, literature RAG, and hard experiment 01.
# Digests identify runtime observations / corpus rows. They do not grant
# intelligence, collective_intelligence, AGI, tokyo_type1_passed, or
# avida_replacement claims.
_MEASUREMENT_PAPER_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.hard_experiment_01.HardExperiment01ArmRecord": (
        "spec_digest",
        "result_digest",
    ),
    "codontrace.genesis.hard_experiment_01.HardExperiment01ReplayRecord": (
        "spec_digest",
        "result_digest",
    ),
    "codontrace.genesis.hard_experiment_01.HardExperiment01DoseRecord": (
        "spec_digest",
        "result_digest",
    ),
    "codontrace.genesis.hard_experiment_01.HardExperiment01Campaign": (
        "replay_spec_digest",
        "replay_result_digest",
        "digest",
        "prereg_digest",
        "protocol_digest",
        "claim_gate_decision_digest",
    ),
    "codontrace.genesis.phase_h.CollectiveIntelligenceCandidateChecklist": ("digest",),
    "codontrace.genesis.phase_h.CommunicationAblationCampaign": ("digest",),
    "codontrace.genesis.phase_h.GroupVsIndividualEffectSize": ("digest",),
    "codontrace.genesis.phase_h.TaskSwitchingCostConfig": ("digest",),
    "codontrace.genesis.phase_h.TaskSwitchingDoLObservation": ("digest",),
    "codontrace.genesis.phase_i.EarnedCandidateFlags": ("digest",),
    "codontrace.genesis.phase_i.EvolvedDivisionOfLaborCampaign": ("digest",),
    "codontrace.genesis.phase_i.ExportOfFitnessObservation": ("digest",),
    "codontrace.genesis.phase_i.HeldoutUnfamiliarPartnerCampaign": ("digest",),
    "codontrace.genesis.phase_i.HeldoutUnfamiliarPartnerSeedRecord": (
        "familiar_digest",
        "unfamiliar_digest",
    ),
    "codontrace.genesis.phase_i.MlsEvolutionaryOutcomeCampaign": ("digest",),
    "codontrace.genesis.phase_j.CampaignReplayCapture": ("observed_digest", "digest"),
    "codontrace.genesis.phase_j.CampaignReplaySpec": ("digest",),
    "codontrace.genesis.phase_j.DigestReplayVerification": ("replay_digests", "digest"),
    "codontrace.genesis.phase_j.PriceEquationCovarianceCampaign": ("digest",),
    "codontrace.genesis.phase_j.PriceEquationPartition": ("digest",),
    "codontrace.genesis.phase_j.ReplayVerifiedCiCandidatePack": ("digest",),
    "codontrace.genesis.phase_k.ConflictSuppressionObservation": ("digest",),
    "codontrace.genesis.phase_k.EvolvedCoordinationCampaign": ("digest",),
    "codontrace.genesis.phase_k.GoldsbyCpuDelayCampaign": ("digest",),
    "codontrace.genesis.phase_k.MultiGenerationPriceCampaign": ("digest",),
    "codontrace.genesis.phase_k.MultiGenerationPricePartition": ("digest",),
    "codontrace.genesis.phase_l.CoordinationAblationEvidence": (
        "source_digest",
        "digest",
    ),
    "codontrace.genesis.phase_l.GoldsbyAlignedSpecialistCampaign": ("digest",),
    "codontrace.genesis.phase_l.OrganismMessagingFidelityCampaign": ("digest",),
    "codontrace.genesis.rag.retriever.ResearchDocument": ("digest",),
    "codontrace.genesis.rag.retriever.SearchResult": ("corpus_digest", "digest"),
}
for _path, _fields in _MEASUREMENT_PAPER_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_MEASUREMENT_PAPER_DIGEST_FIELDS))
)

# Wave 2 standalone ClaimGate auditor. Bundle/report digests identify an
# evidence grade. They do not grant intelligence, collective_intelligence,
# AGI, tokyo_type1_passed, or avida_replacement, and they are not engine
# replay identity.
_CLAIMGATE_STANDALONE_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.claimgate.auditor.ClaimAuditReport": ("digest",),
    "codontrace.claimgate.schema.ClaimgateBundle": (
        "config_digest",
        "preregistration_digest",
    ),
}
for _path, _fields in _CLAIMGATE_STANDALONE_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_CLAIMGATE_STANDALONE_DIGEST_FIELDS))
)

# ILW public digest dataclasses (pilot/campaign/smoke/exploratory reports and
# chain records). Digests identify integrated-run artifacts; they do not grant
# intelligence, collective_intelligence, AGI, tokyo_type1_passed, or
# avida_replacement, and they are not engine replay-identity pins A–E.
_ILW_PUBLIC_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.ilw.campaign.CampaignCellResult": ("final_digest",),
    "codontrace.genesis.ilw.chain_runtime.CapsuleRecord": (
        "payload_digest",
        "provenance_digest",
    ),
    "codontrace.genesis.ilw.chain_runtime.IlwOrganism": ("genome_digest",),
    "codontrace.genesis.ilw.exploratory.CapsuleGenealNode": (
        "payload_digest",
        "provenance_digest",
    ),
    "codontrace.genesis.ilw.exploratory.Ilw6ExploratoryReport": (
        "world_spec_digest",
        "final_digest",
    ),
    "codontrace.genesis.ilw.exploratory.OrganismPhyloNode": (
        "genome_digest",
        "parent_genome_digest",
        "mutation_digest",
    ),
    "codontrace.genesis.ilw.exploratory.PhyloJoinRow": (
        "genome_digest",
        "payload_digest",
    ),
    "codontrace.genesis.ilw.integrated_smoke.IlwSmokeReport": (
        "primary_final_digest",
        "replay_final_digest",
    ),
    "codontrace.genesis.ilw.pilot.PilotCampaignReport": (
        "design_digest",
        "document_digest",
    ),
    "codontrace.genesis.ilw.pilot.SeedPilotResult": (
        "primary_final_digest",
        "replay_final_digest",
        "world_spec_digest",
    ),
}
for _path, _fields in _ILW_PUBLIC_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_ILW_PUBLIC_DIGEST_FIELDS))
)

# HARD_EXPERIMENT_02 / HARD_EXPERIMENT_03 public digest dataclasses.
# Digests identify observational campaign / signal artifacts. They do not grant
# intelligence, collective_intelligence, AGI, tokyo_type1_passed, or
# avida_replacement, and they are not engine replay-identity pins A–E.
_HE02_HE03_PUBLIC_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.food_patch_signal.FoodPatchSignalRecord": ("payload_digest",),
    "codontrace.genesis.hard_experiment_02.HardExperiment02ArmRecord": (
        "result_digest",
        "spec_digest",
    ),
    "codontrace.genesis.hard_experiment_02.HardExperiment02Campaign": (
        "prereg_digest",
        "protocol_digest",
        "digest",
    ),
    "codontrace.genesis.hard_experiment_03.HardExperiment03ArmRecord": (
        "result_digest",
        "spec_digest",
    ),
    "codontrace.genesis.hard_experiment_03.HardExperiment03Campaign": (
        "prereg_digest",
        "protocol_digest",
        "digest",
    ),
    "codontrace.genesis.isolation_assay.IsolationAssayResult": ("digest",),
}
for _path, _fields in _HE02_HE03_PUBLIC_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_HE02_HE03_PUBLIC_DIGEST_FIELDS))
)

# Open-ended discovery ClaimGate pipeline (waves الف–د) public digest dataclasses.
# Digests identify audit/campaign artifacts. They do not grant intelligence,
# collective_intelligence, AGI, tokyo_type1_passed, or avida_replacement, and
# they are not engine replay-identity pins A–E.
_OPEN_ENDED_DISCOVERY_PUBLIC_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.discovery_campaign.DiscoveryCampaignReport": (
        "protocol_digest",
        "archive_digest",
    ),
    "codontrace.genesis.discovery_witness.DiscoveryAuditReport": (
        "candidate_digest",
        "replay_digest",
        "protocol_digest",
    ),
    "codontrace.genesis.discovery_witness.NegativeControlResult": ("candidate_digest",),
    "codontrace.genesis.novelty_proposer.ArchiveSummary": ("archive_digest",),
}
for _path, _fields in _OPEN_ENDED_DISCOVERY_PUBLIC_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_OPEN_ENDED_DISCOVERY_PUBLIC_DIGEST_FIELDS))
)

# Discovery-wire + ESP32 Moj-ه public digest dataclasses (post waves الف–د).
# Digests identify wire/audit/STR records. They do not grant intelligence,
# collective_intelligence, AGI, tokyo_type1_passed, avida_replacement, or a
# completed physical robot campaign. Pins A–E unchanged when discovery_wire is off.
_DISCOVERY_WIRE_ESP32_PUBLIC_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.qd_search.DiscoveryWireEvent": (
        "candidate_digest",
        "audit_digest",
    ),
    "codontrace.genesis.transferability.STRDisparityResult": ("record_digest",),
    # Alias: the class moved from the ClaimGate device adapter module, which
    # still re-exports it. Callers that audit the old path keep the same policy.
    "codontrace.claimgate.adapters.esp32_bridge.STRDisparityResult": ("record_digest",),
}
for _path, _fields in _DISCOVERY_WIRE_ESP32_PUBLIC_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys(
        (*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_DISCOVERY_WIRE_ESP32_PUBLIC_DIGEST_FIELDS)
    )
)

# Host–parasite ClaimGate-port public digest dataclasses (Waves 3–6). Digests
# identify campaign/cell/arm/journal artifacts on the DomainProfile port. They
# do not grant clinical, SaMD, wet-lab, intelligence, AGI, tokyo_type1_passed,
# or avida_replacement claims. Genesis engine.py and BAIC pins A–E unchanged.
_HOST_PARASITE_PUBLIC_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    "codontrace.genesis.host_parasite_ard_fsd_transition.TransitionSlice": ("slice_digest",),
    "codontrace.genesis.host_parasite_attach_registry.JournalAttachRegistryPacket": (
        "registry_digest",
    ),
    "codontrace.genesis.host_parasite_contingency.ContingencySeedOutcome": ("seed_digest",),
    "codontrace.genesis.host_parasite_continuum.ContinuumCellResult": ("cell_digest",),
    "codontrace.genesis.host_parasite_cornish.CornishCampaignResult": (
        "preregistration_digest",
    ),
    "codontrace.genesis.host_parasite_cornish_sequential.SequentialCornishResult": (
        "preregistration_digest",
    ),
    "codontrace.genesis.host_parasite_cornish_sequential.SequentialStepOutcome": (
        "step_digest",
    ),
    "codontrace.genesis.host_parasite_entropy_contingency_bridge.EntropyContingencyBridgeResult": (
        "seed_digests_are_distinct",
        "campaign_digest",
    ),
    "codontrace.genesis.host_parasite_entropy_contingency_bridge.EntropyContingencySeedOutcome": (
        "entropy_campaign_digest",
        "contingency_campaign_digest",
        "seed_digest",
    ),
    "codontrace.genesis.host_parasite_factorial.FactorialCellResult": ("campaign_digest", "arm_digests"),
    "codontrace.genesis.host_parasite_genome_factorial.GenomeFactorialCell": (
        "host_genome_digest",
        "parasite_genome_digest",
        "cell_digest",
    ),
    "codontrace.genesis.host_parasite_genome_zaman.DualGenomeSummary": (
        "host_genome_digest",
        "parasite_genome_digest",
        "host_digest_trajectory",
        "parasite_digest_trajectory",
        "parasite_schedule_digest",
    ),
    "codontrace.genesis.host_parasite_genome_zaman.GenomeZamanCampaignResult": (
        "repertoire_campaign_digest",
    ),
    "codontrace.genesis.host_parasite_he_hp_refresh.HeHpLockedDigestRefreshNote": (
        "locked_digest",
        "refresh_digest",
    ),
    "codontrace.genesis.host_parasite_hgt.HgtArmOutcome": (
        "transfer_digest",
        "host_genome_digest",
        "parasite_genome_digest",
    ),
    "codontrace.genesis.host_parasite_mode_contrast.ModeArmOutcome": ("mode_digest",),
    "codontrace.genesis.host_parasite_mutator.MutatorArmOutcome": ("arm_digest",),
    "codontrace.genesis.host_parasite_price_caution.PriceCautionResult": ("summary_digest",),
    "codontrace.genesis.host_parasite_resource_dynamics.ResourceDynamicsCell": (
        "cell_digest",
    ),
    "codontrace.genesis.host_parasite_task_gene.TaskGeneMapResult": (
        "host_genome_digest",
        "map_digest",
    ),
    "codontrace.genesis.host_parasite_task_gene.TaskGeneWindow": ("window_digest",),
    "codontrace.genesis.host_parasite_virulence_quality.VirulenceArmOutcome": ("arm_digest",),
    "codontrace.genesis.host_parasite_wave6_smoke.Wave6JournalSmokeResult": ("campaign_digests", "smoke_digest"),
    "codontrace.genesis.host_parasite_cell_microbe_hard_campaigns.CellMicrobeHardCampaignPack": (
        "pack_digest",
    ),
    "codontrace.genesis.host_parasite_sim_fidelity_campaigns.SimFidelityPack": (
        "pack_digest",
    ),
    "codontrace.genesis.host_parasite_type2_rq.Type2RQTrial": (
        "matrix_digest",
        "trial_digest",
    ),
    "codontrace.genesis.host_parasite_type3_rare_lock.Type3RareLockTrial": (
        "matrix_digest",
        "trial_digest",
    ),
}
for _path, _fields in _HOST_PARASITE_PUBLIC_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields

NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys(
        (*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_HOST_PARASITE_PUBLIC_DIGEST_FIELDS)
    )
)

_CI_PUBLIC_DIGEST_FIELDS: dict[str, tuple[str, ...]] = {
    'codontrace.contracts.life_loop_events.AblationArmEvent': ('digest',),
    'codontrace.contracts.life_loop_events.AttachmentEvent': ('digest',),
    'codontrace.contracts.life_loop_events.BirthAttachEvent': ('digest',),
    'codontrace.contracts.life_loop_events.ContactEvent': ('digest',),
    'codontrace.contracts.life_loop_events.EnergyCouplingEvent': ('digest',),
    'codontrace.contracts.life_loop_events.LifeLoopEventEnvelope': ('parent_digest', 'digest'),
    'codontrace.contracts.life_loop_events.PopulationRegistryEvent': ('digest',),
    'codontrace.contracts.life_loop_events.ScheduleLockEvent': ('digest',),
    'codontrace.genesis.host_parasite_analytics.ContinuumCellResult': ('meter_digest', 'world_digest', 'cell_digest'),
    'codontrace.genesis.host_parasite_analytics.ContinuumFactorialResult': ('digest',),
    'codontrace.genesis.host_parasite_analytics.DidCellResult': ('meter_digest', 'world_digest', 'cell_digest'),
    'codontrace.genesis.host_parasite_analytics.DidInterventionContrast': ('digest',),
    'codontrace.genesis.host_parasite_analytics.FrontDoorCellResult': ('meter_digest', 'world_digest', 'cell_digest'),
    'codontrace.genesis.host_parasite_analytics.FrontDoorMediationContrast': ('digest',),
    'codontrace.genesis.host_parasite_analytics.InterventionArmResult': ('meter_digest', 'world_digest', 'arm_digest'),
    'codontrace.genesis.host_parasite_analytics.InterventionContrastResult': ('digest',),
    'codontrace.genesis.host_parasite_analytics.ReciprocalObservationalContrast': ('digest',),
    'codontrace.genesis.host_parasite_calibration.CalibrationOutcome': ('observed_digest', 'target_digest', 'digest'),
    'codontrace.genesis.host_parasite_calibration.CalibrationReport': ('digest',),
    'codontrace.genesis.host_parasite_calibration.CalibrationTarget': ('digest',),
    'codontrace.genesis.host_parasite_metrics.HostParasiteMetricSummary': ('meter_digest', 'prereg_digest', 'digest'),
    'codontrace.genesis.host_parasite_metrics.HostParasitePreregSpec': ('digest',),
    'codontrace.genesis.host_parasite_metrics.SeedPlanSpec': ('digest',),
    'codontrace.genesis.host_parasite_world.HostParasiteProfile': ('digest',),
    'codontrace.genesis.host_parasite_world.LockedDigestAdapterRecord': ('locked_digest', 'adapter_digest'),
    'codontrace.life_loop.ablation_template.AblationApplyRecord': ('before_digest', 'after_digest', 'digest'),
    'codontrace.life_loop.ablation_template.AblationAttemptCensus': ('digest',),
    'codontrace.life_loop.ablation_template.AblationTemplate': ('digest',),
    'codontrace.life_loop.allele_association.AlleleAssociationResult': ('digest',),
    'codontrace.life_loop.allele_association.AlleleAssociationScore': ('digest',),
    'codontrace.life_loop.attachment.AttachmentBook': ('digest',),
    'codontrace.life_loop.attachment.AttachmentSlot': ('digest',),
    'codontrace.life_loop.conformal_bands.ConformalBandResult': ('digest',),
    'codontrace.life_loop.contact.ContactAttemptCensus': ('digest',),
    'codontrace.life_loop.contact.ContactTransferPolicy': ('digest',),
    'codontrace.life_loop.energy_coupling.EnergyCoupling': ('digest',),
    'codontrace.life_loop.energy_coupling.EnergyTransferLedgerEntry': ('digest',),
    'codontrace.life_loop.ess_invasion.EssInvasionResult': ('digest',),
    'codontrace.life_loop.ess_invasion.InvasionScore': ('digest',),
    'codontrace.life_loop.farm_orchestrator.FarmApplyRecord': ('ablation_record_digest', 'schedule_record_digest', 'state_digest', 'digest'),
    'codontrace.life_loop.farm_orchestrator.FarmPlan': ('digest',),
    'codontrace.life_loop.hook_meters.HookMeterSnapshot': ('digest',),
    'codontrace.life_loop.info_geometry.InfoGeometryContrast': ('digest',),
    'codontrace.life_loop.inherit_attached.InheritAttachedPolicy': ('digest',),
    'codontrace.life_loop.inherit_attached.InheritAttemptCensus': ('digest',),
    'codontrace.life_loop.mapper_cover.MapperCoverSnapshot': ('digest',),
    'codontrace.life_loop.match_rules.MatchRuleSpec': ('digest',),
    'codontrace.life_loop.persistent_entropy.PersistentEntropySnapshot': ('digest',),
    'codontrace.life_loop.phenotype.PhenotypeMap': ('digest',),
    'codontrace.life_loop.phenotype.PhenotypeRecord': ('digest',),
    'codontrace.life_loop.populations.PopulationRecord': ('digest',),
    'codontrace.life_loop.populations.PopulationRegistry': ('digest',),
    'codontrace.life_loop.schedule_lock.ScheduleLock': ('digest',),
    'codontrace.life_loop.schedule_lock.ScheduleLockApplyRecord': ('state_digest', 'digest'),
    'codontrace.life_loop.schedule_lock.ScheduleLockAttemptCensus': ('digest',),
    'codontrace.life_loop.schedule_lock.ScheduleLockState': ('digest',),
    'codontrace.life_loop.skyline_proxy.SkylineSeries': ('digest',),
    'codontrace.life_loop.skyline_proxy.SkylineWindow': ('digest',),
    'codontrace.life_loop.sparse_recovery.SparseCoefficient': ('digest',),
    'codontrace.life_loop.sparse_recovery.SparseRecoveryResult': ('digest',),
    'codontrace.life_loop.spectral_structure.SpectralStructureSnapshot': ('digest',),
    'codontrace.life_loop.time_shift_assay.CohortRevision': ('replacement_digest',),
    'codontrace.life_loop.time_shift_assay.CohortSnapshot': ('digest',),
    'codontrace.life_loop.time_shift_assay.TimeShiftPanel': ('digest',),
    'codontrace.life_loop.topology_meters.TopologyMeterSnapshot': ('digest',),
    'codontrace.life_loop.transfer_entropy.TransferEntropyResult': ('digest',),
}
for _path, _fields in _CI_PUBLIC_DIGEST_FIELDS.items():
    _DIGEST_FIELDS_BY_CLASS[_path] = _fields
NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(
    dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, *_CI_PUBLIC_DIGEST_FIELDS))
)


# Keep policy declarations independent of import order. Resolve classes only
# in the explicit audit so a stale field fails instead of repairing itself.
def register_noncritical_digest_class(cls: type[Any]) -> None:
    """Register inspected public digest fields from an optional consuming layer."""
    global NON_REPLAY_CRITICAL_DIGEST_CLASSES
    path = f"{cls.__module__}.{cls.__qualname__}"
    fields = public_dataclass_digest_fields(cls, path)
    existing = _DIGEST_FIELDS_BY_CLASS.get(path)
    if existing is not None and existing != fields:
        raise ConfigurationError(f"Conflicting digest contract for {path}.")
    _DIGEST_FIELDS_BY_CLASS[path] = fields
    NON_REPLAY_CRITICAL_DIGEST_CLASSES = tuple(dict.fromkeys((*NON_REPLAY_CRITICAL_DIGEST_CLASSES, path)))

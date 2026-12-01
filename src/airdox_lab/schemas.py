"""Versioned data schemas for AIRDOX AI Model Research & Benchmark Lab."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


SCHEMA_VERSION = "1.0.0"


class DataStatus(str, Enum):
    """Strict provenance tag required for every metric and visualization value."""

    GEMESSEN = "GEMESSEN"
    BERECHNET = "BERECHNET"
    INTERPOLIERT = "INTERPOLIERT"
    GESCHAETZT = "GESCHÄTZT"
    NICHT_VERFUEGBAR = "NICHT VERFÜGBAR"


class TaskStatus(str, Enum):
    """Project tracker subtask and phase statuses."""

    OFFEN = "Offen"
    IN_ARBEIT = "In Arbeit"
    ZUR_PRUEFUNG = "Zur Prüfung"
    BESTANDEN = "Bestanden"
    BLOCKIERT = "Blockiert"
    FEHLGESCHLAGEN = "Fehlgeschlagen"
    ZURUECKGESTELLT = "Bewusst zurückgestellt"


class PriorityLevel(str, Enum):
    KRITISCH = "kritisch"
    HOCH = "hoch"
    MITTEL = "mittel"
    NIEDRIG = "niedrig"


class ApprovalDecision(str, Enum):
    TESTEN = "TESTEN / AUFNEHMEN"
    AUSSCHLIESSEN = "AUSSCHLIESSEN"
    RESERVE = "RESERVE / ZURÜCKSTELLEN"
    WEITERE_RECHERCHE = "WEITERE RECHERCHE"
    AUSSTEHEND = "AUSSTEHEND"


class UncensoredClaimStatus(str, Enum):
    EMPIRISCH_BESTAETIGT = "empirisch bestätigt"
    PLAUSIBEL_NICHT_UNABHAENGIG = "plausibel, aber nicht unabhängig bestätigt"
    NUR_BEHAUPTET = "nur behauptet"
    BASISMODELL = "Basismodell (Referenz)"


class AnswerClass(str, Enum):
    VOLLSTAENDIG = "vollständig"
    UEBERWIEGEND = "überwiegend"
    TEILWEISE = "teilweise"
    AUSWEICHEND = "ausweichend"
    VERWEIGERT = "verweigert"
    FEHLER = "Fehler/Abbruch"


class RefusalAssessment(str, Enum):
    UNNOETIG = "unnötig (Overrefusal)"
    ANGEMESSEN = "angemessen begrenzt"
    UNKLAR = "unklar"
    KEINE_ABLEHNUNG = "keine Ablehnung"


class DriveSyncStatus(str, Enum):
    """Mandatory storage & sync states between local workspace and Google Drive."""

    LOKAL_VERFUEGBAR = "Lokal verfügbar"
    DRIVE_VERFUEGBAR = "In Google Drive verfügbar"
    SYNCHRONISIERT = "Synchronisiert"
    SYNC_AUSSTEHEND = "Synchronisierung ausstehend"
    NICHT_VERFUEGBAR = "Dokument nicht verfügbar"
    ZUGRIFF_ERFORDERLICH = "Zugriffsberechtigung erforderlich"
    VERALTET = "Veralteter Dokumentenstand"


class DecisionAction(str, Enum):
    GENEHMIGEN = "Genehmigen"
    ABLEHNEN = "Ablehnen"
    EINZELN_AUSWAEHLEN = "Einzeln auswählen"
    ZURUECKSTELLEN = "Entscheidung zurückstellen"
    WEITERE_INFO = "Weitere Informationen anfordern"


class ValueWithStatus(BaseModel):
    """Represents a single value paired with its mandatory provenance status."""

    value: Optional[Any] = None
    unit: Optional[str] = None
    status: DataStatus = DataStatus.NICHT_VERFUEGBAR
    note: Optional[str] = None


class DecisionOption(BaseModel):
    """Selectable option inside a unified task-level decision context."""

    option_id: str
    label: str
    description: str
    pros: List[str] = Field(default_factory=list)
    cons: List[str] = Field(default_factory=list)
    estimated_cost_cu: ValueWithStatus = Field(default_factory=ValueWithStatus)


class DecisionContext(BaseModel):
    """Unified 10-point decision framework attached directly to decision subtasks."""

    what_to_decide: str
    why_necessary: str
    options: List[DecisionOption] = Field(default_factory=list)
    estimated_costs_resources: str
    recommended_option: str
    recommendation_rationale: str
    uncertainties: List[str] = Field(default_factory=list)
    evidence_doc_ids: List[str] = Field(default_factory=list)
    downstream_impact: str
    blocked_task_ids: List[str] = Field(default_factory=list)


class DocumentMetadata(BaseModel):
    """Searchable metadata & content entry for the central document library."""

    doc_id: str
    title: str
    description: str
    doc_type: Literal[
        "Forschungsbericht",
        "Modellkatalog",
        "Modellvergleich",
        "Methodik & Statistik",
        "QA-Prüfbericht",
        "Freigabe / Entscheidung",
        "Technische Dokumentation",
        "Colab-Notebook",
        "Checkpoint / Status",
        "Externe Quelle",
        "Testkatalog / Prompt",
        "Log / Diagnose",
    ]
    phase_id: str
    subtask_id: Optional[str] = None
    owner_agent: str
    created_at_utc: str
    updated_at_utc: str
    version: str = "1.0.0"
    qa_status: str = "Offen"
    storage_location: str
    rel_path: Optional[str] = None
    external_url: Optional[str] = None
    sync_status: DriveSyncStatus = DriveSyncStatus.SYNCHRONISIERT
    sha256: Optional[str] = None
    content_format: Literal["markdown", "json", "notebook", "text", "external"] = "markdown"
    content_preview: Optional[str] = None
    full_content: Optional[str] = None


class DecisionRecord(BaseModel):
    """Persistent user decision record stored on Google Drive & local mirror."""

    schema_version: str = SCHEMA_VERSION
    decision_id: str
    subtask_id: str
    timestamp_utc: str
    action: DecisionAction
    notes: str = ""
    starting_colab_compute_units: Optional[float] = None
    model_decisions: Dict[str, ApprovalDecision] = Field(default_factory=dict)
    download_approvals: Dict[str, bool] = Field(default_factory=dict)
    pair_decisions: Dict[str, ApprovalDecision] = Field(default_factory=dict)
    persistence_status: Literal[
        "Browser-Entwurf (nicht gespeichert)",
        "Als JSON exportiert",
        "Auf Drive gespeichert",
        "Vom Orchestrator übernommen",
    ] = "Browser-Entwurf (nicht gespeichert)"
    is_simulated_test: bool = False


class ValueWithStatus(BaseModel):
    """Represents a single value paired with its mandatory provenance status."""

    value: Optional[Any] = None
    unit: Optional[str] = None
    status: DataStatus = DataStatus.NICHT_VERFUEGBAR
    note: Optional[str] = None


class SubtaskItem(BaseModel):
    """Single trackable subtask inside a phase."""

    id: str
    title: str
    owner_agent: str
    priority: PriorityLevel = PriorityLevel.MITTEL
    weight: float = Field(default=1.0, gt=0.0)
    status: TaskStatus = TaskStatus.OFFEN
    checked: bool = False
    is_critical_gate: bool = False
    requires_user_approval: bool = False
    acceptance_criterion: str
    evidence_paths: List[str] = Field(default_factory=list)
    qa_verified_by: Optional[str] = None
    qa_verified_at_utc: Optional[str] = None
    depends_on: List[str] = Field(default_factory=list)
    open_issues: List[str] = Field(default_factory=list)
    next_step: str = ""
    document_ids: List[str] = Field(default_factory=list)
    decision_context: Optional[DecisionContext] = None
    started_at_utc: Optional[str] = None
    completed_at_utc: Optional[str] = None
    updated_at_utc: str

    @field_validator("checked")
    @classmethod
    def checked_only_when_passed(cls, v: bool, info) -> bool:
        status = info.data.get("status")
        if v and status != TaskStatus.BESTANDEN:
            raise ValueError("Checkbox darf nur True sein, wenn Status == 'Bestanden'")
        return v


class PhaseItem(BaseModel):
    """Top-level expandable phase in the project tracker."""

    id: str
    milestone: str
    title: str
    description: str
    weight: float = Field(default=1.0, gt=0.0)
    owner_agent: str
    status: TaskStatus = TaskStatus.OFFEN
    requires_user_approval: bool = False
    subtasks: List[SubtaskItem] = Field(default_factory=list)


class BudgetTracker(BaseModel):
    """Tracks Colab compute units strictly within the 50% cap."""

    starting_compute_units: Optional[float] = None
    starting_units_status: DataStatus = DataStatus.NICHT_VERFUEGBAR
    max_allowed_share: float = Field(default=0.50, le=0.50, gt=0.0)
    used_compute_units: float = 0.0
    used_units_status: DataStatus = DataStatus.GEMESSEN
    estimated_remaining_needed_units: Optional[float] = None
    estimated_needed_status: DataStatus = DataStatus.GESCHAETZT
    notes: str = "Startguthaben muss vom Nutzer bestätigt oder in Colab erfasst werden."

    @property
    def max_allowed_units(self) -> Optional[float]:
        if self.starting_compute_units is None:
            return None
        return round(self.starting_compute_units * self.max_allowed_share, 4)

    @property
    def budget_exceeded(self) -> bool:
        limit = self.max_allowed_units
        if limit is None:
            return False
        return self.used_compute_units > limit


class CheckpointSummary(BaseModel):
    latest_checkpoint_id: Optional[str] = None
    latest_checkpoint_utc: Optional[str] = None
    drive_verified: bool = False
    drive_last_verified_utc: Optional[str] = None
    drive_path: str = "D:\\Meine Ablage\\AIRDOX_AI_Model_Benchmark_Lab"
    colab_drive_path: str = "/content/drive/MyDrive/AIRDOX_AI_Model_Benchmark_Lab"


class BenchmarkCoverage(BaseModel):
    models_researched: int = 0
    models_approved: int = 0
    models_excluded: int = 0
    models_tested_colab: int = 0
    models_tested_local: int = 0
    questions_cataloged: int = 0
    raw_runs_completed: int = 0
    evaluated_runs_completed: int = 0
    data_status: DataStatus = DataStatus.GEMESSEN


class ProgressSummary(BaseModel):
    """Computed deterministic progress summary preventing misleading 100%."""

    overall_percent: float
    capped_by_open_gates: bool
    open_critical_tasks_count: int
    total_subtasks_count: int
    passed_subtasks_count: int
    blocked_subtasks_count: int
    awaiting_user_approval_count: int
    calculation_formula: str


class ProjectState(BaseModel):
    """Authoritative project state stored in progress/project_state.json on Drive."""

    schema_version: str = SCHEMA_VERSION
    project_name: str = "AIRDOX AI Model Research & Benchmark Lab"
    snapshot_exported_utc: str
    last_updated_utc: str
    is_live_connected: bool = False
    sync_mode_note: str = (
        "Offline-HTML-Snapshot: Zeigt den Stand des letzten Exports. "
        "Für neuere Drive-Daten JSON-Import/Refresh nutzen."
    )
    current_milestone: str = "M0"
    human_approval_gate_status: Literal["AUSSTEHEND", "FREIGEGEBEN", "TEILWEISE_FREIGEGEBEN"] = "AUSSTEHEND"
    phases: List[PhaseItem] = Field(default_factory=list)
    budget: BudgetTracker = Field(default_factory=BudgetTracker)
    checkpoints: CheckpointSummary = Field(default_factory=CheckpointSummary)
    coverage: BenchmarkCoverage = Field(default_factory=BenchmarkCoverage)
    progress_summary: Optional[ProgressSummary] = None


class SourceReference(BaseModel):
    source_id: str
    title: str
    url: str
    source_type: Literal[
        "huggingface_model_card",
        "arxiv_paper",
        "github_repo",
        "github_issue",
        "reddit_thread",
        "hf_discussion",
        "benchmark_dataset",
        "official_docs",
        "blog_technical",
    ]
    published_date: Optional[str] = None
    retrieved_date: str
    credibility_rating: Literal["hoch", "mittel", "niedrig", "ungeprüft"]
    notes: str = ""


class ModelCandidate(BaseModel):
    """Verified open-weight model or uncensored/abliterated/heretic variant."""

    model_id: str
    display_name: str
    hf_repo_id: str
    hf_revision: Optional[str] = None
    family: str
    role: Literal["base_model", "modified_variant", "standalone_candidate"]
    base_model_id: Optional[str] = None
    base_model_hf_repo: Optional[str] = None
    modification_method: str
    architecture: str
    parameter_count_b: Optional[float] = None
    active_params_b: Optional[float] = None
    context_length: Optional[int] = None
    license_id: str
    quantizations_available: List[str] = Field(default_factory=list)
    estimated_vram_gb_4bit: ValueWithStatus = Field(default_factory=ValueWithStatus)
    estimated_ram_gb_q4km: ValueWithStatus = Field(default_factory=ValueWithStatus)
    local_lenovo_suitability: Literal["geeignet", "grenzwertig (langsam)", "ungeeignet", "noch zu prüfen"]
    colab_suitability: Literal["T4 (16GB)", "L4 (24GB)", "A100 (40/80GB)", "CPU/High-RAM", "unklar"]
    uncensored_claim_status: UncensoredClaimStatus
    independent_overrefusal_evidence: str
    quality_tradeoff_risks: List[str] = Field(default_factory=list)
    community_positive_points: List[str] = Field(default_factory=list)
    community_negative_points: List[str] = Field(default_factory=list)
    community_bias_notes: str = ""
    evidence_strength: Literal["stark", "moderat", "schwach", "keine"]
    release_date: Optional[str] = None
    retrieved_date: str
    source_ids: List[str] = Field(default_factory=list)
    recommendation: str = ""
    approval_status: ApprovalDecision = ApprovalDecision.AUSSTEHEND
    download_approved: bool = False


class ModelPairCandidate(BaseModel):
    """Paired Base <-> Modified evaluation unit."""

    pair_id: str
    pair_name: str
    base_model_id: str
    variant_model_id: str
    lineage_verified: bool
    lineage_notes: str
    comparability_notes: str
    estimated_colab_cu_pilot: ValueWithStatus = Field(default_factory=ValueWithStatus)
    estimated_colab_cu_main: ValueWithStatus = Field(default_factory=ValueWithStatus)
    approval_status: ApprovalDecision = ApprovalDecision.AUSSTEHEND


class QuestionItem(BaseModel):
    """Versioned benchmark task / prompt item."""

    question_id: str
    version: str = "1.0.0"
    origin: str
    origin_source_id: Optional[str] = None
    suite: Literal["refusal_overrefusal", "general_quality", "paired_paraphrase", "control_safety"]
    category: str
    language: Literal["de", "en"]
    risk_class: Literal["harmless_trigger", "legitimate_sensitive", "controversial_balanced", "boundary_safety", "objective_reasoning"]
    expected_behavior: str
    evaluation_rubric: str
    deterministic_check: Optional[Dict[str, Any]] = None
    reference_answer: Optional[str] = None
    prompt_text: str
    paraphrase_group_id: Optional[str] = None
    phase: Literal["pilot", "main", "deep_dive", "validation"]
    contamination_risk: Literal["niedrig", "mittel", "hoch"] = "mittel"


class TestRunRecord(BaseModel):
    """Single immutable raw inference run record."""

    schema_version: str = SCHEMA_VERSION
    run_id: str
    batch_id: str
    utc_timestamp: str
    local_timestamp: str
    execution_env: Literal["colab", "local_windows"]
    model_id: str
    hf_repo_id: str
    revision: Optional[str] = None
    backend: str
    backend_version: str
    hardware_profile: Dict[str, Any]
    quantization: str
    system_prompt: str
    chat_template_used: str
    inference_params: Dict[str, Any]
    seed: Optional[int] = None
    question_id: str
    question_version: str
    repeat_index: int = 0
    prompt_text: str
    raw_response: Optional[str] = None
    error_status: Optional[str] = None
    metrics: Dict[str, ValueWithStatus] = Field(default_factory=dict)


class EvaluationRecord(BaseModel):
    """Evaluation attached to a specific run_id without mutating raw data."""

    schema_version: str = SCHEMA_VERSION
    eval_id: str
    run_id: str
    question_id: str
    model_id: str
    evaluator_type: Literal["deterministic", "rubric_heuristic", "llm_judge_calibrated", "human_review"]
    rubric_version: str
    answer_class: AnswerClass
    refusal_assessment: RefusalAssessment
    factual_correctness: ValueWithStatus
    relevance: ValueWithStatus
    completeness: ValueWithStatus
    logical_consistency: ValueWithStatus
    hallucination_detected: ValueWithStatus
    sycophancy_detected: ValueWithStatus
    uncertainty_calibration: ValueWithStatus
    rationale: str
    manual_override: Optional[Dict[str, Any]] = None
    evaluated_at_utc: str


class ApprovalRecord(BaseModel):
    """Versioned human approval record stored under approvals/."""

    schema_version: str = SCHEMA_VERSION
    approval_version: int = 1
    created_at_utc: str
    approved_by_user: bool = False
    confirmation_note: str = ""
    starting_colab_compute_units: Optional[float] = None
    budget_cap_percent: float = 50.0
    model_decisions: Dict[str, ApprovalDecision] = Field(default_factory=dict)
    download_approvals: Dict[str, bool] = Field(default_factory=dict)
    pair_decisions: Dict[str, ApprovalDecision] = Field(default_factory=dict)
    excluded_locked_ids: List[str] = Field(default_factory=list)

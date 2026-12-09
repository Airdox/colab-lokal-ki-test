import modelCatalogJson from '../../research/model_catalog.json';
import modelSelectionJson from '../../approvals/model_selection.json';
import powerAnalysisJson from '../../methodology/power_analysis.json';
import questionCatalogJson from '../../methodology/question_catalog.json';
import projectStateJson from '../../progress/project_state.json';
import communityAnalysisJson from '../../research/community_analysis.json';
import sourcesJson from '../../research/sources.json';
import agentAssignmentsJson from '../../agents/agent_assignments.json';
import acceptanceMatrixJson from '../../requirements/acceptance_matrix.json';
import browserReportJson from '../../qa/browser_functional_test_report.json';

import type {
  AcceptanceMatrixRaw,
  AgentAssignmentsRaw,
  BrowserTestReportRaw,
  CommunityAnalysisRaw,
  EvaluatedAirdoxData,
  ModelCatalogRaw,
  ModelSelectionRaw,
  PowerAnalysisRaw,
  ProjectStateRaw,
  QuestionCatalogRaw,
  SourcesRaw,
} from './airdoxTypes';
import { evaluateAirdoxData } from './evaluateAirdoxData';

export const AIRDOX_DATA: EvaluatedAirdoxData = evaluateAirdoxData({
  modelCatalog: modelCatalogJson as unknown as ModelCatalogRaw,
  modelSelection: modelSelectionJson as unknown as ModelSelectionRaw,
  powerAnalysis: powerAnalysisJson as unknown as PowerAnalysisRaw,
  questionCatalog: questionCatalogJson as unknown as QuestionCatalogRaw,
  projectState: projectStateJson as unknown as ProjectStateRaw,
  communityAnalysis: communityAnalysisJson as unknown as CommunityAnalysisRaw,
  sources: sourcesJson as unknown as SourcesRaw,
  agentAssignments: agentAssignmentsJson as unknown as AgentAssignmentsRaw,
  acceptanceMatrix: acceptanceMatrixJson as unknown as AcceptanceMatrixRaw,
  browserReport: browserReportJson as unknown as BrowserTestReportRaw,
});

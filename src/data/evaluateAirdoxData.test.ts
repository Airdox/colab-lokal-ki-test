import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  buildPowerCurveSeries,
  calculatePairBudgetSummary,
  evaluateAirdoxData,
} from './evaluateAirdoxData';

function loadJson<T>(relPath: string): T {
  const full = resolve(process.cwd(), relPath);
  return JSON.parse(readFileSync(full, 'utf-8')) as T;
}

const evaluated = evaluateAirdoxData({
  modelCatalog: loadJson('research/model_catalog.json'),
  modelSelection: loadJson('approvals/model_selection.json'),
  powerAnalysis: loadJson('methodology/power_analysis.json'),
  questionCatalog: loadJson('methodology/question_catalog.json'),
  projectState: loadJson('progress/project_state.json'),
  communityAnalysis: loadJson('research/community_analysis.json'),
  sources: loadJson('research/sources.json'),
  agentAssignments: loadJson('agents/agent_assignments.json'),
  acceptanceMatrix: loadJson('requirements/acceptance_matrix.json'),
  browserReport: loadJson('qa/browser_functional_test_report.json'),
});

test('evaluates all 26 models and 8 verified pairs accurately', () => {
  assert.equal(evaluated.models.length, 26);
  assert.equal(evaluated.pairs.length, 8);
  assert.equal(evaluated.familyBreakdown.length, 7);
  assert.equal(
    evaluated.models.filter((m) => m.role === 'base_model').length,
    10
  );
  assert.equal(
    evaluated.models.filter((m) => m.role === 'modified_variant').length,
    16
  );
  assert.equal(
    evaluated.pairs.filter((p) => p.m5Approved).length,
    4
  );
});

test('computes M5 approved pair budget and 50% cap accurately', () => {
  assert.equal(evaluated.budgetAnalysis.startingCuApprovedAccount, 67.23);
  assert.equal(evaluated.budgetAnalysis.maxAllowedCu, 33.615);
  assert.equal(evaluated.budgetAnalysis.approvedPairsPilotCu, 3.25);
  assert.equal(evaluated.budgetAnalysis.approvedPairsMainCu, 9.1);
  assert.equal(evaluated.budgetAnalysis.approvedPairsTotalCu, 12.35);
  assert.equal(evaluated.budgetAnalysis.approvedPairsShareOfCapPercent, 36.7);
  assert.equal(evaluated.budgetAnalysis.allPairsTotalCu, 27.5);
});

test('interactive pair budget simulator handles zero, subset, and over-cap states', () => {
  const zero = calculatePairBudgetSummary(evaluated.pairs, [], 67.23, 50);
  assert.equal(zero.totalCu, 0);
  assert.equal(zero.exceedsCap, false);

  const all = calculatePairBudgetSummary(
    evaluated.pairs,
    evaluated.pairs.map((p) => p.pair_id),
    67.23,
    50
  );
  assert.equal(all.selectedCount, 8);
  assert.equal(all.totalCu, 27.5);
  assert.equal(all.exceedsCap, false);

  const freeAccount = calculatePairBudgetSummary(
    evaluated.pairs,
    ['PAIR-QWEN35-4B-HERETIC'],
    0,
    50
  );
  assert.equal(freeAccount.exceedsCap, true);
});

test('evaluates 80 bilingual prompts and power curve series for alpha=0.05 and alpha=0.01', () => {
  assert.equal(evaluated.questionStats.total, 80);
  assert.equal(evaluated.questionStats.deCount, 40);
  assert.equal(evaluated.questionStats.enCount, 40);
  assert.equal(evaluated.questionStats.deterministicCount, 32);

  const curve05 = buildPowerCurveSeries(evaluated.raw.powerAnalysis.scenarios, 0.05);
  const curve01 = buildPowerCurveSeries(evaluated.raw.powerAnalysis.scenarios, 0.01);
  const row15_05 = curve05.find((r) => r.deltaPp === 15);
  const row15_01 = curve01.find((r) => r.deltaPp === 15);
  assert.equal(row15_05?.rate20, 96);
  assert.equal(row15_05?.rate25, 119);
  assert.equal(row15_01?.rate20, 142);
  assert.equal(row15_01?.rate25, 178);
});

test('evaluates 9 phases, 33 subtasks, 24 sources, and 15 agents', () => {
  assert.equal(evaluated.phaseStats.length, 9);
  const totalSubtasks = evaluated.phaseStats.reduce((s, p) => s + p.totalSubtasks, 0);
  assert.equal(totalSubtasks, 33);
  assert.equal(evaluated.sourceStats.total, 24);
  assert.equal(evaluated.agentStats.total, 15);
  assert.equal(evaluated.agentStats.vetoCount, 2);
});

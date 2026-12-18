import { call } from './client'
import type {
  DefaultRule,
  DefaultRuleParams,
  DefaultRulePreviewResult,
  LearningProposal,
  PortfolioRule,
  PortfolioRuleKind,
  PortfolioRulesBundle,
} from './types'

export const getPortfolioRules = (portfolioId: string) =>
  call<PortfolioRulesBundle>(
    `/portfolios/${portfolioId}/rules`,
    {},
    'Could not load portfolio rules.',
  )

export const updatePortfolioRule = (
  portfolioId: string,
  kind: PortfolioRuleKind,
  params: Record<string, unknown>,
) =>
  call<PortfolioRule>(
    `/portfolios/${portfolioId}/rules/${kind}`,
    { method: 'PUT', body: JSON.stringify({ params }) },
    'Could not save portfolio rule.',
  )

export const previewDefaultRule = (portfolioId: string, params: DefaultRuleParams) =>
  call<DefaultRulePreviewResult>(
    `/portfolios/${portfolioId}/default-rule/preview`,
    { method: 'POST', body: JSON.stringify({ params }) },
    'Could not preview default rule.',
  )

export const applyDefaultRule = (
  portfolioId: string,
  body: { params: DefaultRuleParams; preview_id: string },
) =>
  call<DefaultRule>(
    `/portfolios/${portfolioId}/default-rule`,
    { method: 'PUT', body: JSON.stringify(body) },
    'Could not apply default rule.',
  )

/** O19: learning proposals of a portfolio (R14-BR4). */
export const listLearningProposals = (portfolioId: string) =>
  call<LearningProposal[]>(
    `/learning/proposals?portfolio_id=${portfolioId}`,
    {},
    'Could not load learning proposals.',
  )

/** O20: approve or reject, with a reason (R14-BR5). */
export const decideLearningProposal = (id: string, decision: 'APPROVE' | 'REJECT', reason: string) =>
  call<LearningProposal>(
    `/learning/proposals/${id}/decision`,
    { method: 'POST', body: JSON.stringify({ decision, reason }) },
    'Could not record the decision.',
  )

/** O77: "Run learning job now", demo mode only (R14-BR6). */
export const runLearningJob = () =>
  call<{ labels_written: number; proposals: string[]; skipped: { portfolio: string; reason: string }[] }>(
    '/learning/run',
    { method: 'POST' },
    'Could not run the learning job.',
  )

import { call } from './client'
import type {
  DefaultRule,
  DefaultRuleParams,
  DefaultRulePreviewResult,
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

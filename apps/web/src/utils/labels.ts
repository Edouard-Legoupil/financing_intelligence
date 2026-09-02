// Human-readable labels for the controlled vocabularies defined in
// src/financing_intelligence/domain (enums.py + taxonomies.py). Values are
// stable; labels are presentation-only.

export function humanize(value: string): string {
  return value
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

export function labelFor(
  map: Record<string, string>,
  value: string | null | undefined,
  fallback = 'Unknown',
): string {
  if (!value) return fallback;
  return map[value] ?? humanize(value);
}

export const eventTypeLabels: Record<string, string> = {
  new_funding: 'New funding',
  funding_update: 'Funding update',
  funding_correction: 'Funding correction',
  funding_cancellation: 'Funding cancellation',
  multi_donor_package: 'Multi-donor package',
  appeal_or_request: 'Appeal or request',
  other: 'Other',
};

export const lifecycleStatusLabels: Record<string, string> = {
  announced: 'Announced',
  pledged: 'Pledged',
  committed: 'Committed',
  allocated: 'Allocated',
  contributed: 'Contributed',
  disbursed: 'Disbursed',
  received: 'Received',
  cancelled: 'Cancelled',
  revised: 'Revised',
  unknown: 'Unknown',
};

export const reviewStateLabels: Record<string, string> = {
  proposed: 'Proposed',
  needs_review: 'Needs review',
  approved: 'Approved',
  rejected: 'Rejected',
  published: 'Published',
  superseded: 'Superseded',
  withdrawn: 'Withdrawn',
};

export const publicationStateLabels: Record<string, string> = {
  draft: 'Draft',
  published: 'Published',
  withdrawn: 'Withdrawn',
};

export const confidenceLabels: Record<string, string> = {
  high: 'High',
  medium: 'Medium',
  low: 'Low',
};

export const trustTierLabels: Record<string, string> = {
  primary_authoritative: 'Primary (authoritative)',
  institutional_secondary: 'Institutional (secondary)',
  media_secondary: 'Media (secondary)',
  signal_only: 'Signal only',
};

export const connectorTypeLabels: Record<string, string> = {
  html: 'HTML',
  rss: 'RSS',
  atom: 'Atom',
  pdf: 'PDF',
  press_release: 'Press release',
};

export const frequencyLabels: Record<string, string> = {
  immediate: 'Immediate',
  daily_summary: 'Daily summary',
};

export const digestStatusLabels: Record<string, string> = {
  draft: 'Draft',
  approved: 'Approved',
  published: 'Published',
};

export const duplicateStatusLabels: Record<string, string> = {
  proposed: 'Proposed',
  linked: 'Linked',
  rejected: 'Rejected',
};

export const documentStatusLabels: Record<string, string> = {
  retrieved: 'Retrieved',
  text_extracted: 'Text extracted',
  processed: 'Processed',
  failed: 'Failed',
  rejected: 'Rejected',
};

export const processingStatusLabels: Record<string, string> = {
  pending: 'Pending',
  running: 'Running',
  completed: 'Completed',
  failed: 'Failed',
  rejected: 'Rejected',
};

export const partyRoleLabels: Record<string, string> = {
  donor: 'Donor',
  recipient: 'Recipient',
  implementing_partner: 'Implementing partner',
};

export const sectorLabels: Record<string, string> = {
  basic_needs: 'Basic needs',
  camp_management: 'Camp management',
  cccm: 'CCCM',
  coordination: 'Coordination',
  education: 'Education',
  food_security: 'Food security',
  health: 'Health',
  livelihoods: 'Livelihoods',
  logistics: 'Logistics',
  nutrition: 'Nutrition',
  protection: 'Protection',
  shelter: 'Shelter',
  wash: 'WASH',
  water_sanitation_hygiene: 'Water, sanitation & hygiene',
  cash_and_voucher: 'Cash & voucher',
  energy: 'Energy',
  environment: 'Environment',
  gbv: 'GBV',
  child_protection: 'Child protection',
  mine_action: 'Mine action',
  telecommunications: 'Telecommunications',
  multi_sector: 'Multi-sector',
  other: 'Other',
};

export const modalityLabels: Record<string, string> = {
  bilateral: 'Bilateral',
  multilateral: 'Multilateral',
  core_funding: 'Core funding',
  earmarked_funding: 'Earmarked funding',
  soft_earmarked: 'Soft earmarked',
  unearmarked: 'Unearmarked',
  pooled_fund: 'Pooled fund',
  grant: 'Grant',
  loan: 'Loan',
  concessional_loan: 'Concessional loan',
  in_kind: 'In-kind',
  technical_assistance: 'Technical assistance',
  humanitarian: 'Humanitarian',
  development: 'Development',
  nexus: 'Nexus',
  unknown: 'Unknown',
};

export const reviewActionLabels: Record<string, string> = {
  approve: 'Approve',
  reject: 'Reject',
  edit: 'Edit',
  merge: 'Merge',
  split: 'Split',
  request_reprocessing: 'Request reprocessing',
  withdraw: 'Withdraw',
  undo_merge: 'Undo merge',
};

// Actions available from each review state (mirrors domain/review.py).
export const reviewActionsByState: Record<string, string[]> = {
  proposed: ['approve', 'reject', 'edit', 'request_reprocessing', 'withdraw'],
  needs_review: ['approve', 'reject', 'edit', 'merge', 'split', 'request_reprocessing', 'withdraw'],
  approved: ['approve', 'reject', 'withdraw'],
  published: ['edit', 'withdraw'],
  rejected: ['request_reprocessing'],
  superseded: [],
  withdrawn: [],
};

export type Tone = 'success' | 'warning' | 'error' | 'info' | 'neutral';

const toneByValue: Record<string, Record<string, Tone>> = {
  reviewState: {
    proposed: 'info',
    needs_review: 'warning',
    approved: 'success',
    rejected: 'error',
    published: 'success',
    superseded: 'neutral',
    withdrawn: 'neutral',
  },
  publicationState: {
    draft: 'neutral',
    published: 'success',
    withdrawn: 'neutral',
  },
  digestStatus: {
    draft: 'warning',
    approved: 'info',
    published: 'success',
  },
  duplicateStatus: {
    proposed: 'warning',
    linked: 'success',
    rejected: 'neutral',
  },
  documentStatus: {
    retrieved: 'info',
    text_extracted: 'info',
    processed: 'success',
    failed: 'error',
    rejected: 'error',
  },
  processingStatus: {
    pending: 'warning',
    running: 'info',
    completed: 'success',
    failed: 'error',
    rejected: 'error',
  },
  lifecycleStatus: {
    announced: 'info',
    pledged: 'info',
    committed: 'info',
    allocated: 'info',
    contributed: 'success',
    disbursed: 'success',
    received: 'success',
    cancelled: 'error',
    revised: 'warning',
    unknown: 'neutral',
  },
};

export function statusTone(
  category: keyof typeof toneByValue,
  value: string | null | undefined,
): Tone {
  if (!value) return 'neutral';
  return toneByValue[category][value] ?? 'neutral';
}

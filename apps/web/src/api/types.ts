// Domain types mirroring the versioned API contracts under
// src/financing_intelligence/contracts. Dates and decimals are serialized as
// strings by the backend; keep them as strings here and format at render time.

export interface MoneyValue {
  value: string;
  currency: string;
  amountUsd?: string | null;
  exchangeRateDate?: string | null;
}

export interface ConfidenceBlock {
  overall: number;
  label: string;
  model: number;
  evidence: number;
  entityResolution: number;
  source: number;
}

export interface FundingEventSummary {
  id: string;
  version: number;
  eventType: string;
  title: string | null;
  announcementDate: string | null;
  amount: MoneyValue | null;
  status: string | null;
  donors: string[];
  reviewState: string;
  publicationState: string;
  confidence: ConfidenceBlock;
  evidenceCount: number;
  publishedAt: string | null;
  updatedAt: string | null;
}

export interface PartyOut {
  id: string;
  name: string;
  role: string;
  entityType: string | null;
  entityId: string | null;
  sourceText: string | null;
  confidence: number;
}

export interface GeographyOut {
  code: string | null;
  codeSystem: string | null;
  name: string | null;
  sourceText: string | null;
  confidence: number;
}

export interface CrisisOut {
  id: string | null;
  name: string;
  sourceText: string | null;
  confidence: number;
}

export interface SectorOut {
  id: string | null;
  name: string;
  weight: number | null;
  sourceText: string | null;
  confidence: number;
}

export interface EvidenceSpanOut {
  id: string;
  documentId: string;
  fieldName: string | null;
  pageNumber: number | null;
  blockId: string | null;
  startOffset: number | null;
  endOffset: number | null;
  quote: string;
  language: string | null;
}

export interface FundingEventDetail extends FundingEventSummary {
  effectiveDate: string | null;
  statusSourceText: string | null;
  modality: string | null;
  modalitySourceText: string | null;
  parties: PartyOut[];
  geographies: GeographyOut[];
  crises: CrisisOut[];
  sectors: SectorOut[];
  evidence: EvidenceSpanOut[];
  sourceUrl: string | null;
  canonicalEventId: string | null;
}

export interface EventVersionOut {
  version: number;
  snapshot: Record<string, unknown>;
  createdBy: string | null;
  changeReason: string | null;
  createdAt: string | null;
}

export interface Page<T> {
  items: T[];
  next_cursor: string | null;
  total: number | null;
}

export interface ReviewQueueItem {
  eventId: string;
  title: string | null;
  reviewState: string;
  confidence: number;
  announcementDate: string | null;
  amountValue: string | null;
  currency: string | null;
  donorNames: string[];
  validationErrors: string[];
  ageHours: number | null;
  sourceId: string | null;
}

export interface DuplicateCandidateOut {
  id: string;
  eventAId: string;
  eventBId: string;
  score: number;
  features: Record<string, unknown>;
  status: string;
  createdAt: string;
}

export interface AlertSubscription {
  id: string;
  userId: string;
  name: string;
  frequency: string;
  channels: string[];
  filters: Record<string, unknown>;
  active: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface AlertTestOut {
  ok: boolean;
  matchedEventCount: number;
  channels: string[];
  error: string | null;
}

export interface DigestOut {
  id: string;
  title: string;
  dateFrom: string;
  dateTo: string;
  audience: string | null;
  status: string;
  createdBy: string | null;
  approvedBy: string | null;
  approvedAt: string | null;
  publishedAt: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface DigestReference {
  eventId: string;
  evidenceSpanIds: string[];
}

export interface DigestVersionOut {
  version: number;
  content: string;
  references: DigestReference[];
  createdBy: string | null;
  createdAt: string;
}

export interface DigestDetail extends DigestOut {
  versions: DigestVersionOut[];
}

export interface SourceOut {
  id: string;
  name: string;
  baseUrl: string;
  connectorType: string;
  schedule: string | null;
  trustTier: string;
  languageHints: string[] | null;
  rateLimit: string | null;
  termsNotes: string | null;
  active: boolean;
  lastSuccessAt: string | null;
  lastFailureAt: string | null;
  consecutiveFailures: number;
  createdAt: string;
  updatedAt: string;
}

export interface SourceTestOut {
  ok: boolean;
  statusCode: number | null;
  error: string | null;
  detail: string | null;
}

export interface SourceRunOut {
  id: string;
  sourceId: string;
  status: string;
  triggeredBy: string | null;
  startedAt: string | null;
  finishedAt: string | null;
  documentsDiscovered: number;
  error: string | null;
}

export interface DocumentOut {
  id: string;
  sourceId: string;
  canonicalUrl: string | null;
  title: string | null;
  language: string | null;
  contentHash: string;
  contentType: string | null;
  sizeBytes: number | null;
  status: string;
  publishedAt: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface DocumentContentOut {
  id: string;
  contentHash: string;
  text: string;
  storageUri: string | null;
}

export interface DonorOut {
  id: string;
  name: string;
  aliases: string[];
  createdAt: string | null;
}

export interface GeographyEntityOut {
  id: string;
  code: string;
  codeSystem: string;
  name: string;
  createdAt: string | null;
}

export interface CrisisEntityOut {
  id: string;
  name: string;
  code: string | null;
  createdAt: string | null;
}

export interface SectorEntityOut {
  id: string;
  name: string;
  taxonomyVersion: string;
  createdAt: string | null;
}

export interface ReviewActionResponse {
  id: string;
  eventId: string;
  action: string;
  reason: string | null;
  before: Record<string, unknown> | null;
  after: Record<string, unknown> | null;
  reviewerId: string;
  createdAt: string | null;
}

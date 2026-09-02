import { useState } from 'react';
import { useParams, Link as RouterLink } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Box from '@mui/material/Box';
import Grid from '@mui/material/Grid';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import Link from '@mui/material/Link';
import Divider from '@mui/material/Divider';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import DialogActions from '@mui/material/DialogActions';
import TextField from '@mui/material/TextField';
import MenuItem from '@mui/material/MenuItem';
import Alert from '@mui/material/Alert';
import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import CheckIcon from '@mui/icons-material/Check';
import CloseIcon from '@mui/icons-material/Close';
import EditIcon from '@mui/icons-material/Edit';
import UndoIcon from '@mui/icons-material/Undo';
import BlockIcon from '@mui/icons-material/Block';
import CallMergeIcon from '@mui/icons-material/CallMerge';
import type { ReactNode } from 'react';
import { api, getErrorMessage } from '../api/client';
import type { EventVersionOut, FundingEventDetail } from '../api/types';
import { useRole, roleCan } from '../hooks/useRole';
import { formatDate, formatDateTime, formatMoney, formatPercent } from '../utils/format';
import {
  eventTypeLabels,
  labelFor,
  lifecycleStatusLabels,
  modalityLabels,
  partyRoleLabels,
  publicationStateLabels,
  reviewActionLabels,
  reviewActionsByState,
  reviewStateLabels,
  sectorLabels,
  statusTone,
} from '../utils/labels';
import ConfidenceBadge from '../components/ConfidenceBadge';
import StatusChip from '../components/StatusChip';
import { LoadingState, ErrorState } from '../components/State';
import { brand } from '../theme';

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
      <Typography variant="h2" component="h2" gutterBottom>
        {title}
      </Typography>
      {children}
    </Paper>
  );
}

type DialogKind = 'reject' | 'withdraw' | 'edit' | 'merge' | null;

export default function EventDetail() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const { role } = useRole();
  const canReview = roleCan(role, 'analyst');

  const [dialog, setDialog] = useState<DialogKind>(null);
  const [reason, setReason] = useState('');
  const [targetEventId, setTargetEventId] = useState('');
  const [editTitle, setEditTitle] = useState('');
  const [editAmount, setEditAmount] = useState('');
  const [editCurrency, setEditCurrency] = useState('');
  const [editStatus, setEditStatus] = useState('');
  const [editEventType, setEditEventType] = useState('');

  const detailQuery = useQuery({
    queryKey: ['event', id],
    queryFn: () => api.get<FundingEventDetail>(`/funding-events/${id}`),
    enabled: Boolean(id),
  });

  const versionsQuery = useQuery({
    queryKey: ['event', id, 'versions'],
    queryFn: () => api.get<{ items: EventVersionOut[] }>(`/funding-events/${id}/versions`),
    enabled: Boolean(id),
  });

  const actionMutation = useMutation({
    mutationFn: (payload: {
      action: string;
      reason?: string;
      changes?: Record<string, unknown>;
      targetEventId?: string;
    }) => api.post(`/funding-events/${id}/review-actions`, payload),
    onSuccess: () => {
      setDialog(null);
      setReason('');
      setTargetEventId('');
      queryClient.invalidateQueries({ queryKey: ['event', id] });
      queryClient.invalidateQueries({ queryKey: ['events'] });
      queryClient.invalidateQueries({ queryKey: ['review-queue'] });
    },
  });

  if (detailQuery.isLoading) return <LoadingState />;
  if (detailQuery.isError) return <ErrorState error={detailQuery.error} />;
  const data = detailQuery.data;
  if (!data) return null;

  const availableActions = reviewActionsByState[data.reviewState] ?? [];
  const implementedActions = ['approve', 'reject', 'edit', 'merge', 'request_reprocessing', 'withdraw'].filter(
    (action) => availableActions.includes(action),
  );

  const openDialog = (kind: DialogKind) => {
    setReason('');
    setTargetEventId('');
    if (kind === 'edit') {
      setEditTitle(data.title ?? '');
      setEditAmount(data.amount?.value ?? '');
      setEditCurrency(data.amount?.currency ?? '');
      setEditStatus(data.status ?? '');
      setEditEventType(data.eventType ?? '');
    }
    setDialog(kind);
  };

  const submitDialog = () => {
    if (!dialog) return;
    if (dialog === 'reject' || dialog === 'withdraw' || dialog === 'merge' || dialog === 'edit') {
      if (!reason.trim()) return;
    }
    if (dialog === 'merge') {
      if (!targetEventId.trim()) return;
      actionMutation.mutate({ action: 'merge', reason: reason.trim(), targetEventId: targetEventId.trim() });
      return;
    }
    if (dialog === 'edit') {
      const changes: Record<string, unknown> = {};
      if (editTitle.trim() && editTitle.trim() !== (data.title ?? '')) changes.title = editTitle.trim();
      if (editAmount.trim() && editAmount.trim() !== (data.amount?.value ?? '')) changes.amount_value = editAmount.trim();
      if (editCurrency.trim() && editCurrency.trim().toUpperCase() !== (data.amount?.currency ?? '')) changes.currency = editCurrency.trim().toUpperCase();
      if (editStatus && editStatus !== (data.status ?? '')) changes.status_normalized = editStatus;
      if (editEventType && editEventType !== data.eventType) changes.event_type = editEventType;
      actionMutation.mutate({ action: 'edit', reason: reason.trim(), changes });
      return;
    }
    actionMutation.mutate({ action: dialog, reason: reason.trim() });
  };

  const partiesByRole = data.parties.reduce<Record<string, typeof data.parties>>((acc, party) => {
    (acc[party.role] ??= []).push(party);
    return acc;
  }, {});

  return (
    <Box>
      <Button component={RouterLink} to="/events" startIcon={<ArrowBackIcon />} size="small" sx={{ mb: 2 }}>
        Back to events
      </Button>

      <Stack direction="row" justifyContent="space-between" alignItems="flex-start" gap={2} sx={{ mb: 2 }}>
        <Box>
          <Typography component="h1" variant="h1" gutterBottom>
            {data.title ?? data.id}
          </Typography>
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }}>
            <StatusChip tone={statusTone('lifecycleStatus', data.status)} label={labelFor(lifecycleStatusLabels, data.status, 'No status')} />
            <StatusChip tone={statusTone('reviewState', data.reviewState)} label={labelFor(reviewStateLabels, data.reviewState)} />
            <StatusChip tone={statusTone('publicationState', data.publicationState)} label={labelFor(publicationStateLabels, data.publicationState)} />
            <StatusChip tone="info" label={labelFor(eventTypeLabels, data.eventType)} />
          </Stack>
        </Box>
        <Stack direction="row" spacing={1.5} alignItems="center">
          <ConfidenceBadge confidence={data.confidence} />
          {data.amount ? (
            <Typography variant="h2" sx={{ whiteSpace: 'nowrap' }}>
              {formatMoney(data.amount.value, data.amount.currency)}
            </Typography>
          ) : null}
        </Stack>
      </Stack>

      {canReview && implementedActions.length > 0 ? (
        <Paper variant="outlined" sx={{ p: 1.5, mb: 2 }}>
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }} alignItems="center">
            <Typography variant="subtitle2" sx={{ mr: 1 }}>
              Review actions
            </Typography>
            {implementedActions.includes('approve') ? (
              <Button variant="contained" startIcon={<CheckIcon />} onClick={() => actionMutation.mutate({ action: 'approve' })}>
                {reviewActionLabels.approve}
              </Button>
            ) : null}
            {implementedActions.includes('reject') ? (
              <Button variant="outlined" color="error" startIcon={<CloseIcon />} onClick={() => openDialog('reject')}>
                {reviewActionLabels.reject}
              </Button>
            ) : null}
            {implementedActions.includes('edit') ? (
              <Button variant="outlined" startIcon={<EditIcon />} onClick={() => openDialog('edit')}>
                {reviewActionLabels.edit}
              </Button>
            ) : null}
            {implementedActions.includes('merge') ? (
              <Button variant="outlined" startIcon={<CallMergeIcon />} onClick={() => openDialog('merge')}>
                {reviewActionLabels.merge}
              </Button>
            ) : null}
            {implementedActions.includes('request_reprocessing') ? (
              <Button variant="outlined" startIcon={<UndoIcon />} onClick={() => actionMutation.mutate({ action: 'request_reprocessing' })}>
                {reviewActionLabels.request_reprocessing}
              </Button>
            ) : null}
            {implementedActions.includes('withdraw') ? (
              <Button variant="outlined" color="warning" startIcon={<BlockIcon />} onClick={() => openDialog('withdraw')}>
                {reviewActionLabels.withdraw}
              </Button>
            ) : null}
          </Stack>
          {actionMutation.isError ? (
            <Alert severity="error" sx={{ mt: 1 }}>
              {getErrorMessage(actionMutation.error)}
            </Alert>
          ) : null}
        </Paper>
      ) : null}

      <Section title="Key facts">
        <Grid container spacing={2}>
          <Grid item xs={12} sm={6} md={3}>
            <Typography variant="caption" color="text.secondary" component="div">Announcement date</Typography>
            <Typography variant="body1">{formatDate(data.announcementDate)}</Typography>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Typography variant="caption" color="text.secondary" component="div">Effective date</Typography>
            <Typography variant="body1">{formatDate(data.effectiveDate)}</Typography>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Typography variant="caption" color="text.secondary" component="div">Modality</Typography>
            <Typography variant="body1">{labelFor(modalityLabels, data.modality, 'Unknown')}</Typography>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Typography variant="caption" color="text.secondary" component="div">Version</Typography>
            <Typography variant="body1">{data.version}</Typography>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Typography variant="caption" color="text.secondary" component="div">Published</Typography>
            <Typography variant="body1">{formatDateTime(data.publishedAt)}</Typography>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Typography variant="caption" color="text.secondary" component="div">Last updated</Typography>
            <Typography variant="body1">{formatDateTime(data.updatedAt)}</Typography>
          </Grid>
          <Grid item xs={12}>
            <Typography variant="caption" color="text.secondary" component="div">Source</Typography>
            {data.sourceUrl ? (
              <Link href={data.sourceUrl} target="_blank" rel="noreferrer" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.5 }}>
                {data.sourceUrl}
                <OpenInNewIcon sx={{ fontSize: 16 }} />
              </Link>
            ) : (
              <Typography variant="body1">—</Typography>
            )}
          </Grid>
          {data.canonicalEventId ? (
            <Grid item xs={12}>
              <Typography variant="caption" color="text.secondary" component="div">Canonical event</Typography>
              <Typography variant="body1" component={RouterLink} to={`/events/${data.canonicalEventId}`}>
                {data.canonicalEventId}
              </Typography>
            </Grid>
          ) : null}
        </Grid>
      </Section>

      <Section title="Parties">
        {data.parties.length === 0 ? (
          <Typography variant="body2">No parties extracted.</Typography>
        ) : (
          Object.entries(partiesByRole).map(([role, parties]) => (
            <Box key={role} sx={{ mb: 2, '&:last-of-type': { mb: 0 } }}>
              <Typography variant="subtitle2" gutterBottom>
                {labelFor(partyRoleLabels, role)}
              </Typography>
              {parties.map((party) => (
                <Stack key={party.id} direction="row" justifyContent="space-between" alignItems="center" sx={{ py: 0.75, borderBottom: '1px solid', borderColor: 'divider', '&:last-of-type': { borderBottom: 0 } }}>
                  <Box>
                    <Typography variant="body1">{party.name}</Typography>
                    {party.sourceText ? (
                      <Typography variant="caption" color="text.secondary">
                        as stated: “{party.sourceText}”
                      </Typography>
                    ) : null}
                  </Box>
                  <Typography variant="caption" color="text.secondary">
                    {formatPercent(party.confidence)}
                  </Typography>
                </Stack>
              ))}
            </Box>
          ))
        )}
      </Section>

      <Section title="Geographies">
        {data.geographies.length === 0 ? (
          <Typography variant="body2">None.</Typography>
        ) : (
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }}>
            {data.geographies.map((geo, index) => (
              <StatusChip key={`${geo.code ?? geo.name ?? 'geo'}-${index}`} tone="info" label={geo.name ?? geo.code ?? 'Unresolved'} />
            ))}
          </Stack>
        )}
      </Section>

      <Section title="Crises & sectors">
        <Typography variant="subtitle2" gutterBottom>Crises</Typography>
        {data.crises.length === 0 ? (
          <Typography variant="body2" sx={{ mb: 2 }}>None.</Typography>
        ) : (
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1, mb: 2 }}>
            {data.crises.map((crisis, index) => (
              <StatusChip key={`${crisis.id ?? crisis.name}-${index}`} tone="warning" label={crisis.name} />
            ))}
          </Stack>
        )}
        <Typography variant="subtitle2" gutterBottom>Sectors</Typography>
        {data.sectors.length === 0 ? (
          <Typography variant="body2">None.</Typography>
        ) : (
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }}>
            {data.sectors.map((sector, index) => (
              <StatusChip
                key={`${sector.id ?? sector.name}-${index}`}
                tone="success"
                label={sector.weight != null ? `${labelFor(sectorLabels, sector.name)} (${sector.weight})` : labelFor(sectorLabels, sector.name)}
              />
            ))}
          </Stack>
        )}
      </Section>

      <Section title={`Evidence (${data.evidence.length})`}>
        {data.evidence.length === 0 ? (
          <Typography variant="body2">No evidence spans recorded.</Typography>
        ) : (
          data.evidence.map((span) => (
            <Box key={span.id} sx={{ mb: 2, '&:last-of-type': { mb: 0 } }}>
              <Box
                component="blockquote"
                sx={{
                  m: 0,
                  pl: 1.5,
                  borderLeft: `4px solid ${brand.blue}`,
                  color: 'text.primary',
                  fontStyle: 'italic',
                }}
              >
                “{span.quote}”
              </Box>
              <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: 'block' }}>
                {span.fieldName ? `${span.fieldName} · ` : ''}
                {span.pageNumber != null ? `page ${span.pageNumber} · ` : ''}
                {span.startOffset != null && span.endOffset != null ? `offsets ${span.startOffset}–${span.endOffset} · ` : ''}
                document{' '}
                <Link component={RouterLink} to={`/documents/${span.documentId}`}>
                  {span.documentId}
                </Link>
              </Typography>
              {span.id !== data.evidence[data.evidence.length - 1].id ? <Divider sx={{ my: 1.5 }} /> : null}
            </Box>
          ))
        )}
      </Section>

      <Section title={`Versions (${versionsQuery.data?.items.length ?? 0})`}>
        {versionsQuery.isLoading ? <LoadingState /> : null}
        {versionsQuery.isError ? <ErrorState error={versionsQuery.error} /> : null}
        {versionsQuery.data?.items.map((version) => (
          <Stack
            key={version.version}
            direction="row"
            justifyContent="space-between"
            alignItems="center"
            sx={{ py: 1, borderBottom: '1px solid', borderColor: 'divider', '&:last-of-type': { borderBottom: 0 } }}
          >
            <Box>
              <Typography variant="subtitle2">v{version.version}</Typography>
              <Typography variant="caption" color="text.secondary">
                {version.changeReason ?? 'No reason'} · {version.createdBy ?? 'unknown'} · {formatDateTime(version.createdAt)}
              </Typography>
            </Box>
          </Stack>
        ))}
      </Section>

      <Dialog open={dialog !== null} onClose={() => setDialog(null)} fullWidth maxWidth="sm">
        <DialogTitle>
          {dialog ? reviewActionLabels[dialog] : ''}
        </DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 0.5 }}>
            {(dialog === 'reject' || dialog === 'withdraw' || dialog === 'edit' || dialog === 'merge') && (
              <TextField
                label="Reason"
                required
                multiline
                minRows={2}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                helperText="Required and recorded in the audit trail."
                autoFocus
              />
            )}
            {dialog === 'merge' && (
              <TextField
                label="Target event ID"
                required
                value={targetEventId}
                onChange={(e) => setTargetEventId(e.target.value)}
                helperText="This event will be marked as superseded by the target."
              />
            )}
            {dialog === 'edit' && (
              <>
                <TextField label="Title" value={editTitle} onChange={(e) => setEditTitle(e.target.value)} />
                <Stack direction="row" spacing={2}>
                  <TextField label="Amount" value={editAmount} onChange={(e) => setEditAmount(e.target.value)} sx={{ flex: 2 }} />
                  <TextField label="Currency" value={editCurrency} onChange={(e) => setEditCurrency(e.target.value.toUpperCase())} sx={{ flex: 1 }} />
                </Stack>
                <TextField select label="Status" value={editStatus} onChange={(e) => setEditStatus(e.target.value)}>
                  {Object.entries(lifecycleStatusLabels).map(([value, label]) => (
                    <MenuItem key={value} value={value}>{label}</MenuItem>
                  ))}
                </TextField>
                <TextField select label="Event type" value={editEventType} onChange={(e) => setEditEventType(e.target.value)}>
                  {Object.entries(eventTypeLabels).map(([value, label]) => (
                    <MenuItem key={value} value={value}>{label}</MenuItem>
                  ))}
                </TextField>
              </>
            )}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialog(null)}>Cancel</Button>
          <Button
            variant="contained"
            onClick={submitDialog}
            disabled={actionMutation.isPending}
          >
            Confirm
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

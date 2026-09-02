import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link as RouterLink } from 'react-router-dom';
import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import DialogActions from '@mui/material/DialogActions';
import TextField from '@mui/material/TextField';
import CheckIcon from '@mui/icons-material/Check';
import CloseIcon from '@mui/icons-material/Close';
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import { api, getErrorMessage } from '../api/client';
import type { ReviewQueueItem } from '../api/types';
import { formatMoney } from '../utils/format';
import { labelFor, reviewStateLabels, statusTone } from '../utils/labels';
import PageHeader from '../components/PageHeader';
import StatusChip from '../components/StatusChip';
import { LoadingState, ErrorState, EmptyState } from '../components/State';

export default function ReviewQueue() {
  const queryClient = useQueryClient();
  const [rejectTarget, setRejectTarget] = useState<ReviewQueueItem | null>(null);
  const [reason, setReason] = useState('');

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['review-queue'],
    queryFn: () => api.get<{ items: ReviewQueueItem[] }>('/review-queue?limit=100'),
  });

  const actionMutation = useMutation({
    mutationFn: ({ eventId, action, reason }: { eventId: string; action: string; reason?: string }) =>
      api.post(`/funding-events/${eventId}/review-actions`, { action, reason }),
    onSuccess: () => {
      setRejectTarget(null);
      setReason('');
      queryClient.invalidateQueries({ queryKey: ['review-queue'] });
      queryClient.invalidateQueries({ queryKey: ['events'] });
    },
  });

  if (isLoading) return <LoadingState />;
  if (isError) return <ErrorState error={error} />;

  const items = data?.items ?? [];

  const approve = (eventId: string) => actionMutation.mutate({ eventId, action: 'approve' });

  return (
    <Box>
      <PageHeader
        title="Review queue"
        description="Validate machine-extracted candidates before publication. Every decision is recorded in the audit trail."
      />

      {actionMutation.isError ? (
        <Paper variant="outlined" sx={{ p: 2, mb: 2, borderColor: 'error.main' }}>
          <Typography color="error">{getErrorMessage(actionMutation.error)}</Typography>
        </Paper>
      ) : null}

      {items.length === 0 ? (
        <EmptyState title="Queue is empty" message="There are no candidates awaiting review." />
      ) : (
        items.map((item) => (
          <Paper key={item.eventId} sx={{ p: 2, mb: 1.5 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="flex-start" gap={2}>
              <Box sx={{ minWidth: 0 }}>
                <Typography variant="h3" component={RouterLink} to={`/events/${item.eventId}`} sx={{ textDecoration: 'none', '&:hover': { textDecoration: 'underline' } }}>
                  {item.title ?? item.eventId}
                </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                  {item.donorNames.join(', ') || 'Unspecified donor'} ·{' '}
                  {item.amountValue ? formatMoney(item.amountValue, item.currency) : 'No amount'} ·{' '}
                  confidence {Math.round(item.confidence * 100)}%
                  {item.ageHours != null ? ` · in queue ${item.ageHours} h` : ''}
                </Typography>
                {item.validationErrors.length > 0 ? (
                  <Stack direction="row" spacing={1} sx={{ mt: 1, flexWrap: 'wrap', gap: 1 }}>
                    {item.validationErrors.map((code) => (
                      <StatusChip key={code} tone="warning" label={code} />
                    ))}
                  </Stack>
                ) : null}
              </Box>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ flexShrink: 0 }}>
                <StatusChip tone={statusTone('reviewState', item.reviewState)} label={labelFor(reviewStateLabels, item.reviewState)} />
                <Button size="small" variant="contained" startIcon={<CheckIcon />} onClick={() => approve(item.eventId)}>
                  Approve
                </Button>
                <Button size="small" variant="outlined" color="error" startIcon={<CloseIcon />} onClick={() => { setRejectTarget(item); setReason(''); }}>
                  Reject
                </Button>
                <Button size="small" component={RouterLink} to={`/events/${item.eventId}`} endIcon={<OpenInNewIcon />}>
                  Open
                </Button>
              </Stack>
            </Stack>
          </Paper>
        ))
      )}

      <Dialog open={rejectTarget !== null} onClose={() => setRejectTarget(null)} fullWidth maxWidth="sm">
        <DialogTitle>Reject candidate</DialogTitle>
        <DialogContent>
          <TextField
            label="Reason"
            required
            multiline
            minRows={2}
            fullWidth
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            autoFocus
            sx={{ mt: 0.5 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRejectTarget(null)}>Cancel</Button>
          <Button
            variant="contained"
            color="error"
            disabled={!reason.trim() || actionMutation.isPending}
            onClick={() => rejectTarget && actionMutation.mutate({ eventId: rejectTarget.eventId, action: 'reject', reason: reason.trim() })}
          >
            Reject
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

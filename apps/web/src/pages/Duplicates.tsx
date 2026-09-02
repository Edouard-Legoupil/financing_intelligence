import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link as RouterLink } from 'react-router-dom';
import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import Link from '@mui/material/Link';
import LinkIcon from '@mui/icons-material/Link';
import CloseIcon from '@mui/icons-material/Close';
import { api, getErrorMessage } from '../api/client';
import type { DuplicateCandidateOut } from '../api/types';
import { formatDate, formatPercent } from '../utils/format';
import { duplicateStatusLabels, labelFor, statusTone } from '../utils/labels';
import PageHeader from '../components/PageHeader';
import StatusChip from '../components/StatusChip';
import { LoadingState, ErrorState, EmptyState } from '../components/State';

export default function Duplicates() {
  const queryClient = useQueryClient();

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['duplicates'],
    queryFn: () => api.get<{ items: DuplicateCandidateOut[] }>('/duplicate-candidates?limit=100'),
  });

  const resolveMutation = useMutation({
    mutationFn: ({ id, resolution }: { id: string; resolution: 'link' | 'reject' }) =>
      api.post(`/duplicate-candidates/${id}/resolve`, { resolution }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['duplicates'] });
      queryClient.invalidateQueries({ queryKey: ['events'] });
    },
  });

  if (isLoading) return <LoadingState />;
  if (isError) return <ErrorState error={error} />;

  const items = data?.items ?? [];

  return (
    <Box>
      <PageHeader
        title="Duplicate candidates"
        description="Transparent duplicate scoring for analyst resolution. Linking preserves both records and marks one canonical."
      />

      {resolveMutation.isError ? (
        <Paper variant="outlined" sx={{ p: 2, mb: 2, borderColor: 'error.main' }}>
          <Typography color="error">{getErrorMessage(resolveMutation.error)}</Typography>
        </Paper>
      ) : null}

      {items.length === 0 ? (
        <EmptyState title="No duplicate candidates" message="No proposed duplicates are pending resolution." />
      ) : (
        items.map((candidate) => (
          <Paper key={candidate.id} sx={{ p: 2, mb: 1.5 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" gap={2} sx={{ flexWrap: 'wrap' }}>
              <Box sx={{ minWidth: 0 }}>
                <Typography variant="subtitle1">
                  <Link component={RouterLink} to={`/events/${candidate.eventAId}`} sx={{ fontWeight: 600 }}>
                    {candidate.eventAId}
                  </Link>
                  {' ↔ '}
                  <Link component={RouterLink} to={`/events/${candidate.eventBId}`} sx={{ fontWeight: 600 }}>
                    {candidate.eventBId}
                  </Link>
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Detected {formatDate(candidate.createdAt)} · {Object.keys(candidate.features).join(', ') || 'no features'}
                </Typography>
              </Box>
              <Stack direction="row" spacing={1.5} alignItems="center">
                <StatusChip tone={statusTone('duplicateStatus', candidate.status)} label={labelFor(duplicateStatusLabels, candidate.status)} />
                <Typography variant="h3">{formatPercent(candidate.score, 1)}</Typography>
                {candidate.status === 'proposed' ? (
                  <>
                    <Button
                      size="small"
                      variant="contained"
                      startIcon={<LinkIcon />}
                      onClick={() => resolveMutation.mutate({ id: candidate.id, resolution: 'link' })}
                    >
                      Link
                    </Button>
                    <Button
                      size="small"
                      variant="outlined"
                      color="error"
                      startIcon={<CloseIcon />}
                      onClick={() => resolveMutation.mutate({ id: candidate.id, resolution: 'reject' })}
                    >
                      Reject
                    </Button>
                  </>
                ) : null}
              </Stack>
            </Stack>
          </Paper>
        ))
      )}
    </Box>
  );
}

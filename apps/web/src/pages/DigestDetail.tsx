import { useParams, Link as RouterLink } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import Link from '@mui/material/Link';
import Alert from '@mui/material/Alert';
import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import SendIcon from '@mui/icons-material/Send';
import { api, getErrorMessage } from '../api/client';
import type { DigestDetail } from '../api/types';
import { useRole, roleCan } from '../hooks/useRole';
import { formatDate, formatDateTime } from '../utils/format';
import { digestStatusLabels, labelFor, statusTone } from '../utils/labels';
import StatusChip from '../components/StatusChip';
import { LoadingState, ErrorState } from '../components/State';

export default function DigestDetailPage() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const { role } = useRole();
  const canManage = roleCan(role, 'analyst');

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['digest', id],
    queryFn: () => api.get<DigestDetail>(`/digests/${id}`),
    enabled: Boolean(id),
  });

  const actionMutation = useMutation({
    mutationFn: (action: 'approve' | 'publish') => api.post(`/digests/${id}/${action}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['digest', id] });
      queryClient.invalidateQueries({ queryKey: ['digests'] });
    },
  });

  if (isLoading) return <LoadingState />;
  if (isError) return <ErrorState error={error} />;
  if (!data) return null;

  const latestVersion = [...(data.versions ?? [])].sort((a, b) => b.version - a.version)[0];

  return (
    <Box>
      <Button component={RouterLink} to="/digests" startIcon={<ArrowBackIcon />} size="small" sx={{ mb: 2 }}>
        Back to digests
      </Button>

      <Stack direction="row" justifyContent="space-between" alignItems="flex-start" gap={2} sx={{ mb: 2 }}>
        <Box>
          <Typography component="h1" variant="h1" gutterBottom>
            {data.title}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {formatDate(data.dateFrom)} → {formatDate(data.dateTo)}
            {data.audience ? ` · ${data.audience}` : ''}
          </Typography>
        </Box>
        <Stack direction="row" spacing={1.5} alignItems="center">
          <StatusChip tone={statusTone('digestStatus', data.status)} label={labelFor(digestStatusLabels, data.status)} />
          {canManage && data.status === 'draft' ? (
            <Button variant="contained" startIcon={<CheckCircleIcon />} onClick={() => actionMutation.mutate('approve')}>
              Approve
            </Button>
          ) : null}
          {canManage && data.status === 'approved' ? (
            <Button variant="contained" color="success" startIcon={<SendIcon />} onClick={() => actionMutation.mutate('publish')}>
              Publish
            </Button>
          ) : null}
        </Stack>
      </Stack>

      {actionMutation.isError ? (
        <Alert severity="error" sx={{ mb: 2 }}>
          {getErrorMessage(actionMutation.error)}
        </Alert>
      ) : null}

      <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
        <Typography variant="caption" color="text.secondary" component="div">
          Created by {data.createdBy ?? 'unknown'} · approved by {data.approvedBy ?? '—'} · published {formatDateTime(data.publishedAt)}
        </Typography>
      </Paper>

      <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
        <Typography variant="h2" component="h2" gutterBottom>
          Latest version {latestVersion ? `(v${latestVersion.version})` : ''}
        </Typography>
        {latestVersion ? (
          <Box
            sx={{
              whiteSpace: 'pre-wrap',
              fontFamily: 'inherit',
              color: 'text.primary',
              bgcolor: 'background.default',
              p: 2,
              borderRadius: 1,
              maxHeight: 480,
              overflow: 'auto',
            }}
          >
            {latestVersion.content}
          </Box>
        ) : (
          <Typography variant="body2">No content generated.</Typography>
        )}
      </Paper>

      {latestVersion && latestVersion.references.length > 0 ? (
        <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
          <Typography variant="h2" component="h2" gutterBottom>
            Cited events
          </Typography>
          {latestVersion.references.map((reference) => (
            <Stack key={reference.eventId} direction="row" justifyContent="space-between" alignItems="center" sx={{ py: 0.75, borderBottom: '1px solid', borderColor: 'divider', '&:last-of-type': { borderBottom: 0 } }}>
              <Link component={RouterLink} to={`/events/${reference.eventId}`}>
                {reference.eventId}
              </Link>
              <Typography variant="caption" color="text.secondary">
                {reference.evidenceSpanIds.length} evidence span(s)
              </Typography>
            </Stack>
          ))}
        </Paper>
      ) : null}

      <Paper variant="outlined" sx={{ p: 2 }}>
        <Typography variant="h2" component="h2" gutterBottom>
          Version history
        </Typography>
        {[...(data.versions ?? [])].sort((a, b) => b.version - a.version).map((version) => (
          <Stack key={version.version} direction="row" justifyContent="space-between" alignItems="center" sx={{ py: 0.75, borderBottom: '1px solid', borderColor: 'divider', '&:last-of-type': { borderBottom: 0 } }}>
            <Typography variant="body1">v{version.version}</Typography>
            <Typography variant="caption" color="text.secondary">
              {version.createdBy ?? 'unknown'} · {formatDateTime(version.createdAt)}
            </Typography>
          </Stack>
        ))}
      </Paper>
    </Box>
  );
}

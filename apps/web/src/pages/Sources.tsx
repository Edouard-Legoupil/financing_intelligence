import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import Link from '@mui/material/Link';
import Switch from '@mui/material/Switch';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import DialogActions from '@mui/material/DialogActions';
import TextField from '@mui/material/TextField';
import MenuItem from '@mui/material/MenuItem';
import Alert from '@mui/material/Alert';
import AddIcon from '@mui/icons-material/Add';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import SearchIcon from '@mui/icons-material/Search';
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import { api, getErrorMessage } from '../api/client';
import type { SourceOut, SourceRunOut, SourceTestOut } from '../api/types';
import { useRole, roleCan } from '../hooks/useRole';
import { formatDateTime } from '../utils/format';
import { connectorTypeLabels, labelFor, trustTierLabels } from '../utils/labels';
import PageHeader from '../components/PageHeader';
import StatusChip from '../components/StatusChip';
import { LoadingState, ErrorState, EmptyState } from '../components/State';

export default function Sources() {
  const { role } = useRole();
  const canAdmin = roleCan(role, 'source_admin');
  const queryClient = useQueryClient();

  const [createOpen, setCreateOpen] = useState(false);
  const [name, setName] = useState('');
  const [baseUrl, setBaseUrl] = useState('');
  const [connectorType, setConnectorType] = useState('rss');
  const [trustTier, setTrustTier] = useState('media_secondary');
  const [schedule, setSchedule] = useState('');
  const [languageHints, setLanguageHints] = useState('');
  const [rateLimit, setRateLimit] = useState('');
  const [termsNotes, setTermsNotes] = useState('');
  const [testResult, setTestResult] = useState<SourceTestOut | null>(null);
  const [runResult, setRunResult] = useState<SourceRunOut | null>(null);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['sources'],
    queryFn: () => api.get<SourceOut[]>('/sources'),
  });

  const createMutation = useMutation({
    mutationFn: (body: unknown) => api.post<SourceOut>('/sources', body),
    onSuccess: () => {
      setCreateOpen(false);
      queryClient.invalidateQueries({ queryKey: ['sources'] });
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, body }: { id: string; body: unknown }) => api.patch<SourceOut>(`/sources/${id}`, body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sources'] }),
  });

  const testMutation = useMutation({
    mutationFn: (id: string) => api.post<SourceTestOut>(`/sources/${id}/test`),
    onSuccess: (result) => setTestResult(result),
  });

  const runMutation = useMutation({
    mutationFn: (id: string) => api.post<SourceRunOut>(`/sources/${id}/runs`),
    onSuccess: (result) => setRunResult(result),
  });

  const openCreate = () => {
    setName('');
    setBaseUrl('');
    setConnectorType('rss');
    setTrustTier('media_secondary');
    setSchedule('');
    setLanguageHints('');
    setRateLimit('');
    setTermsNotes('');
    setCreateOpen(true);
  };

  const submitCreate = () => {
    createMutation.mutate({
      name: name.trim(),
      baseUrl: baseUrl.trim(),
      connectorType,
      trustTier,
      schedule: schedule.trim() || null,
      languageHints: languageHints.trim() ? languageHints.split(',').map((h) => h.trim()) : null,
      rateLimit: rateLimit.trim() || null,
      termsNotes: termsNotes.trim() || null,
      active: true,
    });
  };

  if (isLoading) return <LoadingState />;
  if (isError) return <ErrorState error={error} />;

  const sources = data ?? [];

  return (
    <Box>
      <PageHeader
        title="Sources"
        description="Approved source registry with trust tiers and idempotent retrieval."
        actions={
          canAdmin ? (
            <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
              Add source
            </Button>
          ) : undefined
        }
      />

      {(testResult || runResult) ? (
        <Alert severity="success" onClose={() => { setTestResult(null); setRunResult(null); }} sx={{ mb: 2 }}>
          {testResult
            ? `Test ${testResult.ok ? 'succeeded' : 'failed'}${testResult.statusCode != null ? ` (HTTP ${testResult.statusCode})` : ''}.`
            : `Run accepted (id ${runResult?.id}, status ${runResult?.status}).`}
        </Alert>
      ) : null}

      {createMutation.isError || updateMutation.isError || testMutation.isError || runMutation.isError ? (
        <Alert severity="error" sx={{ mb: 2 }}>
          {getErrorMessage(createMutation.error ?? updateMutation.error ?? testMutation.error ?? runMutation.error)}
        </Alert>
      ) : null}

      {sources.length === 0 ? (
        <EmptyState title="No sources" message="Register an approved source to begin ingestion." />
      ) : (
        sources.map((source) => (
          <Paper key={source.id} sx={{ p: 2, mb: 1.5 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="flex-start" gap={2} sx={{ flexWrap: 'wrap' }}>
              <Box sx={{ minWidth: 0, flex: 1 }}>
                <Stack direction="row" spacing={1} alignItems="center" sx={{ flexWrap: 'wrap', gap: 1 }}>
                  <Typography variant="h3">{source.name}</Typography>
                  <StatusChip tone={source.active ? 'success' : 'neutral'} label={source.active ? 'Active' : 'Paused'} />
                  <StatusChip tone="info" label={labelFor(connectorTypeLabels, source.connectorType)} />
                  <StatusChip tone="neutral" label={labelFor(trustTierLabels, source.trustTier)} />
                </Stack>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.75 }}>
                  <Link href={source.baseUrl} target="_blank" rel="noreferrer" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.5 }}>
                    {source.baseUrl}
                    <OpenInNewIcon sx={{ fontSize: 14 }} />
                  </Link>
                </Typography>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                  Last success {formatDateTime(source.lastSuccessAt)} · last failure {formatDateTime(source.lastFailureAt)}
                  {source.consecutiveFailures > 0 ? ` · ${source.consecutiveFailures} consecutive failure(s)` : ''}
                  {source.schedule ? ` · schedule ${source.schedule}` : ''}
                </Typography>
              </Box>
              {canAdmin ? (
                <Stack direction="row" spacing={1} alignItems="center" sx={{ flexShrink: 0 }}>
                  <Button size="small" startIcon={<SearchIcon />} onClick={() => { setTestResult(null); testMutation.mutate(source.id); }}>
                    Test
                  </Button>
                  <Button size="small" startIcon={<PlayArrowIcon />} onClick={() => { setRunResult(null); runMutation.mutate(source.id); }}>
                    Run
                  </Button>
                  <Switch
                    checked={source.active}
                    onChange={(e) => updateMutation.mutate({ id: source.id, body: { active: e.target.checked } })}
                    inputProps={{ 'aria-label': `Toggle ${source.name}` }}
                  />
                </Stack>
              ) : null}
            </Stack>
          </Paper>
        ))
      )}

      <Dialog open={createOpen} onClose={() => setCreateOpen(false)} fullWidth maxWidth="md">
        <DialogTitle>Add source</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 0.5 }}>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <TextField label="Name" required value={name} onChange={(e) => setName(e.target.value)} sx={{ flex: 2 }} />
              <TextField label="Base URL" required value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} sx={{ flex: 3 }} />
            </Stack>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <TextField select label="Connector type" value={connectorType} onChange={(e) => setConnectorType(e.target.value)} sx={{ flex: 1 }}>
                {Object.entries(connectorTypeLabels).map(([value, label]) => (
                  <MenuItem key={value} value={value}>{label}</MenuItem>
                ))}
              </TextField>
              <TextField select label="Trust tier" value={trustTier} onChange={(e) => setTrustTier(e.target.value)} sx={{ flex: 1 }}>
                {Object.entries(trustTierLabels).map(([value, label]) => (
                  <MenuItem key={value} value={value}>{label}</MenuItem>
                ))}
              </TextField>
              <TextField label="Schedule" value={schedule} onChange={(e) => setSchedule(e.target.value)} sx={{ flex: 1 }} />
            </Stack>
            <TextField label="Language hints (comma-separated)" value={languageHints} onChange={(e) => setLanguageHints(e.target.value)} />
            <TextField label="Rate limit" value={rateLimit} onChange={(e) => setRateLimit(e.target.value)} />
            <TextField label="Terms notes" multiline minRows={2} value={termsNotes} onChange={(e) => setTermsNotes(e.target.value)} />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateOpen(false)}>Cancel</Button>
          <Button variant="contained" disabled={!name.trim() || !baseUrl.trim() || createMutation.isPending} onClick={submitCreate}>
            Add
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

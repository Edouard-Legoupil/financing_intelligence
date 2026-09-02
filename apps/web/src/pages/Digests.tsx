import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate, Link as RouterLink } from 'react-router-dom';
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
import AddIcon from '@mui/icons-material/Add';
import { api, getErrorMessage } from '../api/client';
import type { DigestDetail, DigestOut } from '../api/types';
import { useRole, roleCan } from '../hooks/useRole';
import { formatDate } from '../utils/format';
import { digestStatusLabels, labelFor, statusTone } from '../utils/labels';
import PageHeader from '../components/PageHeader';
import StatusChip from '../components/StatusChip';
import { LoadingState, ErrorState, EmptyState } from '../components/State';

export default function Digests() {
  const { role } = useRole();
  const canManage = roleCan(role, 'analyst');
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [dateFrom, setDateFrom] = useState(new Date().toISOString().slice(0, 10));
  const [dateTo, setDateTo] = useState(new Date().toISOString().slice(0, 10));
  const [audience, setAudience] = useState('');

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['digests'],
    queryFn: () => api.get<DigestOut[]>('/digests'),
  });

  const createMutation = useMutation({
    mutationFn: (body: unknown) => api.post<DigestDetail>('/digests', body),
    onSuccess: (digest) => {
      queryClient.invalidateQueries({ queryKey: ['digests'] });
      setCreateOpen(false);
      navigate(`/digests/${digest.id}`);
    },
  });

  const openCreate = () => {
    setTitle('');
    setDateFrom(new Date().toISOString().slice(0, 10));
    setDateTo(new Date().toISOString().slice(0, 10));
    setAudience('');
    setCreateOpen(true);
  };

  if (isLoading) return <LoadingState />;
  if (isError) return <ErrorState error={error} />;

  const digests = data ?? [];

  return (
    <Box>
      <PageHeader
        title="Intelligence digests"
        description="Deterministic analyst-reviewed digests with event and evidence citations."
        actions={
          canManage ? (
            <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
              New digest
            </Button>
          ) : undefined
        }
      />

      {createMutation.isError ? (
        <Paper variant="outlined" sx={{ p: 2, mb: 2, borderColor: 'error.main' }}>
          <Typography color="error">{getErrorMessage(createMutation.error)}</Typography>
        </Paper>
      ) : null}

      {digests.length === 0 ? (
        <EmptyState title="No digests" message="Generate a digest from a date range to get started." />
      ) : (
        digests.map((digest) => (
          <Paper key={digest.id} sx={{ p: 2, mb: 1.5 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" gap={2}>
              <Box sx={{ minWidth: 0 }}>
                <Typography variant="h3" component={RouterLink} to={`/digests/${digest.id}`} sx={{ textDecoration: 'none', '&:hover': { textDecoration: 'underline' } }}>
                  {digest.title}
                </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                  {formatDate(digest.dateFrom)} → {formatDate(digest.dateTo)}
                  {digest.audience ? ` · ${digest.audience}` : ''}
                </Typography>
              </Box>
              <StatusChip tone={statusTone('digestStatus', digest.status)} label={labelFor(digestStatusLabels, digest.status)} />
            </Stack>
          </Paper>
        ))
      )}

      <Dialog open={createOpen} onClose={() => setCreateOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>Generate digest draft</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 0.5 }}>
            <TextField label="Title" required value={title} onChange={(e) => setTitle(e.target.value)} autoFocus />
            <Stack direction="row" spacing={2}>
              <TextField label="From" type="date" required value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} InputLabelProps={{ shrink: true }} />
              <TextField label="To" type="date" required value={dateTo} onChange={(e) => setDateTo(e.target.value)} InputLabelProps={{ shrink: true }} />
            </Stack>
            <TextField label="Audience (optional)" value={audience} onChange={(e) => setAudience(e.target.value)} />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateOpen(false)}>Cancel</Button>
          <Button variant="contained" disabled={!title.trim() || createMutation.isPending} onClick={() => createMutation.mutate({ title: title.trim(), dateFrom, dateTo, audience: audience.trim() || null })}>
            Generate
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

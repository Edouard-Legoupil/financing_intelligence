import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import Switch from '@mui/material/Switch';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import DialogActions from '@mui/material/DialogActions';
import TextField from '@mui/material/TextField';
import MenuItem from '@mui/material/MenuItem';
import FormGroup from '@mui/material/FormGroup';
import FormControlLabel from '@mui/material/FormControlLabel';
import Checkbox from '@mui/material/Checkbox';
import Alert from '@mui/material/Alert';
import AddIcon from '@mui/icons-material/Add';
import DeleteIcon from '@mui/icons-material/Delete';
import SendIcon from '@mui/icons-material/Send';
import { api, getErrorMessage } from '../api/client';
import type { AlertSubscription, AlertTestOut } from '../api/types';
import { formatDateTime } from '../utils/format';
import {
  eventTypeLabels,
  frequencyLabels,
  labelFor,
  lifecycleStatusLabels,
} from '../utils/labels';
import PageHeader from '../components/PageHeader';
import StatusChip from '../components/StatusChip';
import { LoadingState, ErrorState, EmptyState } from '../components/State';

const CHANNELS = ['email', 'teams'] as const;

export default function Alerts() {
  const queryClient = useQueryClient();
  const [createOpen, setCreateOpen] = useState(false);
  const [testResult, setTestResult] = useState<AlertTestOut | null>(null);

  const [name, setName] = useState('');
  const [frequency, setFrequency] = useState('immediate');
  const [channels, setChannels] = useState<string[]>(['email']);
  const [filterDonor, setFilterDonor] = useState('');
  const [filterSector, setFilterSector] = useState('');
  const [filterGeography, setFilterGeography] = useState('');
  const [filterCrisis, setFilterCrisis] = useState('');
  const [filterEventType, setFilterEventType] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [filterMinAmount, setFilterMinAmount] = useState('');
  const [filterMinConfidence, setFilterMinConfidence] = useState('');

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['alerts'],
    queryFn: () => api.get<AlertSubscription[]>('/alert-subscriptions'),
  });

  const createMutation = useMutation({
    mutationFn: (body: unknown) => api.post<AlertSubscription>('/alert-subscriptions', body),
    onSuccess: () => {
      setCreateOpen(false);
      queryClient.invalidateQueries({ queryKey: ['alerts'] });
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, body }: { id: string; body: unknown }) =>
      api.patch<AlertSubscription>(`/alert-subscriptions/${id}`, body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['alerts'] }),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/alert-subscriptions/${id}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['alerts'] }),
  });

  const testMutation = useMutation({
    mutationFn: (id: string) => api.post<AlertTestOut>(`/alert-subscriptions/${id}/test`),
    onSuccess: (result) => setTestResult(result),
  });

  const openCreate = () => {
    setName('');
    setFrequency('immediate');
    setChannels(['email']);
    setFilterDonor('');
    setFilterSector('');
    setFilterGeography('');
    setFilterCrisis('');
    setFilterEventType('');
    setFilterStatus('');
    setFilterMinAmount('');
    setFilterMinConfidence('');
    setCreateOpen(true);
  };

  const submitCreate = () => {
    const filters: Record<string, unknown> = {};
    if (filterDonor.trim()) filters.donor = filterDonor.trim();
    if (filterSector.trim()) filters.sector = filterSector.trim();
    if (filterGeography.trim()) filters.geography = filterGeography.trim();
    if (filterCrisis.trim()) filters.crisis = filterCrisis.trim();
    if (filterEventType) filters.eventType = filterEventType;
    if (filterStatus) filters.status = filterStatus;
    if (filterMinAmount.trim()) filters.minAmount = filterMinAmount.trim();
    if (filterMinConfidence) filters.minConfidence = Number(filterMinConfidence);

    createMutation.mutate({ name: name.trim(), frequency, channels, filters, active: true });
  };

  const toggleChannel = (channel: string, checked: boolean) => {
    setChannels((current) => (checked ? [...current, channel] : current.filter((c) => c !== channel)));
  };

  if (isLoading) return <LoadingState />;
  if (isError) return <ErrorState error={error} />;

  const subscriptions = data ?? [];

  return (
    <Box>
      <PageHeader
        title="Alert subscriptions"
        description="Subscribe to matched financing events and receive idempotent deliveries over email or Teams."
        actions={
          <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
            New subscription
          </Button>
        }
      />

      {testResult ? (
        <Alert
          severity={testResult.ok ? 'success' : 'warning'}
          onClose={() => setTestResult(null)}
          sx={{ mb: 2 }}
        >
          {testResult.ok
            ? `Test matched ${testResult.matchedEventCount} event(s) over ${testResult.channels.join(', ') || 'no channels'}.`
            : testResult.error ?? 'Test failed.'}
        </Alert>
      ) : null}

      {createMutation.isError || updateMutation.isError || deleteMutation.isError || testMutation.isError ? (
        <Alert severity="error" sx={{ mb: 2 }}>
          {getErrorMessage(createMutation.error ?? updateMutation.error ?? deleteMutation.error ?? testMutation.error)}
        </Alert>
      ) : null}

      {subscriptions.length === 0 ? (
        <EmptyState title="No subscriptions" message="Create a subscription to start receiving alerts." />
      ) : (
        subscriptions.map((sub) => (
          <Paper key={sub.id} sx={{ p: 2, mb: 1.5 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="flex-start" gap={2}>
              <Box sx={{ minWidth: 0 }}>
                <Stack direction="row" spacing={1} alignItems="center">
                  <Typography variant="h3">{sub.name}</Typography>
                  <StatusChip tone={sub.active ? 'success' : 'neutral'} label={sub.active ? 'Active' : 'Paused'} />
                </Stack>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                  {labelFor(frequencyLabels, sub.frequency)} · {sub.channels.join(', ') || 'no channels'} · updated {formatDateTime(sub.updatedAt)}
                </Typography>
                {Object.keys(sub.filters).length > 0 ? (
                  <Typography variant="caption" color="text.secondary">
                    Filters: {Object.entries(sub.filters).map(([key, value]) => `${key}=${JSON.stringify(value)}`).join(', ')}
                  </Typography>
                ) : null}
              </Box>
              <Stack direction="row" spacing={1} alignItems="center" sx={{ flexShrink: 0 }}>
                <Button size="small" startIcon={<SendIcon />} onClick={() => { setTestResult(null); testMutation.mutate(sub.id); }}>
                  Test
                </Button>
                <Button size="small" variant="outlined" color="error" startIcon={<DeleteIcon />} onClick={() => deleteMutation.mutate(sub.id)}>
                  Delete
                </Button>
                <Switch
                  checked={sub.active}
                  onChange={(e) => updateMutation.mutate({ id: sub.id, body: { active: e.target.checked } })}
                  inputProps={{ 'aria-label': `Toggle ${sub.name}` }}
                />
              </Stack>
            </Stack>
          </Paper>
        ))
      )}

      <Dialog open={createOpen} onClose={() => setCreateOpen(false)} fullWidth maxWidth="md">
        <DialogTitle>New alert subscription</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 0.5 }}>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <TextField label="Name" required value={name} onChange={(e) => setName(e.target.value)} sx={{ flex: 2 }} />
              <TextField select label="Frequency" value={frequency} onChange={(e) => setFrequency(e.target.value)} sx={{ flex: 1 }}>
                {Object.entries(frequencyLabels).map(([value, label]) => (
                  <MenuItem key={value} value={value}>{label}</MenuItem>
                ))}
              </TextField>
            </Stack>
            <FormGroup row>
              {CHANNELS.map((channel) => (
                <FormControlLabel
                  key={channel}
                  control={<Checkbox checked={channels.includes(channel)} onChange={(e) => toggleChannel(channel, e.target.checked)} />}
                  label={channel === 'teams' ? 'Microsoft Teams' : 'Email'}
                />
              ))}
            </FormGroup>
            <Typography variant="subtitle2">Filters (optional)</Typography>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <TextField label="Donor" value={filterDonor} onChange={(e) => setFilterDonor(e.target.value)} />
              <TextField label="Sector" value={filterSector} onChange={(e) => setFilterSector(e.target.value)} />
              <TextField label="Geography" value={filterGeography} onChange={(e) => setFilterGeography(e.target.value)} />
              <TextField label="Crisis" value={filterCrisis} onChange={(e) => setFilterCrisis(e.target.value)} />
            </Stack>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <TextField select label="Event type" value={filterEventType} onChange={(e) => setFilterEventType(e.target.value)}>
                <MenuItem value="">Any</MenuItem>
                {Object.entries(eventTypeLabels).map(([value, label]) => (
                  <MenuItem key={value} value={value}>{label}</MenuItem>
                ))}
              </TextField>
              <TextField select label="Status" value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}>
                <MenuItem value="">Any</MenuItem>
                {Object.entries(lifecycleStatusLabels).map(([value, label]) => (
                  <MenuItem key={value} value={value}>{label}</MenuItem>
                ))}
              </TextField>
              <TextField label="Min amount" type="number" value={filterMinAmount} onChange={(e) => setFilterMinAmount(e.target.value)} />
              <TextField select label="Min confidence" value={filterMinConfidence} onChange={(e) => setFilterMinConfidence(e.target.value)}>
                <MenuItem value="">Any</MenuItem>
                <MenuItem value="0.5">≥ 50%</MenuItem>
                <MenuItem value="0.65">≥ 65%</MenuItem>
                <MenuItem value="0.85">≥ 85%</MenuItem>
              </TextField>
            </Stack>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateOpen(false)}>Cancel</Button>
          <Button variant="contained" disabled={!name.trim() || createMutation.isPending} onClick={submitCreate}>
            Create
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

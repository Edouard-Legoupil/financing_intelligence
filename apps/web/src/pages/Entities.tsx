import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import Tabs from '@mui/material/Tabs';
import Tab from '@mui/material/Tab';
import TextField from '@mui/material/TextField';
import MenuItem from '@mui/material/MenuItem';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import DialogActions from '@mui/material/DialogActions';
import Alert from '@mui/material/Alert';
import AddIcon from '@mui/icons-material/Add';
import { api, getErrorMessage } from '../api/client';
import type {
  CrisisEntityOut,
  DonorOut,
  GeographyEntityOut,
  SectorEntityOut,
} from '../api/types';
import { useRole, roleCan } from '../hooks/useRole';
import { labelFor, sectorLabels } from '../utils/labels';
import PageHeader from '../components/PageHeader';
import { LoadingState, ErrorState, EmptyState } from '../components/State';

const CODE_SYSTEMS = ['ISO3166-1', 'UN_M49', 'ISO3166-2'];

export default function Entities() {
  const { role } = useRole();
  const canEdit = roleCan(role, 'analyst');
  const queryClient = useQueryClient();

  const [tab, setTab] = useState(0);
  const [createOpen, setCreateOpen] = useState(false);

  const [donorName, setDonorName] = useState('');
  const [donorAliases, setDonorAliases] = useState('');
  const [geoCode, setGeoCode] = useState('');
  const [geoSystem, setGeoSystem] = useState('ISO3166-1');
  const [geoName, setGeoName] = useState('');
  const [crisisName, setCrisisName] = useState('');
  const [crisisCode, setCrisisCode] = useState('');

  const donorsQuery = useQuery({
    queryKey: ['donors'],
    queryFn: () => api.get<DonorOut[]>('/donors?limit=500'),
  });

  const geographiesQuery = useQuery({
    queryKey: ['geographies'],
    queryFn: () => api.get<GeographyEntityOut[]>('/geographies?limit=1000'),
  });

  const crisesQuery = useQuery({
    queryKey: ['crises'],
    queryFn: () => api.get<CrisisEntityOut[]>('/crises?limit=1000'),
  });

  const sectorsQuery = useQuery({
    queryKey: ['sectors'],
    queryFn: () => api.get<SectorEntityOut[]>('/sectors'),
  });

  const createMutation = useMutation({
    mutationFn: ({ path, body }: { path: string; body: unknown }) => api.post(path, body),
    onSuccess: () => {
      setCreateOpen(false);
      queryClient.invalidateQueries({ queryKey: ['donors'] });
      queryClient.invalidateQueries({ queryKey: ['geographies'] });
      queryClient.invalidateQueries({ queryKey: ['crises'] });
    },
  });

  const openCreate = () => {
    setDonorName('');
    setDonorAliases('');
    setGeoCode('');
    setGeoSystem('ISO3166-1');
    setGeoName('');
    setCrisisName('');
    setCrisisCode('');
    setCreateOpen(true);
  };

  const submitCreate = () => {
    if (tab === 0) {
      createMutation.mutate({
        path: '/donors',
        body: { name: donorName.trim(), aliases: donorAliases.trim() ? donorAliases.split(',').map((a) => a.trim()) : [] },
      });
    } else if (tab === 1) {
      createMutation.mutate({ path: '/geographies', body: { code: geoCode.trim(), codeSystem: geoSystem, name: geoName.trim() } });
    } else if (tab === 2) {
      createMutation.mutate({ path: '/crises', body: { name: crisisName.trim(), code: crisisCode.trim() || null } });
    }
  };

  const dialogTitle = ['New donor', 'New geography', 'New crisis'][tab];
  const canCreate = canEdit && tab !== 3;

  return (
    <Box>
      <PageHeader
        title="Entities & taxonomies"
        description="Controlled donor, geography, crisis and sector vocabularies used for entity resolution."
        actions={
          canCreate ? (
            <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
              Add {['donor', 'geography', 'crisis'][tab]}
            </Button>
          ) : undefined
        }
      />

      {createMutation.isError ? (
        <Alert severity="error" sx={{ mb: 2 }}>
          {getErrorMessage(createMutation.error)}
        </Alert>
      ) : null}

      <Tabs value={tab} onChange={(_, value) => setTab(value as number)} sx={{ mb: 2 }}>
        <Tab label="Donors" />
        <Tab label="Geographies" />
        <Tab label="Crises" />
        <Tab label="Sectors" />
      </Tabs>

      {tab === 0 && (
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="h2" component="h2" gutterBottom>
            Donors
          </Typography>
          {donorsQuery.isLoading ? <LoadingState /> : null}
          {donorsQuery.isError ? <ErrorState error={donorsQuery.error} /> : null}
          {donorsQuery.data && donorsQuery.data.length === 0 ? <EmptyState title="No donors" /> : null}
          {donorsQuery.data?.map((donor) => (
            <Stack key={donor.id} direction="row" justifyContent="space-between" alignItems="center" sx={{ py: 0.75, borderBottom: '1px solid', borderColor: 'divider', '&:last-of-type': { borderBottom: 0 } }}>
              <Typography variant="body1">{donor.name}</Typography>
              <Typography variant="caption" color="text.secondary">
                {donor.aliases.length > 0 ? `aliases: ${donor.aliases.join(', ')}` : ''}
              </Typography>
            </Stack>
          ))}
        </Paper>
      )}

      {tab === 1 && (
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="h2" component="h2" gutterBottom>
            Geographies
          </Typography>
          {geographiesQuery.isLoading ? <LoadingState /> : null}
          {geographiesQuery.isError ? <ErrorState error={geographiesQuery.error} /> : null}
          {geographiesQuery.data && geographiesQuery.data.length === 0 ? <EmptyState title="No geographies" /> : null}
          {geographiesQuery.data?.map((geo) => (
            <Stack key={geo.id} direction="row" justifyContent="space-between" alignItems="center" sx={{ py: 0.75, borderBottom: '1px solid', borderColor: 'divider', '&:last-of-type': { borderBottom: 0 } }}>
              <Typography variant="body1">{geo.name}</Typography>
              <Typography variant="caption" color="text.secondary">
                {geo.code} · {geo.codeSystem}
              </Typography>
            </Stack>
          ))}
        </Paper>
      )}

      {tab === 2 && (
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="h2" component="h2" gutterBottom>
            Crises
          </Typography>
          {crisesQuery.isLoading ? <LoadingState /> : null}
          {crisesQuery.isError ? <ErrorState error={crisesQuery.error} /> : null}
          {crisesQuery.data && crisesQuery.data.length === 0 ? <EmptyState title="No crises" /> : null}
          {crisesQuery.data?.map((crisis) => (
            <Stack key={crisis.id} direction="row" justifyContent="space-between" alignItems="center" sx={{ py: 0.75, borderBottom: '1px solid', borderColor: 'divider', '&:last-of-type': { borderBottom: 0 } }}>
              <Typography variant="body1">{crisis.name}</Typography>
              <Typography variant="caption" color="text.secondary">
                {crisis.code ?? ''}
              </Typography>
            </Stack>
          ))}
        </Paper>
      )}

      {tab === 3 && (
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Typography variant="h2" component="h2" gutterBottom>
            Sectors
          </Typography>
          {sectorsQuery.isLoading ? <LoadingState /> : null}
          {sectorsQuery.isError ? <ErrorState error={sectorsQuery.error} /> : null}
          {sectorsQuery.data && sectorsQuery.data.length === 0 ? <EmptyState title="No sectors" /> : null}
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }}>
            {sectorsQuery.data?.map((sector) => (
              <Box
                key={sector.id}
                sx={{
                  px: 1,
                  py: 0.5,
                  borderRadius: 1,
                  bgcolor: 'background.default',
                  border: '1px solid',
                  borderColor: 'divider',
                  fontSize: '0.8125rem',
                }}
              >
                {labelFor(sectorLabels, sector.name)}
                <Typography variant="caption" color="text.secondary" component="span" sx={{ ml: 0.5 }}>
                  v{sector.taxonomyVersion}
                </Typography>
              </Box>
            ))}
          </Stack>
        </Paper>
      )}

      <Dialog open={createOpen} onClose={() => setCreateOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>{dialogTitle}</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ mt: 0.5 }}>
            {tab === 0 && (
              <>
                <TextField label="Name" required value={donorName} onChange={(e) => setDonorName(e.target.value)} autoFocus />
                <TextField label="Aliases (comma-separated)" value={donorAliases} onChange={(e) => setDonorAliases(e.target.value)} />
              </>
            )}
            {tab === 1 && (
              <>
                <TextField label="Code" required value={geoCode} onChange={(e) => setGeoCode(e.target.value)} autoFocus />
                <TextField select label="Code system" value={geoSystem} onChange={(e) => setGeoSystem(e.target.value)}>
                  {CODE_SYSTEMS.map((system) => (
                    <MenuItem key={system} value={system}>{system}</MenuItem>
                  ))}
                </TextField>
                <TextField label="Name" required value={geoName} onChange={(e) => setGeoName(e.target.value)} />
              </>
            )}
            {tab === 2 && (
              <>
                <TextField label="Name" required value={crisisName} onChange={(e) => setCrisisName(e.target.value)} autoFocus />
                <TextField label="Code (optional)" value={crisisCode} onChange={(e) => setCrisisCode(e.target.value)} />
              </>
            )}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateOpen(false)}>Cancel</Button>
          <Button variant="contained" disabled={createMutation.isPending} onClick={submitCreate}>
            Create
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

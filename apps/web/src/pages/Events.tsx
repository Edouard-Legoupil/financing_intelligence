import { useState } from 'react';
import { useInfiniteQuery } from '@tanstack/react-query';
import { Link as RouterLink } from 'react-router-dom';
import Box from '@mui/material/Box';
import Grid from '@mui/material/Grid';
import Paper from '@mui/material/Paper';
import TextField from '@mui/material/TextField';
import MenuItem from '@mui/material/MenuItem';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import ClearIcon from '@mui/icons-material/Clear';
import { api, queryString } from '../api/client';
import type { FundingEventSummary, Page } from '../api/types';
import { useDebounce } from '../hooks/useDebounce';
import { formatDate, formatMoney } from '../utils/format';
import {
  eventTypeLabels,
  labelFor,
  lifecycleStatusLabels,
  reviewStateLabels,
  statusTone,
} from '../utils/labels';
import PageHeader from '../components/PageHeader';
import ConfidenceBadge from '../components/ConfidenceBadge';
import StatusChip from '../components/StatusChip';
import { LoadingState, ErrorState, EmptyState } from '../components/State';

const minConfidenceOptions = [
  { value: '', label: 'Any confidence' },
  { value: '0.5', label: '≥ 50%' },
  { value: '0.65', label: '≥ 65%' },
  { value: '0.85', label: '≥ 85%' },
];

export default function Events() {
  const [q, setQ] = useState('');
  const [donor, setDonor] = useState('');
  const [eventType, setEventType] = useState('');
  const [status, setStatus] = useState('');
  const [reviewState, setReviewState] = useState('');
  const [currency, setCurrency] = useState('');
  const [minConfidence, setMinConfidence] = useState('');

  const debouncedQ = useDebounce(q);
  const debouncedDonor = useDebounce(donor);

  const {
    data,
    isLoading,
    isError,
    error,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
  } = useInfiniteQuery({
    queryKey: ['events', 'list', debouncedQ, debouncedDonor, eventType, status, reviewState, currency, minConfidence],
    queryFn: ({ pageParam }) => {
      const params = queryString({
        q: debouncedQ || null,
        donor: debouncedDonor || null,
        event_type: eventType || null,
        status: status || null,
        review_state: reviewState || null,
        currency: currency || null,
        min_confidence: minConfidence ? Number(minConfidence) : null,
        limit: 25,
        cursor: pageParam,
      });
      return api.get<Page<FundingEventSummary>>(`/funding-events${params}`);
    },
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) => lastPage.next_cursor ?? undefined,
  });

  const events = data?.pages.flatMap((page) => page.items) ?? [];
  const total = data?.pages[0]?.total ?? null;

  const resetFilters = () => {
    setQ('');
    setDonor('');
    setEventType('');
    setStatus('');
    setReviewState('');
    setCurrency('');
    setMinConfidence('');
  };

  const hasActiveFilters = Boolean(q || donor || eventType || status || reviewState || currency || minConfidence);

  return (
    <Box>
      <PageHeader title="Funding events" description="Search and filter structured financing facts with exact evidence." />

      <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} sm={6} md={4}>
            <TextField
              fullWidth
              label="Search text"
              placeholder="Title, source, status…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <TextField
              fullWidth
              label="Donor"
              placeholder="e.g. European Union"
              value={donor}
              onChange={(e) => setDonor(e.target.value)}
            />
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <TextField
              fullWidth
              select
              label="Event type"
              value={eventType}
              onChange={(e) => setEventType(e.target.value)}
            >
              <MenuItem value="">Any type</MenuItem>
              {Object.entries(eventTypeLabels).map(([value, label]) => (
                <MenuItem key={value} value={value}>
                  {label}
                </MenuItem>
              ))}
            </TextField>
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <TextField
              fullWidth
              select
              label="Status"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
            >
              <MenuItem value="">Any status</MenuItem>
              {Object.entries(lifecycleStatusLabels).map(([value, label]) => (
                <MenuItem key={value} value={value}>
                  {label}
                </MenuItem>
              ))}
            </TextField>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <TextField
              fullWidth
              select
              label="Review state"
              value={reviewState}
              onChange={(e) => setReviewState(e.target.value)}
            >
              <MenuItem value="">Any state</MenuItem>
              {Object.entries(reviewStateLabels).map(([value, label]) => (
                <MenuItem key={value} value={value}>
                  {label}
                </MenuItem>
              ))}
            </TextField>
          </Grid>
          <Grid item xs={12} sm={6} md={2}>
            <TextField
              fullWidth
              label="Currency"
              placeholder="USD"
              value={currency}
              onChange={(e) => setCurrency(e.target.value.toUpperCase())}
            />
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <TextField
              fullWidth
              select
              label="Min confidence"
              value={minConfidence}
              onChange={(e) => setMinConfidence(e.target.value)}
            >
              {minConfidenceOptions.map((option) => (
                <MenuItem key={option.value} value={option.value}>
                  {option.label}
                </MenuItem>
              ))}
            </TextField>
          </Grid>
          <Grid item xs={12} sm={6} md={4}>
            <Stack direction="row" spacing={1}>
              <Button variant="outlined" startIcon={<ClearIcon />} onClick={resetFilters} disabled={!hasActiveFilters}>
                Reset
              </Button>
            </Stack>
          </Grid>
        </Grid>
      </Paper>

      <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
        {total !== null ? `${total} result${total === 1 ? '' : 's'}` : 'Results'}
      </Typography>

      {isLoading ? <LoadingState /> : null}
      {isError ? <ErrorState error={error} /> : null}
      {!isLoading && !isError && events.length === 0 ? (
        <EmptyState title="No matching events" message="Try adjusting the filters." />
      ) : null}

      {events.map((event) => (
        <Paper key={event.id} sx={{ p: 2, mb: 1.5 }}>
          <Stack direction="row" justifyContent="space-between" alignItems="flex-start" gap={1}>
            <Box sx={{ minWidth: 0 }}>
              <Typography
                variant="h3"
                component={RouterLink}
                to={`/events/${event.id}`}
                sx={{ textDecoration: 'none', '&:hover': { textDecoration: 'underline' } }}
              >
                {event.title ?? event.id}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                {event.donors.join(', ') || 'Unspecified donor'} ·{' '}
                {event.amount ? formatMoney(event.amount.value, event.amount.currency) : 'No amount'} ·{' '}
                {formatDate(event.announcementDate)} · {event.evidenceCount} evidence span
                {event.evidenceCount === 1 ? '' : 's'}
              </Typography>
            </Box>
            <ConfidenceBadge confidence={event.confidence} />
          </Stack>
          <Stack direction="row" spacing={1} sx={{ mt: 1.5, flexWrap: 'wrap', gap: 1 }}>
            <StatusChip tone={statusTone('lifecycleStatus', event.status)} label={labelFor(lifecycleStatusLabels, event.status, 'No status')} />
            <StatusChip tone={statusTone('reviewState', event.reviewState)} label={labelFor(reviewStateLabels, event.reviewState)} />
            <StatusChip tone="info" label={labelFor(eventTypeLabels, event.eventType)} />
          </Stack>
        </Paper>
      ))}

      {hasNextPage ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 3 }}>
          <Button variant="outlined" onClick={() => fetchNextPage()} disabled={isFetchingNextPage}>
            {isFetchingNextPage ? 'Loading more…' : 'Load more'}
          </Button>
        </Box>
      ) : null}
      {!hasNextPage && events.length > 0 ? (
        <Typography variant="body2" color="text.secondary" align="center" sx={{ mt: 2 }}>
          End of results.
        </Typography>
      ) : null}
    </Box>
  );
}

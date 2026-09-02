import { useQuery } from '@tanstack/react-query';
import { Link as RouterLink } from 'react-router-dom';
import Box from '@mui/material/Box';
import Grid from '@mui/material/Grid';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import { api } from '../api/client';
import type {
  DigestOut,
  FundingEventSummary,
  Page,
  ReviewQueueItem,
  SourceOut,
} from '../api/types';
import { useRole, roleCan } from '../hooks/useRole';
import { formatDate, formatMoney } from '../utils/format';
import { digestStatusLabels, labelFor, reviewStateLabels, statusTone } from '../utils/labels';
import PageHeader from '../components/PageHeader';
import ConfidenceBadge from '../components/ConfidenceBadge';
import StatusChip from '../components/StatusChip';
import { LoadingState, ErrorState, EmptyState } from '../components/State';

function StatCard({
  label,
  value,
  hint,
}: {
  label: string;
  value: string | number;
  hint?: string;
}) {
  return (
    <Paper variant="outlined" sx={{ p: 2, height: '100%' }}>
      <Typography variant="caption" color="text.secondary" component="div">
        {label}
      </Typography>
      <Typography variant="h2" component="div" sx={{ my: 0.5 }}>
        {value}
      </Typography>
      {hint ? (
        <Typography variant="caption" color="text.secondary">
          {hint}
        </Typography>
      ) : null}
    </Paper>
  );
}

export default function Dashboard() {
  const { role } = useRole();
  const canReview = roleCan(role, 'analyst');

  const eventsQuery = useQuery({
    queryKey: ['events', 'dashboard'],
    queryFn: () => api.get<Page<FundingEventSummary>>('/funding-events?limit=8'),
  });

  const publishedQuery = useQuery({
    queryKey: ['events', 'published-count'],
    queryFn: () =>
      api.get<Page<FundingEventSummary>>('/funding-events?review_state=published&limit=1'),
  });

  const reviewQuery = useQuery({
    queryKey: ['review-queue', 'preview'],
    queryFn: () => api.get<{ items: ReviewQueueItem[] }>('/review-queue?limit=5'),
    enabled: canReview,
  });

  const sourcesQuery = useQuery({
    queryKey: ['sources'],
    queryFn: () => api.get<SourceOut[]>('/sources'),
  });

  const digestsQuery = useQuery({
    queryKey: ['digests'],
    queryFn: () => api.get<DigestOut[]>('/digests'),
  });

  const totalEvents = eventsQuery.data?.total ?? null;
  const publishedCount = publishedQuery.data?.total ?? null;
  const queueCount = reviewQuery.data?.items.length ?? null;
  const sourceCount = sourcesQuery.data?.length ?? null;
  const digestCount = digestsQuery.data?.length ?? null;

  const stats = [
    { label: 'Funding events', value: totalEvents ?? '—', hint: 'indexed records' },
    { label: 'Published', value: publishedCount ?? '—', hint: 'visible to viewers' },
    { label: 'Awaiting review', value: canReview ? (queueCount ?? '—') : '—', hint: canReview ? 'top of queue' : 'analyst role' },
    { label: 'Sources', value: sourceCount ?? '—', hint: 'approved sources' },
    { label: 'Digests', value: digestCount ?? '—', hint: 'analyst digests' },
  ];

  return (
    <Box>
      <PageHeader
        title="Dashboard"
        description="Evidence-first overview of humanitarian and refugee financing intelligence."
        actions={
          <Button component={RouterLink} to="/events" variant="contained" endIcon={<ArrowForwardIcon />}>
            Browse events
          </Button>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        {stats.map((stat) => (
          <Grid item xs={12} sm={6} md={4} key={stat.label}>
            <StatCard label={stat.label} value={stat.value} hint={stat.hint} />
          </Grid>
        ))}
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={12} md={7}>
          <Paper variant="outlined" sx={{ p: 2 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
              <Typography variant="h2" component="h2">
                Recently updated
              </Typography>
              <Button component={RouterLink} to="/events" size="small">
                View all
              </Button>
            </Stack>
            {eventsQuery.isLoading ? <LoadingState /> : null}
            {eventsQuery.isError ? <ErrorState error={eventsQuery.error} /> : null}
            {eventsQuery.data && eventsQuery.data.items.length === 0 ? (
              <EmptyState title="No funding events yet" message="Run the seed or ingest a source." />
            ) : null}
            {eventsQuery.data?.items.map((event) => (
              <Paper
                key={event.id}
                component={RouterLink}
                to={`/events/${event.id}`}
                sx={{
                  display: 'block',
                  p: 1.5,
                  mb: 1,
                  textDecoration: 'none',
                  bgcolor: 'background.default',
                  '&:hover': { bgcolor: 'action.hover' },
                }}
              >
                <Stack direction="row" justifyContent="space-between" alignItems="flex-start" gap={1}>
                  <Box sx={{ minWidth: 0 }}>
                    <Typography variant="subtitle1" sx={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {event.title ?? event.id}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      {event.donors.join(', ') || 'Unspecified donor'} ·{' '}
                      {event.amount ? formatMoney(event.amount.value, event.amount.currency) : 'No amount'} ·{' '}
                      {formatDate(event.announcementDate)}
                    </Typography>
                  </Box>
                  <ConfidenceBadge confidence={event.confidence} />
                </Stack>
              </Paper>
            ))}
          </Paper>
        </Grid>

        <Grid item xs={12} md={5}>
          <Paper variant="outlined" sx={{ p: 2, mb: 2 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
              <Typography variant="h2" component="h2">
                Review queue
              </Typography>
              {canReview ? (
                <Button component={RouterLink} to="/review" size="small">
                  Open queue
                </Button>
              ) : null}
            </Stack>
            {!canReview ? (
              <Typography variant="body2" color="text.secondary">
                The review queue requires an analyst role.
              </Typography>
            ) : reviewQuery.isLoading ? (
              <LoadingState />
            ) : reviewQuery.isError ? (
              <ErrorState error={reviewQuery.error} />
            ) : reviewQuery.data && reviewQuery.data.items.length === 0 ? (
              <EmptyState title="Queue is clear" />
            ) : (
              reviewQuery.data?.items.map((item) => (
                <Stack
                  key={item.eventId}
                  direction="row"
                  justifyContent="space-between"
                  alignItems="center"
                  sx={{ py: 1, borderBottom: '1px solid', borderColor: 'divider', '&:last-of-type': { borderBottom: 0 } }}
                >
                  <Box sx={{ minWidth: 0 }}>
                    <Typography
                      component={RouterLink}
                      to={`/events/${item.eventId}`}
                      variant="subtitle2"
                      sx={{ display: 'block', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}
                    >
                      {item.title ?? item.eventId}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {item.donorNames.join(', ') || 'Unspecified donor'}
                    </Typography>
                  </Box>
                  <Stack direction="row" spacing={1} alignItems="center">
                    <StatusChip tone={statusTone('reviewState', item.reviewState)} label={labelFor(reviewStateLabels, item.reviewState)} />
                    <Typography variant="caption" color="text.secondary">
                      {Math.round(item.confidence * 100)}%
                    </Typography>
                  </Stack>
                </Stack>
              ))
            )}
          </Paper>

          <Paper variant="outlined" sx={{ p: 2 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
              <Typography variant="h2" component="h2">
                Latest digests
              </Typography>
              <Button component={RouterLink} to="/digests" size="small">
                View all
              </Button>
            </Stack>
            {digestsQuery.isLoading ? <LoadingState /> : null}
            {digestsQuery.isError ? <ErrorState error={digestsQuery.error} /> : null}
            {digestsQuery.data && digestsQuery.data.length === 0 ? (
              <EmptyState title="No digests yet" />
            ) : null}
            {digestsQuery.data?.slice(0, 4).map((digest) => (
              <Stack
                key={digest.id}
                direction="row"
                justifyContent="space-between"
                alignItems="center"
                sx={{ py: 1, borderBottom: '1px solid', borderColor: 'divider', '&:last-of-type': { borderBottom: 0 } }}
              >
                <Box sx={{ minWidth: 0 }}>
                  <Typography
                    component={RouterLink}
                    to={`/digests/${digest.id}`}
                    variant="subtitle2"
                    sx={{ display: 'block', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}
                  >
                    {digest.title}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {formatDate(digest.dateFrom)} → {formatDate(digest.dateTo)}
                  </Typography>
                </Box>
                <StatusChip tone={statusTone('digestStatus', digest.status)} label={labelFor(digestStatusLabels, digest.status)} />
              </Stack>
            ))}
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
}

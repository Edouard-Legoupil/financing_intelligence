import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import Link from '@mui/material/Link';
import Dialog from '@mui/material/Dialog';
import DialogTitle from '@mui/material/DialogTitle';
import DialogContent from '@mui/material/DialogContent';
import Alert from '@mui/material/Alert';
import VisibilityIcon from '@mui/icons-material/Visibility';
import RefreshIcon from '@mui/icons-material/Refresh';
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import { api, getErrorMessage } from '../api/client';
import type { DocumentContentOut, DocumentOut } from '../api/types';
import { useRole, roleCan } from '../hooks/useRole';
import { formatBytes, formatDateTime } from '../utils/format';
import { documentStatusLabels, labelFor, statusTone } from '../utils/labels';
import PageHeader from '../components/PageHeader';
import StatusChip from '../components/StatusChip';
import { LoadingState, ErrorState, EmptyState } from '../components/State';

export default function Documents() {
  const { role } = useRole();
  const canReprocess = roleCan(role, 'analyst', 'source_admin');
  const queryClient = useQueryClient();

  const [viewingId, setViewingId] = useState<string | null>(null);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['documents'],
    queryFn: () => api.get<DocumentOut[]>('/documents?limit=100'),
  });

  const contentQuery = useQuery({
    queryKey: ['document-content', viewingId],
    queryFn: () => api.get<DocumentContentOut>(`/documents/${viewingId}/content`),
    enabled: Boolean(viewingId),
  });

  const reprocessMutation = useMutation({
    mutationFn: (id: string) => api.post<{ processingRunId: string; status: string }>(`/documents/${id}/reprocess`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['documents'] }),
  });

  if (isLoading) return <LoadingState />;
  if (isError) return <ErrorState error={error} />;

  const documents = data ?? [];

  return (
    <Box>
      <PageHeader
        title="Documents"
        description="Imported source documents with immutable IDs and content hashes."
      />

      {reprocessMutation.isError ? (
        <Alert severity="error" sx={{ mb: 2 }}>
          {getErrorMessage(reprocessMutation.error)}
        </Alert>
      ) : null}

      {documents.length === 0 ? (
        <EmptyState title="No documents" message="Ingest a source to populate documents." />
      ) : (
        documents.map((doc) => (
          <Paper key={doc.id} sx={{ p: 2, mb: 1.5 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="flex-start" gap={2}>
              <Box sx={{ minWidth: 0 }}>
                <Stack direction="row" spacing={1} alignItems="center" sx={{ flexWrap: 'wrap', gap: 1 }}>
                  <Typography variant="h3" sx={{ wordBreak: 'break-word' }}>
                    {doc.title ?? doc.id}
                  </Typography>
                  <StatusChip tone={statusTone('documentStatus', doc.status)} label={labelFor(documentStatusLabels, doc.status)} />
                </Stack>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                  source {doc.sourceId} · {doc.language ?? 'unknown language'} · {doc.contentType ?? 'unknown type'} · {formatBytes(doc.sizeBytes)}
                </Typography>
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                  Imported {formatDateTime(doc.createdAt)} · published {formatDateTime(doc.publishedAt)}
                </Typography>
                {doc.canonicalUrl ? (
                  <Link href={doc.canonicalUrl} target="_blank" rel="noreferrer" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.5, mt: 0.5 }}>
                    {doc.canonicalUrl}
                    <OpenInNewIcon sx={{ fontSize: 14 }} />
                  </Link>
                ) : null}
              </Box>
              <Stack direction="row" spacing={1} sx={{ flexShrink: 0 }}>
                <Button size="small" startIcon={<VisibilityIcon />} onClick={() => setViewingId(doc.id)}>
                  View
                </Button>
                {canReprocess ? (
                  <Button size="small" variant="outlined" startIcon={<RefreshIcon />} onClick={() => reprocessMutation.mutate(doc.id)}>
                    Reprocess
                  </Button>
                ) : null}
              </Stack>
            </Stack>
          </Paper>
        ))
      )}

      <Dialog open={viewingId !== null} onClose={() => setViewingId(null)} fullWidth maxWidth="lg">
        <DialogTitle>Document content</DialogTitle>
        <DialogContent>
          {contentQuery.isLoading ? <LoadingState /> : null}
          {contentQuery.isError ? <ErrorState error={contentQuery.error} /> : null}
          {contentQuery.data ? (
            <Box>
              <Typography variant="caption" color="text.secondary" component="div" sx={{ mb: 1 }}>
                content hash {contentQuery.data.contentHash}
              </Typography>
              <Box
                component="pre"
                sx={{
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                  fontFamily: 'inherit',
                  fontSize: '0.875rem',
                  bgcolor: 'background.default',
                  p: 2,
                  borderRadius: 1,
                  maxHeight: 520,
                  overflow: 'auto',
                  m: 0,
                }}
              >
                {contentQuery.data.text || '(empty document text)'}
              </Box>
            </Box>
          ) : null}
        </DialogContent>
      </Dialog>
    </Box>
  );
}

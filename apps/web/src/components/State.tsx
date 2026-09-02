import Box from '@mui/material/Box';
import CircularProgress from '@mui/material/CircularProgress';
import Typography from '@mui/material/Typography';
import Alert from '@mui/material/Alert';
import InboxOutlinedIcon from '@mui/icons-material/InboxOutlined';
import { getErrorMessage } from '../api/client';

export function LoadingState({ label = 'Loading…' }: { label?: string }) {
  return (
    <Box
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 2,
        py: 6,
        justifyContent: 'center',
        color: 'text.secondary',
      }}
      role="status"
    >
      <CircularProgress size={24} aria-hidden="true" />
      <Typography variant="body2">{label}</Typography>
    </Box>
  );
}

export function ErrorState({
  error,
  onRetry,
}: {
  error: unknown;
  onRetry?: () => void;
}) {
  return (
    <Alert
      severity="error"
      role="alert"
      action={
        onRetry ? (
          <Typography
            component="button"
            onClick={onRetry}
            sx={{
              background: 'none',
              border: 'none',
              cursor: 'pointer',
              color: 'inherit',
              fontWeight: 600,
              textDecoration: 'underline',
              fontSize: '0.875rem',
            }}
          >
            Retry
          </Typography>
        ) : undefined
      }
    >
      {getErrorMessage(error)}
    </Alert>
  );
}

export function EmptyState({
  title = 'Nothing here yet',
  message,
}: {
  title?: string;
  message?: string;
}) {
  return (
    <Box
      sx={{
        py: 6,
        textAlign: 'center',
        color: 'text.secondary',
        border: '1px dashed',
        borderColor: 'divider',
        borderRadius: 2,
        px: 2,
      }}
    >
      <InboxOutlinedIcon sx={{ fontSize: 40, mb: 1, color: 'text.disabled' }} aria-hidden="true" />
      <Typography variant="subtitle1" color="text.primary">
        {title}
      </Typography>
      {message ? <Typography variant="body2">{message}</Typography> : null}
    </Box>
  );
}

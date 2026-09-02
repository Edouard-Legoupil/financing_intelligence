import Box from '@mui/material/Box';
import type { Tone } from '../utils/labels';

const toneStyles: Record<Tone, { bg: string; fg: string; border: string }> = {
  success: { bg: '#DFF3EF', fg: '#006B5D', border: '#B2E0D6' },
  warning: { bg: '#FFF7D6', fg: '#6E5900', border: '#F0E6A8' },
  error: { bg: '#FDEAEE', fg: '#A61F33', border: '#F5C6CE' },
  info: { bg: '#E3F1FA', fg: '#005A94', border: '#BBDCF1' },
  neutral: { bg: '#E6E6E6', fg: '#4A4A4A', border: '#CCCCCC' },
};

export default function StatusChip({
  label,
  tone = 'neutral',
}: {
  label: string;
  tone?: Tone;
}) {
  const styles = toneStyles[tone];
  return (
    <Box
      component="span"
      sx={{
        display: 'inline-flex',
        alignItems: 'center',
        px: 1,
        py: 0.25,
        borderRadius: 999,
        fontSize: '0.75rem',
        fontWeight: 700,
        lineHeight: 1.5,
        color: styles.fg,
        backgroundColor: styles.bg,
        border: `1px solid ${styles.border}`,
        whiteSpace: 'nowrap',
      }}
    >
      {label}
    </Box>
  );
}

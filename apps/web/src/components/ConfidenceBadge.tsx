import Box from '@mui/material/Box';
import type { ConfidenceBlock } from '../api/types';
import { confidenceLabels, labelFor } from '../utils/labels';
import { formatPercent } from '../utils/format';

const toneStyles = {
  high: { bg: '#DFF3EF', fg: '#006B5D', border: '#B2E0D6' },
  medium: { bg: '#FFF7D6', fg: '#6E5900', border: '#F0E6A8' },
  low: { bg: '#FDEAEE', fg: '#A61F33', border: '#F5C6CE' },
} as const;

export default function ConfidenceBadge({ confidence }: { confidence: ConfidenceBlock }) {
  const label = confidence.label in toneStyles ? confidence.label : 'low';
  const tone = toneStyles[label as keyof typeof toneStyles];
  return (
    <Box
      component="span"
      sx={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 0.5,
        px: 1,
        py: 0.25,
        borderRadius: 999,
        fontSize: '0.75rem',
        fontWeight: 700,
        lineHeight: 1.5,
        color: tone.fg,
        backgroundColor: tone.bg,
        border: `1px solid ${tone.border}`,
        whiteSpace: 'nowrap',
      }}
      title={`Overall confidence ${formatPercent(confidence.overall)}`}
    >
      {labelFor(confidenceLabels, confidence.label)}
      <Box component="span" sx={{ opacity: 0.75, fontWeight: 600 }}>
        {formatPercent(confidence.overall)}
      </Box>
    </Box>
  );
}

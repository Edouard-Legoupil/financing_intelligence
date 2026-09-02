import Box from '@mui/material/Box';
import { brand } from '../theme';

export default function SkipLink() {
  return (
    <Box
      component="a"
      href="#main-content"
      sx={{
        position: 'absolute',
        top: 8,
        left: 8,
        zIndex: 3000,
        px: 2,
        py: 1.5,
        bgcolor: brand.white,
        color: brand.navy,
        border: `2px solid ${brand.blue}`,
        borderRadius: 1,
        fontWeight: 600,
        textDecoration: 'none',
        transform: 'translateY(-200%)',
        transition: 'transform 0.15s ease-in-out',
        '&:focus': { transform: 'translateY(0)' },
      }}
    >
      Skip to main content
    </Box>
  );
}

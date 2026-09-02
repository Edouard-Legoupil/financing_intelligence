import { createTheme } from '@mui/material/styles';
import type { ThemeOptions } from '@mui/material/styles';

/**
 * UNHCR visual identity tokens (see spec, "Frontend attributes").
 *
 * Primary blue, navy, white surfaces, neutral greys, and restrained accents.
 * The exact accent values are kept here as `brand` tokens and used where they
 * can be rendered accessibly (as fills, underlines and highlights). Semantic
 * MUI palette colours use darker, AA-conformant shades so that button and
 * status text remain readable on white and on the accent backgrounds.
 */
export const brand = {
  blue: '#0072BC',
  navy: '#18375F',
  white: '#FFFFFF',
  greyDark: '#666666',
  greyMid: '#CCCCCC',
  greyLight: '#E6E6E6',
  green: '#00B398',
  red: '#EF4A60',
  yellow: '#FAEB00',
} as const;

export const fontFamily = [
  'Proxima Nova',
  'Lato',
  'Arial',
  'Helvetica',
  'sans-serif',
].join(',');

const themeOptions: ThemeOptions = {
  palette: {
    mode: 'light',
    primary: {
      main: brand.blue,
      light: '#3391C9',
      dark: '#005A94',
      contrastText: brand.white,
    },
    secondary: {
      main: brand.green,
      light: '#33C4B0',
      dark: '#008C7A',
      contrastText: brand.white,
    },
    error: {
      main: '#D42B44',
      light: brand.red,
      dark: '#A61F33',
      contrastText: brand.white,
    },
    warning: {
      main: '#9A7D00',
      light: '#C9A900',
      dark: '#6E5900',
      contrastText: brand.white,
    },
    success: {
      main: '#008C7A',
      light: '#33C4B0',
      dark: '#006B5D',
      contrastText: brand.white,
    },
    info: {
      main: brand.blue,
      light: '#4C9BD6',
      dark: brand.navy,
      contrastText: brand.white,
    },
    background: {
      default: '#F5F6F8',
      paper: brand.white,
    },
    text: {
      primary: brand.navy,
      secondary: brand.greyDark,
      disabled: '#9B9B9B',
    },
    divider: brand.greyMid,
  },
  typography: {
    fontFamily,
    h1: { fontWeight: 700, fontSize: '1.75rem', lineHeight: 1.25, color: brand.navy },
    h2: { fontWeight: 700, fontSize: '1.375rem', lineHeight: 1.3, color: brand.navy },
    h3: { fontWeight: 700, fontSize: '1.125rem', lineHeight: 1.35, color: brand.navy },
    h4: { fontWeight: 700, fontSize: '1rem', lineHeight: 1.4, color: brand.navy },
    h5: { fontWeight: 700, fontSize: '0.9375rem', lineHeight: 1.4, color: brand.navy },
    h6: { fontWeight: 700, fontSize: '0.875rem', lineHeight: 1.4, color: brand.navy },
    subtitle1: { fontWeight: 600, color: brand.navy },
    subtitle2: { fontWeight: 600, color: brand.greyDark },
    body1: { color: brand.navy },
    body2: { color: brand.greyDark },
    button: { fontWeight: 600, textTransform: 'none' },
    caption: { color: brand.greyDark },
  },
  shape: { borderRadius: 4 },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        html: { height: '100%', WebkitFontSmoothing: 'antialiased' },
        body: { minHeight: '100%', backgroundColor: '#F5F6F8' },
        // Visible, consistent focus rings for keyboard users (skip-link and
        // every interactive control share this treatment).
        '*:focus-visible': {
          outline: `2px solid ${brand.blue}`,
          outlineOffset: '2px',
          borderRadius: '2px',
        },
        '@media (prefers-reduced-motion: reduce)': {
          '*, *::before, *::after': {
            animationDuration: '0.01ms !important',
            animationIterationCount: '1 !important',
            transitionDuration: '0.01ms !important',
            scrollBehavior: 'auto !important',
          },
        },
      },
    },
    // 44px minimum touch targets for primary controls.
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: { minHeight: 44, textTransform: 'none', fontWeight: 600, borderRadius: 4 },
        sizeSmall: { minHeight: 36 },
      },
    },
    MuiIconButton: {
      styleOverrides: {
        root: { minWidth: 44, minHeight: 44 },
        sizeSmall: { minWidth: 36, minHeight: 36 },
      },
    },
    MuiTab: {
      styleOverrides: {
        root: { minHeight: 44, textTransform: 'none', fontWeight: 600 },
      },
    },
    MuiMenuItem: {
      styleOverrides: {
        root: { minHeight: 44 },
      },
    },
    MuiListItemButton: {
      styleOverrides: {
        root: { minHeight: 44 },
      },
    },
    MuiLink: {
      defaultProps: { underline: 'hover' },
    },
  },
};

export const theme = createTheme(themeOptions);

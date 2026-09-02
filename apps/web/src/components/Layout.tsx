import { useState } from 'react';
import type { ReactNode } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import AppBar from '@mui/material/AppBar';
import Box from '@mui/material/Box';
import Toolbar from '@mui/material/Toolbar';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Menu from '@mui/material/Menu';
import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import KeyboardArrowDownIcon from '@mui/icons-material/KeyboardArrowDown';
import DashboardIcon from '@mui/icons-material/Dashboard';
import SearchIcon from '@mui/icons-material/Search';
import AssignmentIcon from '@mui/icons-material/Assignment';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import NotificationsActiveIcon from '@mui/icons-material/NotificationsActive';
import ArticleIcon from '@mui/icons-material/Article';
import RssFeedIcon from '@mui/icons-material/RssFeed';
import FolderOpenIcon from '@mui/icons-material/FolderOpen';
import PublicIcon from '@mui/icons-material/Public';
import SkipLink from './SkipLink';
import { brand } from '../theme';
import { useRole, roleCan, ROLES } from '../hooks/useRole';
import type { Role } from '../hooks/useRole';

interface NavItem {
  to: string;
  label: string;
  icon: ReactNode;
  allowed: (role: Role) => boolean;
}

const navItems: NavItem[] = [
  { to: '/', label: 'Dashboard', icon: <DashboardIcon />, allowed: () => true },
  { to: '/events', label: 'Events', icon: <SearchIcon />, allowed: () => true },
  { to: '/review', label: 'Review', icon: <AssignmentIcon />, allowed: (r) => roleCan(r, 'analyst') },
  { to: '/duplicates', label: 'Duplicates', icon: <ContentCopyIcon />, allowed: (r) => roleCan(r, 'analyst') },
  { to: '/alerts', label: 'Alerts', icon: <NotificationsActiveIcon />, allowed: () => true },
  { to: '/digests', label: 'Digests', icon: <ArticleIcon />, allowed: () => true },
  { to: '/sources', label: 'Sources', icon: <RssFeedIcon />, allowed: () => true },
  { to: '/documents', label: 'Documents', icon: <FolderOpenIcon />, allowed: () => true },
  { to: '/entities', label: 'Entities', icon: <PublicIcon />, allowed: () => true },
];

export default function Layout() {
  const { role, setRole } = useRole();
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const visibleItems = navItems.filter((item) => item.allowed(role));

  return (
    <Box sx={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <SkipLink />
      <AppBar position="sticky" sx={{ backgroundColor: brand.navy, boxShadow: 'none' }}>
        <Toolbar sx={{ flexWrap: 'wrap', gap: 1, minHeight: { xs: 56, sm: 64 } }}>
          <Stack direction="row" alignItems="center" spacing={1.25} sx={{ mr: 3 }}>
            <Box
              sx={{
                width: 34,
                height: 34,
                borderRadius: 1,
                backgroundColor: brand.blue,
                display: 'grid',
                placeItems: 'center',
                flexShrink: 0,
              }}
              aria-hidden="true"
            >
              <Typography sx={{ color: brand.white, fontWeight: 800, fontSize: '0.8rem' }}>
                UN
              </Typography>
            </Box>
            <Box>
              <Typography
                component="span"
                sx={{ color: brand.white, fontWeight: 700, letterSpacing: '0.04em', lineHeight: 1 }}
              >
                UNHCR
              </Typography>
              <Typography
                variant="caption"
                component="span"
                sx={{ color: 'rgba(255,255,255,0.72)', display: { xs: 'none', md: 'inline' }, ml: 1 }}
              >
                Refugee Financing Intelligence
              </Typography>
            </Box>
          </Stack>

          <Box
            component="nav"
            aria-label="Primary"
            sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.25, flex: 1 }}
          >
            {visibleItems.map((item) => (
              <Button
                key={item.to}
                component={NavLink}
                to={item.to}
                end={item.to === '/'}
                startIcon={item.icon}
                color="inherit"
                sx={{
                  minHeight: 40,
                  px: 1.25,
                  color: 'rgba(255,255,255,0.85)',
                  '&.active': {
                    color: brand.white,
                    backgroundColor: 'rgba(255,255,255,0.14)',
                    boxShadow: `inset 0 -3px 0 ${brand.blue}`,
                  },
                  '&:hover': { backgroundColor: 'rgba(255,255,255,0.08)' },
                }}
              >
                {item.label}
              </Button>
            ))}
          </Box>

          <Button
            color="inherit"
            onClick={(event) => setAnchorEl(event.currentTarget)}
            endIcon={<KeyboardArrowDownIcon />}
            aria-label={`Current role: ${role.replace('_', ' ')}`}
            sx={{ color: brand.white, border: '1px solid rgba(255,255,255,0.35)' }}
          >
            {role.replace('_', ' ')}
          </Button>
          <Menu
            anchorEl={anchorEl}
            open={Boolean(anchorEl)}
            onClose={() => setAnchorEl(null)}
            anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
            transformOrigin={{ vertical: 'top', horizontal: 'right' }}
          >
            {ROLES.map((candidate) => (
              <MenuItem
                key={candidate}
                selected={candidate === role}
                onClick={() => setRole(candidate)}
              >
                {candidate.replace('_', ' ')}
              </MenuItem>
            ))}
          </Menu>
        </Toolbar>
      </AppBar>

      <Box
        component="main"
        id="main-content"
        tabIndex={-1}
        sx={{ flex: 1, width: '100%', px: { xs: 2, sm: 3 }, py: 3, outline: 'none' }}
      >
        <Box sx={{ maxWidth: 1280, mx: 'auto' }}>
          <Outlet />
        </Box>
      </Box>

      <Box
        component="footer"
        sx={{
          borderTop: `1px solid ${brand.greyMid}`,
          bgcolor: brand.white,
          px: { xs: 2, sm: 3 },
          py: 2,
        }}
      >
        <Box sx={{ maxWidth: 1280, mx: 'auto' }}>
          <Typography variant="caption">
            UNHCR Refugee Financing Intelligence Platform · Reference implementation
          </Typography>
        </Box>
      </Box>
    </Box>
  );
}

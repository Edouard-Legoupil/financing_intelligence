import { Route, Routes, Navigate, Link as RouterLink } from 'react-router-dom';
import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Events from './pages/Events';
import EventDetail from './pages/EventDetail';
import ReviewQueue from './pages/ReviewQueue';
import Duplicates from './pages/Duplicates';
import Alerts from './pages/Alerts';
import Digests from './pages/Digests';
import DigestDetail from './pages/DigestDetail';
import Sources from './pages/Sources';
import Documents from './pages/Documents';
import Entities from './pages/Entities';

function NotFound() {
  return (
    <Box sx={{ py: 8, textAlign: 'center' }}>
      <Typography variant="h1" gutterBottom>
        Page not found
      </Typography>
      <Typography color="text.secondary" sx={{ mb: 3 }}>
        The page you are looking for does not exist.
      </Typography>
      <Button component={RouterLink} to="/" variant="contained">
        Back to dashboard
      </Button>
    </Box>
  );
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="events" element={<Events />} />
        <Route path="events/:id" element={<EventDetail />} />
        <Route path="review" element={<ReviewQueue />} />
        <Route path="duplicates" element={<Duplicates />} />
        <Route path="alerts" element={<Alerts />} />
        <Route path="digests" element={<Digests />} />
        <Route path="digests/:id" element={<DigestDetail />} />
        <Route path="sources" element={<Sources />} />
        <Route path="documents" element={<Documents />} />
        <Route path="entities" element={<Entities />} />
        {/* Backwards-compatible alias for the earlier scaffold route. */}
        <Route path="search" element={<Navigate to="/events" replace />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}

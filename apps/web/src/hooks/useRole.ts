import { useCallback, useState } from 'react';

export const ROLES = [
  'viewer',
  'analyst',
  'source_admin',
  'platform_admin',
  'auditor',
] as const;

export type Role = (typeof ROLES)[number];

const ROLE_HIERARCHY: Record<Role, Role[]> = {
  viewer: ['viewer'],
  analyst: ['viewer', 'analyst'],
  source_admin: ['viewer', 'source_admin'],
  platform_admin: ['viewer', 'analyst', 'source_admin', 'platform_admin'],
  auditor: ['viewer', 'auditor'],
};

export function roleCan(role: Role, ...required: Role[]): boolean {
  const effective = new Set<Role>(ROLE_HIERARCHY[role]);
  return required.some((candidate) => effective.has(candidate));
}

const ROLE_KEY = 'fi.roles';

export function getStoredRole(): Role {
  const stored = localStorage.getItem(ROLE_KEY);
  return (ROLES as readonly string[]).includes(stored ?? '') ? (stored as Role) : 'analyst';
}

export function useRole(): { role: Role; setRole: (role: Role) => void } {
  const [role, setRoleState] = useState<Role>(() => getStoredRole());

  const setRole = useCallback((next: Role) => {
    localStorage.setItem(ROLE_KEY, next);
    setRoleState(next);
    // Role affects which endpoints are authorized, so reload for a clean slate.
    window.location.reload();
  }, []);

  return { role, setRole };
}

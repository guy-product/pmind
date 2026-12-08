import type { Register } from 'claude-code'

// Not a mod and never installed: `claude plugin test` needs a hooks module to load before it runs
// a folder's tests, so mods/shared/tests/ has this one, which hooks nothing. The shared files are
// copied into each mod's hooks/shared/ by scripts/sync_shared.py.
export const register: Register = () => {}

// The verses the rows of /enjambment/ open to (shared/lib/enjambment), made at site build from the
// phrase index and the books. Served at data/enjambment-verses.json.
import type { APIRoute } from 'astro';
import { enjambment } from '../../lib/enjambment-data';

export const GET: APIRoute = () =>
  new Response(JSON.stringify(enjambment().verses), { headers: { 'Content-Type': 'application/json' } });

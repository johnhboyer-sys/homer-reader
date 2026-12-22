// The rows of /enjambment/ (shared/lib/enjambment), made at site build from the
// phrase index and the books. Served at data/enjambment.json.
import type { APIRoute } from 'astro';
import { enjambment } from '../../lib/enjambment-data';

export const GET: APIRoute = () =>
  new Response(JSON.stringify(enjambment().data), { headers: { 'Content-Type': 'application/json' } });

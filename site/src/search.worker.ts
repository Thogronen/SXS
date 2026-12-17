// Background worker for the Technique-set search: the engine's job server (engine/searchpool.js).
import { serve } from "../../engine/searchpool.js";

serve(self as any);

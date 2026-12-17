// Background worker for the relic page: the same worker body as the single-file page, bundled as a module.
import { Valuer } from "../../web/compute.js";
import { workerMain } from "../../web/pool.js";

workerMain(Valuer);

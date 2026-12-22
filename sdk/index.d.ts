export interface InspectEntry {
  path: string;
  kind: "meta" | "section" | "object" | "table" | "list";
  detail: string;
}
export type InspectResult = InspectEntry[];

export class MddbError extends Error {
  readonly code: string;
  constructor(code: string, message: string);
}

export function inspect(filePath: string): Promise<InspectResult>;
export function tables(filePath: string): Promise<string[]>;
export function query(filePath: string, sql: string): Promise<Record<string, unknown>[]>;
export function get(filePath: string, path: string): Promise<unknown>;
export function dump(filePath: string): Promise<Record<string, unknown>>;
export function set(
  filePath: string, path: string, value: unknown,
  opts?: { dryRun?: boolean; json?: boolean },
): Promise<string>;
export function exec(
  filePath: string, sql: string, opts?: { dryRun?: boolean },
): Promise<string>;
export function list(
  action: "check" | "uncheck" | "add", filePath: string, name: string, text: string,
  opts?: { done?: boolean; dryRun?: boolean },
): Promise<string>;

export interface MddbClient {
  inspect: typeof inspect;
  tables: typeof tables;
  query: typeof query;
  get: typeof get;
  dump: typeof dump;
  set: typeof set;
  exec: typeof exec;
  list: typeof list;
  close(): Promise<void>;
}

export function createClient(opts?: { python?: string; cwd?: string }): MddbClient;

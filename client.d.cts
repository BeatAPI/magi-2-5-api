export const MODEL: string;
export interface Input {
  prompt: string;
  duration?: number;
}
export interface Payload extends Required<Input> {
  model: string;
  resolution: "1080p";
  aspect_ratio: "16:9";
  generate_audio: true;
}
export type Done = { id: string; status: "succeeded"; url: string };
interface Comparison {
  target: {
    name: "MAGI-2.5";
    status: "coming_soon";
    verifyBeforeMigration: string[];
  };
}
export interface Draft extends Comparison {
  brief: string;
  dryRun: true;
  baseline: { model: string; request: Payload };
}
export interface Recorded<T> extends Comparison {
  brief?: string;
  dryRun: false;
  baseline: { model: string; task: T };
}
export type Task =
  Done | { id: string; status: "queued" | "processing"; delay: number };
export type Result = Draft | Recorded<Task>;
export function plan(input: Input): Draft;
export function compare(
  input: Input,
  options?: {
    confirmPaid?: boolean;
    apiKey?: string;
    requestId?: string;
    wait?: boolean;
  },
): Promise<Result>;
export function poll(
  id: string,
  apiKey: string,
  initialDelay?: number,
): Promise<Recorded<Done>>;

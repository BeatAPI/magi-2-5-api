export const MODEL: "magi-2.5-beta";
export interface Input {
  prompt: string;
  duration?: number;
  aspect_ratio?: "16:9" | "9:16" | "1:1" | "4:3" | "3:4" | "21:9";
  reference_images?: string[];
  reference_videos?: string[];
  reference_audios?: string[];
  resolution?: "1080p";
  generate_audio?: true;
}
export interface Payload extends Input {
  model: typeof MODEL;
  duration: number;
  aspect_ratio: NonNullable<Input["aspect_ratio"]>;
  resolution: "1080p";
  generate_audio: true;
}
export type Done = {
  id: string;
  status: "succeeded";
  url: string;
  urls: string[];
};
export type Task =
  Done | { id: string; status: "queued" | "processing"; delay: number };
export interface Draft {
  dryRun: true;
  request: Payload;
}
export interface Recorded<T> {
  dryRun: false;
  task: T;
}
export type Result = Draft | Recorded<Task>;
export function plan(input: Input): Draft;
export function generate(
  input: Input,
  options?: {
    confirmBetaPaid?: boolean;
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

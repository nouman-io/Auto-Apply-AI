import { apiJson } from "./lib/api";

interface TaskState<T> {
  status: "running" | "completed" | "failed";
  result?: T;
  error?: string;
}

export async function runTask<T>(path: string, body: unknown): Promise<T> {
  const { task_id } = await apiJson<{ task_id: string }>(path, {
    method: "POST", body: JSON.stringify(body),
  });
  const deadline = Date.now() + 650_000;
  while (Date.now() < deadline) {
    const state = await apiJson<TaskState<T>>(`/api/v1/tasks/${task_id}`);
    if (state.status === "completed" && state.result !== undefined) return state.result;
    if (state.status === "failed") throw new Error(state.error || "Operation failed. Please try again.");
    await new Promise((resolve) => setTimeout(resolve, 1500));
  }
  throw new Error("Operation is taking too long. Check Plugins or refresh jobs before retrying.");
}

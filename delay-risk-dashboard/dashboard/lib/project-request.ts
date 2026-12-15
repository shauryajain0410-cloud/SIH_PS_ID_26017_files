// Each effect owns one request; cleanup cancels it and blocks late callbacks.
export function runProjectRequest<T>(
  load: (signal: AbortSignal) => Promise<T>,
  handlers: {
    success: (data: T) => void;
    failure: (error: unknown) => void;
    settled: () => void;
  },
): () => void {
  const controller = new AbortController();
  void load(controller.signal)
    .then((data) => {
      if (!controller.signal.aborted) handlers.success(data);
    })
    .catch((error: unknown) => {
      if (!controller.signal.aborted) handlers.failure(error);
    })
    .finally(() => {
      if (!controller.signal.aborted) handlers.settled();
    });
  return () => controller.abort();
}

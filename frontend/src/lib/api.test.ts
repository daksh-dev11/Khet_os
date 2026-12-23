import { afterEach, describe, expect, it, vi } from "vitest";
import { health } from "./api";

describe("API wake retries", () => {
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("keeps retrying transient failures for the bounded cold-start window", async () => {
    vi.useFakeTimers();
    const storage = {
      getItem: vi.fn(() => null),
      setItem: vi.fn(),
    };
    const fetchMock = vi.fn().mockRejectedValue(new TypeError("Network unavailable"));
    vi.stubGlobal("localStorage", storage);
    vi.stubGlobal("fetch", fetchMock);

    const result = health().catch((error: unknown) => error as Error & { code: string });
    await vi.advanceTimersByTimeAsync(60_000);
    expect(fetchMock.mock.calls.length).toBeGreaterThanOrEqual(7);

    await vi.advanceTimersByTimeAsync(15_000);
    await expect(result).resolves.toMatchObject({ code: "SERVER_WAKE_TIMEOUT" });
  });
});

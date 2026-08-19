import { useEffect, useRef, useState } from "react";

/** Animated count-up hook. Returns formatted string when animating. */
export function useCountUp(target: number | null, duration = 1600): string {
  const [value, setValue] = useState(0);
  const frame = useRef<number>(0);

  useEffect(() => {
    if (target === null || target === undefined || duration <= 0) {
      setValue(target ?? 0);
      return;
    }
    const start = performance.now();
    const from = 0;
    const tick = (now: number) => {
      const p = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      setValue(from + (target - from) * eased);
      if (p < 1) frame.current = requestAnimationFrame(tick);
    };
    frame.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame.current);
  }, [target, duration]);

  return Math.round(value).toLocaleString("en-IN");
}

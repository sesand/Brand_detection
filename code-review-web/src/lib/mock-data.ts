export const DEMO_FILE_CONTENT = `def _is_login_limited(key: str, now_ts: float) -> tuple[bool, int]:
    with _LOGIN_RATE_LOCK:
        blocked_until = float(_LOGIN_BLOCK_UNTIL.get(key, 0.0))
        if blocked_until > now_ts:
            return True, int(max(1, blocked_until - now_ts))

        # keep only recent failures in rolling window
        fails = [t for t in _LOGIN_FAILS.get(key, []) if (now_ts - t) <= LOGIN_ATTEMPT_WINDOW_SECONDS]
        _LOGIN_FAILS[key] = fails
        return False, 0


def _record_login_failure(key: str, now_ts: float) -> None:
    with _LOGIN_RATE_LOCK:
        fails = [t for t in _LOGIN_FAILS.get(key, []) if (now_ts - t) <= LOGIN_ATTEMPT_WINDOW_SECONDS]
        fails.append(now_ts)
        _LOGIN_FAILS[key] = fails
        if len(fails) >= LOGIN_MAX_ATTEMPTS:
            _LOGIN_BLOCK_UNTIL[key] = now_ts + LOGIN_BLOCK_SECONDS`;

export const DEMO_AI_COMMENTS = [
    {
        id: "1",
        lineStart: 38, // Mapping to relative lines in the demo snippet for visual accuracy
        lineEnd: 56,
        severity: "major",
        title: "Unbounded growth of rate-limit state.",
        description: "Failed-login keys can accumulate indefinitely for many unique (IP, username) pairs, enabling memory‑growth DoS. Evict empty/expired keys when possible (and consider capping total keys).",
        suggestion: `def _is_login_limited(key: str, now_ts: float) -> tuple[bool, int]:
    with _LOGIN_RATE_LOCK:
        blocked_until = float(_LOGIN_BLOCK_UNTIL.get(key, 0.0))
        if blocked_until > now_ts:
            return True, int(max(1, blocked_until - now_ts))
        if blocked_until:
             _LOGIN_BLOCK_UNTIL.pop(key, None)

        # keep only recent failures in rolling window
        fails = [t for t in _LOGIN_FAILS.get(key, []) if (now_ts - t) <= LOGIN_ATTEMPT_WINDOW_SECONDS]
        if fails:
            _LOGIN_FAILS[key] = fails
        else:
            _LOGIN_FAILS.pop(key, None)
        return False, 0`
    }
];

export const DEMO_SUMMARY = `
### Summary of Changes

- **Logic Fix**: Implemented cleanup for expired keys in \`_is_login_limited\` to prevent memory leaks from unbounded dictionary growth.
- **Refactoring**: Added checks to remove keys from \`_LOGIN_BLOCK_UNTIL\` and \`_LOGIN_FAILS\` when they are no longer needed.
- **Security**: Mitigated potential Denial of Service (DoS) vector related to memory exhaustion.
`;

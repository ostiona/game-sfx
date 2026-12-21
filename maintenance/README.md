# Claude Motion dependency update

[This patch](claude-motion-deps.patch) updates the full upstream video project at [6f80380](https://github.com/whaleyxbt/claude-motion/tree/6f80380b91858dad66524a5b34e027dad656d538). It changes only package.json and package-lock.json. The Python skill runs independently of this patch.

| Dependency | Before | Updated |
|---|---:|---:|
| Remotion and CLI | 4.0.529 | 4.0.551 |
| React and React DOM | 19.2.0 | 19.3.1 |
| React types | 19.2.2 | 19.3.4 |
| esbuild | 0.28.1 | 0.28.2 |
| Playwright | 1.63.0 | 1.66.1 |
| Three.js | 0.186.1 | 0.188.0 |
| TypeScript | 5.9.3 | 7.1.2 |
| Inter variable | 5.3.0 | 5.3.2 |
| Instrument Serif and JetBrains Mono | 5.3.0 | 5.3.1 |

Apply in a clean checkout of the upstream revision with `PATCH` set to the absolute path of the patch file.

```sh
git apply --check "$PATCH"
git apply "$PATCH"
npm ci --ignore-scripts
npm audit --ignore-scripts --package-lock-only
npm run typecheck
```

The lockfile audit on 22 December 2026 went from 15 affected package entries to [zero](npm-audit.json). The updated project passed TypeScript checking on macOS arm64. Video rendering and browser installation were outside the audio tests. Audit results can change as advisories are published.

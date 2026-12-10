// Run with the pinned Tracker checkout's installed tsx. Only maintainer-supplied local code is imported.
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
const [tracker, repo, from, to, fromCommit, toCommit] = process.argv.slice(2);
const { streamSectionDiffs } = await import(pathToFileURL(resolve(tracker, 'scripts/lib/diff-stream.ts')));
const result = await streamSectionDiffs({
  repo, from, to, fromCommit, toCommit, maxSectionDiffBytes: 1048576,
  onSection: async (sourcePath, diff) => console.log(JSON.stringify({sourcePath, ...diff})),
});
if (!result.ok) throw result.error;

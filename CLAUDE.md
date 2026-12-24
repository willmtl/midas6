# rotation: notes for AI sessions

- Data: read [DATA.md](DATA.md) before fetching anything; most data is already on disk.
- New worktree: run `engine/cache_share.sh seed` first (links the shared engine cache in, no disk, no refetch);
  after fetching new write-once data, run `engine/cache_share.sh publish`.
- Architecture: [README.md](README.md); research engine: [engine/README.md](engine/README.md).

CREATE TABLE checkpoints (
    slot INTEGER NOT NULL REFERENCES players(slot),
    dataset TEXT NOT NULL,
    kind TEXT NOT NULL CHECK(kind IN ('quick','auto')),
    section INTEGER NOT NULL,
    chapter TEXT NOT NULL,
    job INTEGER,
    tick INTEGER NOT NULL,
    score INTEGER NOT NULL,
    saved_at INTEGER NOT NULL,
    version INTEGER NOT NULL,
    fingerprint BLOB NOT NULL,
    checksum BLOB NOT NULL,
    snapshot BLOB NOT NULL,
    PRIMARY KEY(slot,dataset,kind)
);

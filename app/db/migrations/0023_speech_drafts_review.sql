-- 0023 Speech writing, part two (D-106): drafts to keep and compare, a teacher's comments on each part or paragraph
-- with a rubric for the whole speech, and the ticks a student gives themselves after a recorded rehearsal.
-- Recordings never reach the server: they stay in the browser and, if the student chooses, on the laptop.

-- A saved copy of a speech, to compare with another or go back to. The student's own words.
CREATE TABLE speech_version (
    id          INTEGER PRIMARY KEY,
    speech_id   INTEGER NOT NULL REFERENCES prep_speech(id),
    student_id  INTEGER NOT NULL REFERENCES student(id),
    label       TEXT NOT NULL DEFAULT '',
    title       TEXT NOT NULL DEFAULT '',
    sections    TEXT NOT NULL DEFAULT '{}',
    created_at  TEXT NOT NULL,
    deleted_at  TEXT
);
CREATE INDEX idx_speech_version_speech ON speech_version (speech_id);

-- A teacher's comment on one part of a speech, or one paragraph of it (para is that paragraph's place; quote is
-- its opening words when the comment was written, so the comment still makes sense after the student edits).
CREATE TABLE speech_comment (
    id           INTEGER PRIMARY KEY,
    speech_id    INTEGER NOT NULL REFERENCES prep_speech(id),
    staff_id     INTEGER REFERENCES staff(id),
    section_key  TEXT NOT NULL,
    para         INTEGER,
    quote        TEXT NOT NULL DEFAULT '',
    body         TEXT NOT NULL,
    created_at   TEXT NOT NULL,
    deleted_at   TEXT
);
CREATE INDEX idx_speech_comment_speech ON speech_comment (speech_id);

-- What a student ticked about their own rehearsal ("I paused after my main points"). Ticks only, no recording.
CREATE TABLE speech_review (
    id          INTEGER PRIMARY KEY,
    speech_id   INTEGER NOT NULL REFERENCES prep_speech(id),
    student_id  INTEGER NOT NULL REFERENCES student(id),
    ticks       TEXT NOT NULL DEFAULT '[]',
    recorded    INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL,
    deleted_at  TEXT
);
CREATE INDEX idx_speech_review_speech ON speech_review (speech_id);

-- The teacher's rubric scores for the whole speech (rubric "speech_written"), as {criterion code: level}.
ALTER TABLE prep_speech ADD COLUMN staff_scores TEXT NOT NULL DEFAULT '{}';

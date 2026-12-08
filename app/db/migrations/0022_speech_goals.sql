-- 0022 Speech writing (D-105): after each rehearsal a student sets one goal for next time ("Slow down at the
-- start"). The latest open goal is shown on the speech and when they rehearse it again; ticking it off keeps it as
-- a record. The student's own words: erased with the student (app/retention.py).
CREATE TABLE speech_goal (
    id          INTEGER PRIMARY KEY,
    speech_id   INTEGER NOT NULL REFERENCES prep_speech(id),
    student_id  INTEGER NOT NULL REFERENCES student(id),
    goal        TEXT NOT NULL,
    done_at     TEXT,
    created_at  TEXT NOT NULL,
    deleted_at  TEXT
);
CREATE INDEX idx_speech_goal_speech ON speech_goal (speech_id);
CREATE INDEX idx_speech_goal_student ON speech_goal (student_id);

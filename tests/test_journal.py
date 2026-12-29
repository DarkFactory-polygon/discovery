"""Tests for discovery.journal: durable append and ordered replay.

Each case isolates one claim from [REQ-005]-[REQ-009]: N events round-trip
in append order, `ts` is stamped when absent and preserved when supplied,
an embedded newline stays inside one physical line, and a corrupt line
raises `JournalUnreadable` instead of being skipped.
"""

import errno
import fcntl
import json
import os

import pytest

from discovery.journal import (
    ANSWER_RECORDED,
    QUESTION_ASKED,
    Journal,
    JournalUnreadable,
)


def test_events_round_trip_in_append_order(tmp_path):
    journal = Journal(tmp_path / "journal.jsonl")

    for i in range(5):
        journal.append({"type": QUESTION_ASKED, "question_id": f"q{i}"})

    events = journal.events()
    assert [e["question_id"] for e in events] == [f"q{i}" for i in range(5)]


def test_ts_is_stamped_when_absent_and_ends_with_z(tmp_path):
    journal = Journal(tmp_path / "journal.jsonl")

    journal.append({"type": QUESTION_ASKED, "question_id": "q1"})

    event = journal.events()[0]
    assert "ts" in event
    assert event["ts"].endswith("Z")


def test_ts_is_preserved_when_supplied(tmp_path):
    journal = Journal(tmp_path / "journal.jsonl")

    journal.append(
        {"type": ANSWER_RECORDED, "answer_id": "sha256:aaa", "ts": "explicit-ts"}
    )

    assert journal.events()[0]["ts"] == "explicit-ts"


def test_embedded_newline_stays_on_one_physical_line(tmp_path):
    path = tmp_path / "journal.jsonl"
    journal = Journal(path)

    journal.append(
        {
            "type": QUESTION_ASKED,
            "question_id": "q1",
            "question_text": "line one\nline two",
        }
    )

    physical_lines = path.read_text(encoding="utf-8").splitlines()
    assert len(physical_lines) == 1
    assert journal.events()[0]["question_text"] == "line one\nline two"


def test_corrupt_line_after_valid_record_raises_journal_unreadable(tmp_path):
    path = tmp_path / "journal.jsonl"
    journal = Journal(path)

    journal.append({"type": QUESTION_ASKED, "question_id": "q1"})
    with path.open("a", encoding="utf-8") as fh:
        fh.write("{not valid json\n")

    with pytest.raises(JournalUnreadable):
        journal.events()


class TestEventShapeIsValidatedAtTheBoundary:
    """A line that parses as JSON but lacks a field its readers index by is
    unreadable, not merely odd.

    Found by GitHub Copilot on PR #14. A `question_asked` without
    `question_id` used to reach `lifecycle.issued()` and escape the CLI as a
    `KeyError` traceback — with nothing on stdout, which breaks §7's promise
    that every command emits the envelope. Validating at the loader covers
    every reader at once; skipping the line instead would be fail-open,
    since a dropped `question_asked` silently changes the lifecycle.
    """

    def test_question_asked_without_question_id_is_unreadable(self, tmp_path):
        path = tmp_path / "journal.jsonl"
        path.write_text(
            '{"event": "question_asked", "coverage_key": "goals",'
            ' "question_text": "why?"}\n',
            encoding="utf-8",
        )

        with pytest.raises(JournalUnreadable) as exc:
            Journal(path).events()
        assert "question_id" in str(exc.value)

    def test_answer_recorded_without_question_id_is_unreadable(self, tmp_path):
        path = tmp_path / "journal.jsonl"
        path.write_text('{"event": "answer_recorded", "payload": "x"}\n', "utf-8")

        with pytest.raises(JournalUnreadable):
            Journal(path).events()

    def test_a_line_without_an_event_name_carries_no_requirement(self, tmp_path):
        """Every reader selects on `event.get("event")`, so a line with no
        kind is inert, not malformed. Validating it would reject journals
        this repo's own tests append."""
        path = tmp_path / "journal.jsonl"
        path.write_text('{"question_id": "q"}\n', encoding="utf-8")

        assert Journal(path).events() == [{"question_id": "q"}]

    def test_a_non_object_line_is_unreadable(self, tmp_path):
        path = tmp_path / "journal.jsonl"
        path.write_text("[1, 2, 3]\n", encoding="utf-8")

        with pytest.raises(JournalUnreadable):
            Journal(path).events()

    def test_an_unknown_event_kind_passes_through(self, tmp_path):
        """Forward compatibility: a kind this version has no reader for
        carries no indexing requirement, so it is not the loader's business
        to reject it."""
        path = tmp_path / "journal.jsonl"
        path.write_text('{"event": "note_added", "text": "hello"}\n', "utf-8")

        assert Journal(path).events() == [{"event": "note_added", "text": "hello"}]


SEPARATORS = pytest.mark.parametrize(
    "separator",
    ["\u2028", "\u2029", "\u0085"],
    ids=["U+2028", "U+2029", "U+0085"],
)


class TestUnicodeLineSeparatorsStayInsideOneRecord:
    """DFY-44: `append` writes with `ensure_ascii=False`, so U+2028, U+2029
    and U+0085 reach the file raw. `str.splitlines()` treats each as a line
    break, which cut one record into two broken lines and made the whole
    session unreadable. A record ends at "\\n" only."""

    @SEPARATORS
    def test_event_with_separator_and_the_next_event_read_back(
        self, tmp_path, separator
    ):
        journal = Journal(tmp_path / "journal.jsonl")
        text = f"before{separator}after"

        journal.append(
            {"event": ANSWER_RECORDED, "question_id": "q1", "answer_text": text}
        )
        journal.append({"event": ANSWER_RECORDED, "question_id": "q2"})

        events = journal.events()
        assert [e["question_id"] for e in events] == ["q1", "q2"]
        assert events[0]["answer_text"] == text

    @SEPARATORS
    def test_existing_journal_with_raw_separator_is_readable(self, tmp_path, separator):
        """Journals written before the fix hold the character raw; they are
        read as they are, with no migration."""
        path = tmp_path / "journal.jsonl"
        first = json.dumps(
            {"event": ANSWER_RECORDED, "question_id": "q1", "answer_text": separator},
            ensure_ascii=False,
        )
        assert separator in first
        path.write_bytes(
            (
                first + "\n" + '{"event": "answer_recorded", "question_id": "q2"}\n'
            ).encode("utf-8")
        )

        events = Journal(path).events()
        assert [e["question_id"] for e in events] == ["q1", "q2"]
        assert events[0]["answer_text"] == separator

    @SEPARATORS
    def test_corrupt_line_reports_its_physical_line_number(self, tmp_path, separator):
        path = tmp_path / "journal.jsonl"
        journal = Journal(path)
        journal.append(
            {"event": ANSWER_RECORDED, "question_id": "q1", "answer_text": separator}
        )
        journal.append({"event": ANSWER_RECORDED, "question_id": "q2"})
        with path.open("a", encoding="utf-8") as fh:
            fh.write("{not valid json\n")

        with pytest.raises(JournalUnreadable) as exc:
            journal.events()
        assert f"{path}:3:" in str(exc.value)


class TestCarriageReturnDoesNotEndARecord:
    """A record ends at "\\n" only: a lone "\\r" must not be translated into
    a line break by the reader."""

    def test_lone_cr_between_records_is_one_corrupt_line(self, tmp_path):
        path = tmp_path / "journal.jsonl"
        path.write_bytes(b'{"event":"note_added"}\r{"event":"note_added"}\n')

        with pytest.raises(JournalUnreadable) as exc:
            Journal(path).events()
        assert f"{path}:1:" in str(exc.value)

    def test_lone_cr_line_number_counts_lf_only(self, tmp_path):
        path = tmp_path / "journal.jsonl"
        path.write_bytes(
            b'{"event":"note_added"}\n{"event":"note_added"}\r{"event":"x"}\n'
        )

        with pytest.raises(JournalUnreadable) as exc:
            Journal(path).events()
        assert f"{path}:2:" in str(exc.value)

    def test_crlf_terminated_records_still_read(self, tmp_path):
        """A trailing "\\r" before "\\n" is JSON whitespace, so a journal
        that went through a CRLF conversion stays readable."""
        path = tmp_path / "journal.jsonl"
        path.write_bytes(
            b'{"event":"note_added","n":1}\r\n{"event":"note_added","n":2}\r\n'
        )

        assert [e["n"] for e in Journal(path).events()] == [1, 2]


class TestShortWrites:
    """DFY-49: `os.write` may write only a part of the line. `append` must
    loop until the whole line is on disk, and on a failure part-way it must
    cut the torn tail off so the journal stays readable."""

    def test_event_reads_back_with_at_most_five_bytes_per_write(
        self, tmp_path, monkeypatch
    ):
        journal = Journal(tmp_path / "journal.jsonl")
        journal.append({"event": ANSWER_RECORDED, "question_id": "q0"})
        real_write = os.write

        def short_write(fd, data):
            return real_write(fd, bytes(data[:5]))

        monkeypatch.setattr(os, "write", short_write)
        event = {
            "event": ANSWER_RECORDED,
            "question_id": "q1",
            "answer_text": "a long enough answer — with non-ASCII text",
            "ts": "2026-12-24T00:00:00Z",
        }
        journal.append(event)

        assert journal.events()[1] == event

    def test_failure_after_partial_write_restores_earlier_bytes(
        self, tmp_path, monkeypatch
    ):
        path = tmp_path / "journal.jsonl"
        journal = Journal(path)
        journal.append({"event": ANSWER_RECORDED, "question_id": "q0"})
        before = path.read_bytes()
        real_write = os.write
        calls = 0

        def failing_write(fd, data):
            nonlocal calls
            calls += 1
            if calls == 1:
                return real_write(fd, bytes(data[:5]))
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

        monkeypatch.setattr(os, "write", failing_write)
        with pytest.raises(OSError) as exc:
            journal.append({"event": ANSWER_RECORDED, "question_id": "q1"})
        assert exc.value.errno == errno.ENOSPC
        assert calls == 2
        assert path.read_bytes() == before

        monkeypatch.undo()
        journal.append({"event": ANSWER_RECORDED, "question_id": "q2"})
        assert [e["question_id"] for e in journal.events()] == ["q0", "q2"]

    def test_truncate_runs_while_exclusive_lock_is_held(self, tmp_path, monkeypatch):
        # Truncating after LOCK_UN would let another writer append in between
        # and then cut that writer's event off too.
        path = tmp_path / "journal.jsonl"
        journal = Journal(path)
        journal.append({"event": ANSWER_RECORDED, "question_id": "q0"})
        real_write, real_flock, real_ftruncate = os.write, fcntl.flock, os.ftruncate
        log: list[str] = []
        calls = 0

        def failing_write(fd, data):
            nonlocal calls
            calls += 1
            if calls == 1:
                return real_write(fd, bytes(data[:5]))
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

        def logging_flock(fd, operation):
            log.append({fcntl.LOCK_EX: "lock", fcntl.LOCK_UN: "unlock"}[operation])
            return real_flock(fd, operation)

        def logging_ftruncate(fd, length):
            log.append("truncate")
            return real_ftruncate(fd, length)

        monkeypatch.setattr(os, "write", failing_write)
        monkeypatch.setattr(fcntl, "flock", logging_flock)
        monkeypatch.setattr(os, "ftruncate", logging_ftruncate)
        with pytest.raises(OSError):
            journal.append({"event": ANSWER_RECORDED, "question_id": "q1"})

        assert log == ["lock", "truncate", "unlock"]

    def test_failed_truncate_keeps_original_error_and_notes_it(
        self, tmp_path, monkeypatch
    ):
        path = tmp_path / "journal.jsonl"
        journal = Journal(path)
        journal.append({"event": ANSWER_RECORDED, "question_id": "q0"})
        start = len(path.read_bytes())
        real_write = os.write
        calls = 0

        def failing_write(fd, data):
            nonlocal calls
            calls += 1
            if calls == 1:
                return real_write(fd, bytes(data[:5]))
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

        def failing_ftruncate(fd, length):
            raise OSError(errno.EIO, os.strerror(errno.EIO))

        monkeypatch.setattr(os, "write", failing_write)
        monkeypatch.setattr(os, "ftruncate", failing_ftruncate)
        with pytest.raises(OSError) as exc:
            journal.append({"event": ANSWER_RECORDED, "question_id": "q1"})

        assert exc.value.errno == errno.ENOSPC
        notes = getattr(exc.value, "__notes__", [])
        assert len(notes) == 1
        assert f"could not truncate {path} back to {start} bytes" in notes[0]
        assert os.strerror(errno.EIO) in notes[0]


def test_corrupt_line_error_names_its_line_number(tmp_path):
    path = tmp_path / "journal.jsonl"
    journal = Journal(path)
    journal.append({"type": QUESTION_ASKED, "question_id": "q1"})
    with path.open("a", encoding="utf-8") as fh:
        fh.write("{not valid json\n")

    with pytest.raises(JournalUnreadable) as exc:
        journal.events()
    assert f"{path}:2:" in str(exc.value)

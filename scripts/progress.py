"""Save and load a student's learning progress for the teacher plugin.

Usage:  python3 -I -B progress.py OPERATION 'REQUEST' [--dry-run]

REQUEST is one JSON object as a single argument ('{}' when an operation needs
no details). Without it, the request is read from standard input instead.
The answer is one JSON object on standard output.

What this file may do:
  - read and write JSON files inside the progress folder only
    (CLAUDE_TEACHER_DB, or ~/.local/share/claude-education by default);
  - copy a file into the folder's backups/ before changing it, and copy the
    whole folder to backups/before-2.0 before first changing data that an
    earlier version wrote;
  - remove its own lock file, its own unfinished safety copies, and dated
    backup copies beyond the newest 30;
  - rename the whole progress folder aside when the student asks for a reset.

What it never does: delete a student record, overwrite a file it cannot read,
touch files outside the progress folder, follow links out of it, use the
network, start other programs, or run text from its input as code.

An operation first collects every change in memory. Files are written only
after the whole operation has succeeded, so a refused request changes nothing.
With --dry-run nothing is written; the answer lists what would change.
"""
import datetime
import json
import os
import re
import shutil
import sys
import time

SCHEMA_VERSION = 2
BACKUP_DAYS_KEPT = 30
LOCK_STALE_SECONDS = 120
LOCK_WAIT_SECONDS = 10
SLUG_LIMIT = 60       # a slug made from a topic name
SLUG_MAX = 90         # any slug, including a course suffix or one sent in a request

# A new slug: lowercase ASCII words joined by hyphens.
NEW_SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
# Files written by earlier versions may have any plain name, such as
# "node.js" or "binary search". A name cannot contain a slash or start with a
# dot, so it cannot point at another folder.
EXISTING_NAME = re.compile(r"[^/\\\x00.][^/\\\x00]{0,199}")
RECORD_ID = re.compile(r"[a-z0-9]{6,40}")

STATUSES = ("new", "weak", "learned", "solid")
STUDIED = ("weak", "learned", "solid")
DEPTHS = ("surface", "working", "deep")
ASSESSMENT_KINDS = ("quiz", "challenge", "teach-back")
RESULT_SCORES = {"passed": 100, "partial": 65, "failed": 0}
PROFILE_FIELDS = {
    "name": None,
    "known_subjects": [],
    "learning_style": [],
    "frustrations": [],
    "goals": [],
    "interests": [],
    "teacher_persona": None,
}
# Days multiplied onto a card's interval for each self-grade.
CARD_GRADES = {"again": 0, "hard": 1, "good": 2, "easy": 4}
# Topic fields that hold lists. Earlier versions sometimes stored one value.
LIST_FIELDS = ("misconceptions", "quiz_scores", "aliases", "prerequisites", "related_topics")
# "C", "C++" and "C#" are different topics; keep the symbols as words.
SYMBOL_WORDS = {"+": " plus ", "#": " sharp "}


class Refused(Exception):
    """The request cannot be carried out safely. Nothing was changed."""


# ── Checking requests ────────────────────────────────────────────────


def text(request, field, required=True):
    value = request.get(field)
    if value is None and not required:
        return None
    if not isinstance(value, str) or not value.strip():
        raise Refused(f'The request needs a text field "{field}".')
    return value.strip()


def text_list(request, field):
    value = request.get(field)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise Refused(f'"{field}" must be a list of text values.')
    return [item.strip() for item in value if item.strip()]


def object_list(request, field):
    value = request.get(field)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise Refused(f'"{field}" must be a list of objects.')
    return value


def an_object(request, field):
    value = request.get(field)
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise Refused(f'"{field}" must be an object.')
    return value


def new_slug(value, what="slug"):
    if not isinstance(value, str) or not NEW_SLUG.fullmatch(value) or len(value) > SLUG_MAX:
        raise Refused(f"Not a valid {what} (lowercase letters, digits and hyphens): {value!r}")
    return value


def existing_name(value, what="topic slug"):
    if not isinstance(value, str) or not EXISTING_NAME.fullmatch(value) or value.endswith(".tmp"):
        raise Refused(f"Not a valid {what}: {value!r}")
    return value


def course_of(request):
    """This folder's course id. Missing or empty means the folder has none."""
    course = request.get("course")
    if course is None or course == "":
        return None
    return new_slug(course, "course id")


# ── Reading records saved by any version ─────────────────────────────


def as_list(value):
    if value is None:
        return []
    if isinstance(value, dict) and value and all(isinstance(item, (str, dict)) for item in value.values()):
        return list(value.values())  # a map such as {"m1": "...", "m2": "..."} holds several entries
    return value if isinstance(value, list) else [value]


def known_value(value, allowed):
    """Turn "Learned" into "learned"; leave values we do not know untouched."""
    if isinstance(value, str) and value.strip().lower() in allowed:
        return value.strip().lower()
    return value


def interval_days(value):
    """A review interval in whole days. 1.x sometimes stored 8.0 or "8"."""
    if isinstance(value, bool):
        return 1
    if isinstance(value, str) and re.fullmatch(r"\s*[0-9]+\s*", value):
        value = int(value)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return value if isinstance(value, int) and value > 0 else 1


def normalise_topic(topic):
    for field in LIST_FIELDS:
        if field in topic:
            topic[field] = as_list(topic[field])
    if "status" in topic:
        topic["status"] = known_value(topic["status"], STATUSES)
    if "depth" in topic:
        topic["depth"] = known_value(topic["depth"], DEPTHS)
    return topic


def current_date():
    # TEACHER_TODAY lets the tests fix the calendar date.
    text_value = os.environ.get("TEACHER_TODAY")
    return datetime.date.fromisoformat(text_value) if text_value else datetime.date.today()


def parse_date(value):
    try:
        return datetime.date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def new_id():
    return os.urandom(6).hex()


# ── The progress folder ──────────────────────────────────────────────


def progress_folder():
    folder = os.environ.get("CLAUDE_TEACHER_DB") or os.path.join(
        os.path.expanduser("~"), ".local", "share", "claude-education"
    )
    if not os.path.isabs(folder) or not folder.strip("/"):
        raise Refused("The progress folder must be an absolute path below the root.")
    return os.path.normpath(folder)


class Database:
    """Reads records below one folder, and collects changes to write later."""

    def __init__(self, folder, dry_run):
        self.folder = folder
        self.dry_run = dry_run
        self.today = current_date()
        self.staged = {}         # relative path -> record to write
        self.staged_order = []   # write order: a topic before the quiz that changed it
        self.staged_log = []     # (relative path, entry) lines for session logs
        self.changed = []        # relative paths, for the answer

    # Paths

    def full_path(self, relative):
        path = os.path.normpath(os.path.join(self.folder, relative))
        inside = path.startswith(self.folder + os.sep)
        # A link inside the folder must not lead reads or writes elsewhere.
        if inside and os.path.lexists(self.folder):
            inside = os.path.realpath(path).startswith(os.path.realpath(self.folder) + os.sep)
        if not inside:
            raise Refused(f"Path leaves the progress folder: {relative}")
        return path

    def exists(self, relative):
        return relative in self.staged or os.path.lexists(self.full_path(relative))

    def is_set_up(self):
        return os.path.isfile(self.full_path("student.json"))

    # Reading

    def read(self, relative, default=None):
        if relative in self.staged:
            return self.staged[relative]
        path = self.full_path(relative)
        if not os.path.lexists(path):
            return default
        try:
            # utf-8-sig also reads files that an editor saved with a byte-order mark.
            with open(path, encoding="utf-8-sig") as stream:
                record = json.load(stream)
        except (ValueError, OSError, RecursionError) as problem:
            raise Refused(f"Cannot read {relative} ({problem}). It was left untouched.")
        if not isinstance(record, dict):
            raise Refused(f"{relative} is not a JSON object. It was left untouched.")
        return record

    def names(self, subfolder):
        """Record names (file names without .json) in a subfolder, including staged ones."""
        found = set()
        path = self.full_path(subfolder)
        if os.path.isdir(path):
            found = {name[:-5] for name in os.listdir(path)
                     if name.endswith(".json") and EXISTING_NAME.fullmatch(name[:-5])}
        prefix = subfolder + "/"
        found |= {key[len(prefix):-5] for key in self.staged if key.startswith(prefix)}
        return sorted(found)

    def records(self, subfolder):
        """(name, record) for every readable record. Broken files are skipped, never changed."""
        result = []
        for name in self.names(subfolder):
            try:
                result.append((name, self.read(f"{subfolder}/{name}.json")))
            except Refused:
                continue
        return result

    def topics(self):
        return [(slug, normalise_topic(topic)) for slug, topic in self.records("topics")]

    # Collecting changes

    def note_change(self, relative):
        if relative not in self.changed:
            self.changed.append(relative)

    def write(self, relative, record):
        self.full_path(relative)  # refuse a bad path now, before anything is written
        self.staged[relative] = record
        if relative not in self.staged_order:
            self.staged_order.append(relative)
        self.note_change(relative)

    def log(self, event_id, event, session, **details):
        """Add one line to today's session log, once per event_id."""
        relative = f"sessions/{self.today}.jsonl"
        path = self.full_path(relative)
        already = any(entry["event_id"] == event_id for _, entry in self.staged_log)
        if not already and os.path.isfile(path):
            marker = '"event_id": ' + json.dumps(event_id, ensure_ascii=False)
            with open(path, encoding="utf-8-sig", errors="replace") as stream:
                already = any(marker in line for line in stream)
        if already:
            return
        entry = {
            "event_id": event_id,
            "time": datetime.datetime.now().isoformat(timespec="seconds"),
            "session": session,
            "event": event,
            **details,
        }
        self.staged_log.append((relative, entry))
        self.note_change(relative)

    def has_changes(self):
        return bool(self.staged_order or self.staged_log)

    # Writing

    def flush(self):
        """Write everything collected: a backup first, then each file in one step."""
        if self.dry_run or not self.has_changes():
            return
        written = []
        try:
            for relative in self.staged_order:
                self.back_up(relative)
                self.replace_file(relative, self.staged[relative])
                written.append(relative)
            for relative, entry in self.staged_log:
                path = self.full_path(relative)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "a", encoding="utf-8") as stream:
                    stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError as problem:
            raise Refused(
                f"Saving stopped part-way ({problem}). Written: {', '.join(written) or 'nothing'}. "
                f"The earlier version of each changed file is in backups/{self.today}/."
            )

    def replace_file(self, relative, record):
        path = self.full_path(relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        mode = os.lstat(path).st_mode & 0o777 if os.path.lexists(path) else 0o600
        # A new, uniquely named temporary file that refuses to follow a link,
        # then one rename: an interrupted save never leaves half a record.
        temporary = f"{path}.{new_id()}.tmp"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(temporary, flags, mode)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(record, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        os.replace(temporary, path)

    def check_backups_folder(self):
        if os.path.islink(os.path.join(self.folder, "backups")):
            raise Refused("The backups folder inside your progress folder is a link to another place. "
                          "Saving is paused so that copies never land outside it; replace the link with a normal folder.")

    def back_up(self, relative):
        """Keep the version a file had at the start of the day."""
        self.check_backups_folder()
        path = self.full_path(relative)
        copy = self.full_path(f"backups/{self.today}/{relative}")
        if os.path.lexists(path) and not os.path.lexists(copy):
            os.makedirs(os.path.dirname(copy), exist_ok=True)
            shutil.copy2(path, copy, follow_symlinks=False)

    def needs_safety_copy(self):
        """True when the folder holds data from before 2.0 and has no full copy yet."""
        if not self.is_set_up():
            return False
        self.check_backups_folder()
        if os.path.lexists(self.full_path("backups/before-2.0")):
            return False
        try:
            overview = self.read("dashboard.json", default={})
        except Refused:
            return True
        return overview.get("schema_version") != SCHEMA_VERSION

    def make_safety_copy(self):
        """Copy the whole folder once. Only a complete copy counts as made."""
        final = self.full_path("backups/before-2.0")
        backups = self.full_path("backups")
        if os.path.isdir(backups):
            for name in os.listdir(backups):
                if name.startswith("before-2.0.partial-"):
                    shutil.rmtree(os.path.join(backups, name), ignore_errors=True)  # an earlier, interrupted copy
        partial = self.full_path(f"backups/before-2.0.partial-{new_id()}")
        self.touch_lock()
        try:
            shutil.copytree(self.folder, partial, symlinks=True,
                            ignore=shutil.ignore_patterns("backups", ".lock"))
            os.rename(partial, final)
            self.touch_lock()
        except OSError as problem:
            # Only this run's own unfinished copy is removed.
            shutil.rmtree(partial, ignore_errors=True)
            raise Refused(f"Could not make the safety copy of your progress ({problem}). Nothing was changed.")

    def remove_old_daily_backups(self):
        """The only removal of saved data: dated backup copies beyond the newest 30."""
        backups = self.full_path("backups")
        if self.dry_run or not os.path.isdir(backups):
            return
        dated = sorted(name for name in os.listdir(backups) if parse_date(name))
        for name in dated[:-BACKUP_DAYS_KEPT]:
            shutil.rmtree(os.path.join(backups, name))

    # One writer at a time

    def lock(self):
        """Hold .lock while writing, so two saves cannot undo each other.

        A save that finds the lock held waits up to LOCK_WAIT_SECONDS. A lock
        older than LOCK_STALE_SECONDS was left by an interrupted save."""
        self.lock_path = self.full_path(".lock")
        self.lock_owner = f"{os.getpid()}-{new_id()}"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        deadline = time.monotonic() + LOCK_WAIT_SECONDS
        while True:
            try:
                descriptor = os.open(self.lock_path, flags, 0o600)
                os.write(descriptor, self.lock_owner.encode())
                os.close(descriptor)
                return
            except FileExistsError:
                try:
                    age = time.time() - os.lstat(self.lock_path).st_mtime
                except FileNotFoundError:
                    continue  # released between the two calls
                if age > LOCK_STALE_SECONDS:
                    os.remove(self.lock_path)
                    continue
                if time.monotonic() > deadline:
                    raise Refused("Another save to this progress folder is still running. Nothing was changed; "
                                  "send the same request again in a moment.")
                time.sleep(0.2)

    def touch_lock(self):
        """Show that a long step, such as the safety copy, is still running."""
        if getattr(self, "lock_path", None) and os.path.lexists(self.lock_path):
            os.utime(self.lock_path, follow_symlinks=False)

    def unlock(self):
        """Remove the lock only if it is still the one this run created."""
        path = getattr(self, "lock_path", None)
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as stream:
                if stream.read() != self.lock_owner:
                    return
            os.remove(path)
        except FileNotFoundError:
            pass


# ── Topics ───────────────────────────────────────────────────────────


def words(label):
    lowered = str(label).lower()
    for symbol, word in SYMBOL_WORDS.items():
        lowered = lowered.replace(symbol, word)
    # Letters and digits in any script, so "Рекурсия" and "Циклы" stay different.
    return re.findall(r"[^\W_]+", lowered)


def slug_from_name(name):
    ascii_words = [word for word in words(name) if re.fullmatch(r"[a-z0-9]+", word)]
    if not ascii_words:
        raise Refused(f'Give a lowercase ASCII "slug" for the topic named {name!r}.')
    slug = ""
    for word in ascii_words:
        if slug and len(slug) + 1 + len(word) > SLUG_LIMIT:
            break
        slug = f"{slug}-{word}" if slug else word[:SLUG_LIMIT]
    return slug


def free_slug(db, base, course):
    """A slug no existing file uses, so a new topic never lands on another one."""
    candidates = [base]
    if course and len(base) + 1 + len(course) <= SLUG_MAX:
        candidates.append(f"{base}-{course}")
    candidates += [f"{base}-{number}" for number in range(2, 100)]
    for slug in candidates:
        if not db.exists(f"topics/{slug}.json"):
            return slug
    raise Refused(f'Too many topics are named like {base!r}. Give the new one a distinct "slug".')


def in_course(topic, course):
    return course is None or topic.get("course") in (None, course)


def find_topics(db, query, course=None):
    """(slug, topic) pairs matching a name. Exact matches stay within the course."""
    wanted = words(query)
    if not wanted:
        return [], []
    exact, similar = [], []
    for slug, topic in db.topics():
        if not in_course(topic, course):
            continue
        labels = [slug, topic.get("name")] + [alias for alias in topic.get("aliases", []) if isinstance(alias, str)]
        label_words = [words(label) for label in labels if isinstance(label, str)]
        if any(found == wanted for found in label_words):
            exact.append((slug, topic))
        elif set(wanted) & {word for found in label_words for word in found}:
            similar.append((slug, topic))
    # A topic of this very course before one saved without a course.
    exact.sort(key=lambda pair: pair[1].get("course") != course)
    return exact, similar


def load_topic(db, slug):
    slug = existing_name(slug)
    topic = db.read(f"topics/{slug}.json")
    if topic is None:
        raise Refused(f"No saved topic with the slug {slug!r}. Use find-topic to look it up.")
    return slug, normalise_topic(topic)


def days_overdue(topic, today):
    review = parse_date(topic.get("next_review"))
    return None if review is None else (today - review).days


def is_due(topic, today):
    days = days_overdue(topic, today)
    return days is not None and days >= 0


def misconception_text(entry):
    """Records saved by 1.x used several field names, or plain text."""
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        for field in ("said", "misconception", "student_answer", "description", "text"):
            if isinstance(entry.get(field), str):
                return entry[field]
    return None


def misconception_entries(topic):
    """(id, entry) for each misconception. Entries saved before 2.0 have no id:
    they are named legacy-<position>, which stays stable because entries are only added."""
    result = []
    for position, entry in enumerate(topic.get("misconceptions", [])):
        if isinstance(entry, dict) and isinstance(entry.get("id"), str) and entry["id"]:
            result.append((entry["id"], entry))
        else:
            result.append((f"legacy-{position}", entry))
    return result


def is_open(entry):
    return isinstance(entry, str) or (isinstance(entry, dict) and not entry.get("resolved"))


def open_misconceptions(topic):
    return [(ident, entry) for ident, entry in misconception_entries(topic) if is_open(entry)]


def add_misconceptions(topic, items, today):
    for item in items:
        topic.setdefault("misconceptions", []).append({
            "id": new_id(),
            "said": text(item, "said"),
            "correction": text(item, "correction", required=False),
            "date": str(today),
            "resolved": False,
        })


def resolve_misconceptions(topic, references, today):
    """Mark entries resolved. A reference is an entry's id, or its exact words."""
    entries = topic.get("misconceptions", [])
    resolved = 0
    for position, (ident, entry) in enumerate(misconception_entries(topic)):
        if not is_open(entry) or (ident not in references and misconception_text(entry) not in references):
            continue
        if isinstance(entry, str):
            entry = entries[position] = {"said": entry}
        entry.update({"resolved": True, "resolved_date": str(today)})
        resolved += 1
    return resolved


def describe(slug, topic, today):
    return {
        "slug": slug,
        "name": topic.get("name"),
        "course": topic.get("course"),
        "status": topic.get("status"),
        "depth": topic.get("depth"),
        "explain_level": topic.get("explain_level"),
        "next_review": topic.get("next_review"),
        "days_overdue": days_overdue(topic, today),
        "open_misconceptions": [{"id": ident, "said": misconception_text(entry)}
                                for ident, entry in open_misconceptions(topic)],
    }


def brief(slug, topic, today):
    return {"slug": slug, "name": topic.get("name"), "status": topic.get("status"),
            "depth": topic.get("depth"), "days_overdue": days_overdue(topic, today)}


def refresh_overview(db, current_topic=None, course=None):
    """Rebuild dashboard.json from the records it summarizes, keeping fields we do not use."""
    previous = db.read("dashboard.json", default={})
    overview = dict(previous)

    # Start from the entries already listed, so a topic that 1.x recorded only
    # in the overview (with no topic file) is carried over, not dropped.
    listed = previous.get("topics")
    if isinstance(listed, dict):
        listed = dict(listed)
    else:
        if listed is not None and "topics_before_2_0" not in previous:
            overview["topics_before_2_0"] = listed
        listed = {}
    for slug, topic in db.topics():
        listed[slug] = {key: topic.get(key) for key in ("name", "course", "status", "depth", "next_review")}

    finished = [quiz for _, quiz in db.records("quizzes") if quiz.get("completed") is not False]
    scores = [quiz["score"] for quiz in finished
              if isinstance(quiz.get("score"), (int, float)) and not isinstance(quiz.get("score"), bool)]

    courses = previous.get("courses")
    courses = dict(courses) if isinstance(courses, dict) else {}
    if course:
        entry = dict(courses.get(course) or {})
        entry["last_session"] = str(db.today)
        if current_topic:
            entry["current_topic"] = current_topic
        courses[course] = entry

    overview.update({
        "schema_version": SCHEMA_VERSION,
        "last_session": str(db.today),
        "current_topic": current_topic or previous.get("current_topic"),
        "total_quizzes": len(finished),
        "average_score": round(sum(scores) / len(scores)) if scores else 0,
        "stats": {status: sum(1 for entry in listed.values() if isinstance(entry, dict) and entry.get("status") == status)
                  for status in STATUSES},
        "courses": courses,
        "topics": listed,
    })
    db.write("dashboard.json", overview)


# ── Operations ───────────────────────────────────────────────────────


def setup(db, request):
    """Create the progress folder, or update the profile and this folder's course."""
    changes = an_object(request, "profile")
    for field, value in changes.items():
        if field not in PROFILE_FIELDS:
            raise Refused(f"Unknown profile field: {field}. Allowed: {', '.join(PROFILE_FIELDS)}.")
        if PROFILE_FIELDS[field] is None and value is not None and not isinstance(value, str):
            raise Refused(f'Profile field "{field}" must be text.')
        if isinstance(PROFILE_FIELDS[field], list) and not (
                isinstance(value, list) and all(isinstance(item, str) for item in value)):
            raise Refused(f'Profile field "{field}" must be a list of text values.')
    course = an_object(request, "course")
    course_slug = title = starting_point = None
    if course:
        course_slug = new_slug(course.get("slug"), "course id")
        title = text(course, "title")
        starting_point = text(course, "starting_point", required=False)
    session = text(request, "session", required=False)

    profile = db.read("student.json", default={})
    profile.update(changes)
    for field, empty in PROFILE_FIELDS.items():
        profile.setdefault(field, empty)

    if course_slug:
        courses = profile.get("courses")
        if not isinstance(courses, dict):
            if courses is not None:
                profile["courses_before_2_0"] = courses
            courses = profile["courses"] = {}
        entry = courses.setdefault(course_slug, {"started": str(db.today)})
        entry["title"] = title
        if starting_point:
            entry["starting_point"] = starting_point
        db.log(f"{session}:setup:{course_slug}", "session_start", session,
               course=course_slug, project=text(request, "project", required=False))
    db.write("student.json", profile)
    refresh_overview(db, current_topic=title, course=course_slug)
    return {"profile": profile}


def status(db, request):
    """What the tutor needs at the start of a lesson."""
    course = course_of(request)
    if not db.is_set_up():
        return {"set_up": False, "folder": db.folder}
    profile, overview = db.read("student.json"), db.read("dashboard.json", default={})
    studied = [(slug, topic) for slug, topic in db.topics() if topic.get("status") in STUDIED]
    here = [(slug, topic) for slug, topic in studied if in_course(topic, course)]
    due = sorted((pair for pair in here if is_due(pair[1], db.today)),
                 key=lambda pair: -days_overdue(pair[1], db.today))
    courses = overview.get("courses") if isinstance(overview.get("courses"), dict) else {}
    profile_courses = profile.get("courses") if isinstance(profile.get("courses"), dict) else {}
    return {
        "set_up": True,
        "folder": db.folder,
        "today": str(db.today),
        "student": {field: profile.get(field) for field in PROFILE_FIELDS},
        "course": profile_courses.get(course),
        "last_session": overview.get("last_session"),
        "current_topic": (courses.get(course) or {}).get("current_topic") or overview.get("current_topic"),
        "studied_topics": len(here),
        "studied": [brief(slug, topic, db.today) for slug, topic in sorted(here, key=lambda pair: pair[0])][:200],
        "due_for_review": [describe(slug, topic, db.today) for slug, topic in due[:10]],
        "weak": [describe(slug, topic, db.today) for slug, topic in here if topic.get("status") == "weak"][:10],
        "cards_due": due_cards(db, {"course": course, "limit": 1000})["total_due"],
        "due_in_other_courses": sum(1 for _, topic in studied if not in_course(topic, course) and is_due(topic, db.today)),
    }


def find_topic(db, request):
    """Look up saved topics by a free-text name before creating a new one."""
    exact, similar = find_topics(db, text(request, "query"), course_of(request))
    return {"exact": [describe(slug, topic, db.today) for slug, topic in exact],
            "similar": [describe(slug, topic, db.today) for slug, topic in similar[:8]]}


def choose_topic_slug(db, name, requested, course):
    """The file for a taught topic: the one named, an exact match, or a new free name."""
    if requested is not None:
        if db.exists(f"topics/{existing_name(requested)}.json"):
            return requested, []
        return new_slug(requested), []
    exact, similar = find_topics(db, name, course)
    if exact:
        return exact[0][0], []
    base = slug_from_name(name)
    # A file under this name that cannot be read is probably this very topic,
    # damaged. Report it rather than start a duplicate that hides the damage.
    db.read(f"topics/{base}.json")
    return free_slug(db, base, course), [slug for slug, _ in similar[:5]]


def taught(db, request):
    """Record that a topic was explained. Creates it on the first explanation."""
    name = text(request, "name")
    course = course_of(request)
    level = request.get("explain_level")
    if level is not None and (isinstance(level, bool) or level not in (1, 2, 3, 4, 5)):
        raise Refused("explain_level must be a whole number from 1 to 5.")
    additions = {field: text_list(request, field) for field in ("aliases", "prerequisites", "related_topics")}
    notes = text(request, "notes", required=False)
    session = text(request, "session", required=False)

    slug, similar = choose_topic_slug(db, name, request.get("slug"), course)
    topic = normalise_topic(db.read(f"topics/{slug}.json", default={}))

    # Only a topic that was never taught gets a first review date. A status
    # this version does not know is left alone rather than reset.
    first_explanation = topic.get("status") in (None, "new")
    if first_explanation:
        topic.update({
            "name": topic.get("name") or name,
            "status": "learned",
            "depth": topic.get("depth") if topic.get("depth") in DEPTHS else "surface",
            "first_seen": str(db.today),
            "last_reviewed": None,
            "next_review": str(db.today + datetime.timedelta(days=1)),
            "review_interval_days": 1,
        })
        topic.setdefault("slug", slug)
        for field in LIST_FIELDS:
            topic.setdefault(field, [])
    # Hearing an explanation again is engagement, not evidence: the review
    # date and interval stay exactly as they were.
    topic["last_seen"] = str(db.today)
    # A new topic joins this folder's course. A topic saved before courses
    # existed keeps belonging to every course.
    if first_explanation and "course" not in topic:
        topic["course"] = course
    if level is not None:
        topic["explain_level"] = level
    for field, items in additions.items():
        for item in items:
            if item not in topic.setdefault(field, []):
                topic[field].append(item)
    if notes:
        topic["notes"] = notes

    db.write(f"topics/{slug}.json", topic)
    refresh_overview(db, current_topic=topic.get("name") or name, course=topic.get("course"))
    db.log(f"{session}:taught:{slug}:{db.today}", "taught", session, topic=slug)
    return {"topic": describe(slug, topic, db.today), "first_explanation": first_explanation,
            "similar_existing_topics": similar if first_explanation else []}


def plan_topics(db, request):
    """Add planned, not-yet-taught topics. An existing or unreadable file is never touched."""
    course = course_of(request)
    session = text(request, "session", required=False)
    planned = []
    for item in object_list(request, "topics"):
        requested = item.get("slug")
        planned.append((text(item, "name"), None if requested is None else new_slug(requested),
                        text_list(item, "prerequisites"), text_list(item, "related_topics")))

    added, already, unreadable = [], [], []
    for name, requested, prerequisites, related in planned:
        exact, _ = find_topics(db, name, course)
        base = requested or slug_from_name(name)
        if exact or (requested and db.exists(f"topics/{requested}.json")):
            already.append(exact[0][0] if exact else requested)
            continue
        try:
            db.read(f"topics/{base}.json")
        except Refused:
            unreadable.append(base)  # left exactly as it is, and reported
            continue
        slug = free_slug(db, base, course)
        db.write(f"topics/{slug}.json", {
            "name": name, "slug": slug, "course": course,
            "status": "new", "depth": "surface",
            "first_seen": None, "last_reviewed": None, "next_review": None, "review_interval_days": 1,
            "quiz_scores": [], "misconceptions": [], "aliases": [],
            "prerequisites": prerequisites, "related_topics": related,
        })
        added.append(slug)
    if added:
        refresh_overview(db, course=course)
        db.log(f"{session}:plan:{db.today}:{'+'.join(added)}", "plan", session, topics=added)
    return {"added": added, "already_saved": already, "unreadable_files_left_alone": unreadable}


def misconception(db, request):
    """Record what the student actually said wrong, or mark one as resolved."""
    slug, topic = load_topic(db, request.get("topic"))
    additions = object_list(request, "add")
    references = text_list(request, "resolve")
    if not additions and not references:
        raise Refused('Send "add" (each with "said") or "resolve" (ids from open_misconceptions).')
    add_misconceptions(topic, additions, db.today)
    resolved = resolve_misconceptions(topic, references, db.today)
    db.write(f"topics/{slug}.json", topic)
    return {"topic": describe(slug, topic, db.today), "resolved": resolved}


def start_assessment(db, request):
    """Open a quiz, challenge or teach-back and hand out its one stable id."""
    slug, topic = load_topic(db, request.get("topic"))
    kind = request.get("kind")
    if not isinstance(kind, str) or kind not in ASSESSMENT_KINDS:
        raise Refused(f"kind must be one of: {', '.join(ASSESSMENT_KINDS)}.")
    if topic.get("status") not in STUDIED:
        raise Refused("This topic has not been taught yet, so it cannot be assessed.")
    assessment_id = new_id()
    db.write(f"quizzes/{db.today}_{slug}_{assessment_id}.json", {
        "quiz_id": assessment_id, "kind": kind, "topic": slug, "date": str(db.today),
        "session_id": text(request, "session", required=False), "completed": False, "questions": [],
        "status_before": topic.get("status"), "depth_before": topic.get("depth"),
    })
    return {"id": assessment_id, "topic": describe(slug, topic, db.today),
            "previous_scores": topic.get("quiz_scores", [])[-5:]}


def assessment_score(request):
    questions = object_list(request, "questions")
    for question in questions:
        if not isinstance(question.get("correct"), bool):
            raise Refused('Each question needs "correct": true or false.')
    if questions:
        return questions, round(100 * sum(1 for question in questions if question["correct"]) / len(questions))
    score = request.get("score")
    if request.get("result") is not None:
        if not isinstance(request["result"], str) or request["result"] not in RESULT_SCORES:
            raise Refused("result must be passed, partial or failed.")
        score = RESULT_SCORES[request["result"]]
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 100:
        raise Refused('Give "questions" with a "correct" flag each, a "score" from 0 to 100, '
                      'or a "result" of passed, partial or failed.')
    return questions, score


def finish_assessment(db, request):
    """Record a finished assessment and apply it to the review schedule once."""
    assessment_id = text(request, "id")
    if not RECORD_ID.fullmatch(assessment_id):
        raise Refused(f"Not an assessment id: {assessment_id!r}")
    matches = [name for name in db.names("quizzes") if name.endswith("_" + assessment_id)]
    if not matches:
        raise Refused(f"No open assessment with the id {assessment_id!r}.")
    questions, score = assessment_score(request)
    additions = object_list(request, "misconceptions")
    references = text_list(request, "resolved")
    shown = request.get("depth_shown")
    if shown is not None and (not isinstance(shown, str) or shown not in DEPTHS):
        raise Refused(f"depth_shown must be one of: {', '.join(DEPTHS)}.")
    notes = text(request, "notes", required=False)

    record_path = f"quizzes/{matches[0]}.json"
    record = db.read(record_path)
    slug, topic = load_topic(db, record.get("topic"))
    scores = topic.setdefault("quiz_scores", [])
    applied = any(isinstance(entry, dict) and entry.get("id") == assessment_id for entry in scores)
    if record.get("completed") is True or applied:
        if record.get("completed") is not True:
            # The topic was saved but the record was not: finish the record only.
            record["completed"] = True
            db.write(record_path, record)
        return {"already_recorded": True, "topic": describe(slug, topic, db.today)}

    add_misconceptions(topic, additions, db.today)
    resolve_misconceptions(topic, references, db.today)

    # Review schedule: 80% or more doubles the interval, under 50% resets it to
    # one day and marks the topic weak, anything between keeps the interval.
    interval = interval_days(topic.get("review_interval_days"))
    status_now = topic.get("status")
    if score >= 80:
        interval *= 2
        # One step up at most, and never to "solid" with a misunderstanding open.
        if status_now == "weak":
            status_now = "learned"
        elif status_now == "learned" and not open_misconceptions(topic):
            status_now = "solid"
    elif score < 50:
        interval, status_now = 1, "weak"

    # Depth rises one step at most, and only when the tutor saw it demonstrated.
    # A depth this version does not know is kept unless it is raised.
    level = DEPTHS.index(topic["depth"]) if topic.get("depth") in DEPTHS else 0
    if score >= 50 and shown is not None and DEPTHS.index(shown) > level:
        topic["depth"] = DEPTHS[level + 1]

    topic.update({
        "status": status_now, "review_interval_days": interval,
        "last_reviewed": str(db.today), "last_seen": str(db.today),
        "next_review": str(db.today + datetime.timedelta(days=interval)),
    })
    scores.append({"id": assessment_id, "kind": record.get("kind"), "date": str(db.today), "score": score})
    record.update({
        "completed": True, "questions": questions, "score": score, "notes": notes,
        "status_after": status_now, "depth_after": topic.get("depth"),
    })

    # The topic is written before the record, so a retry after a crash in
    # between finds the result in the topic and does not apply it twice.
    db.write(f"topics/{slug}.json", topic)
    db.write(record_path, record)
    refresh_overview(db, current_topic=topic.get("name"), course=topic.get("course"))
    db.log(assessment_id, record.get("kind") or "quiz", record.get("session_id"), topic=slug, score=score)
    return {"score": score, "topic": describe(slug, topic, db.today)}


def seen(db, request):
    """Note passive engagement (a diagram, a comparison). Never moves a review."""
    activity = text(request, "activity")
    slugs = [existing_name(slug) for slug in text_list(request, "topics")]
    file_name = text(request, "file", required=False)
    session = text(request, "session", required=False)
    touched = []
    for slug in slugs:
        topic = db.read(f"topics/{slug}.json")
        if topic is not None:
            topic["last_seen"] = str(db.today)
            db.write(f"topics/{slug}.json", topic)
            touched.append(slug)
    db.log(f"{session}:{activity}:{file_name}:{db.today}", activity, session, topics=touched, file=file_name)
    return {"topics": touched}


def deck_cards(deck):
    return [card for card in as_list(deck.get("cards")) if isinstance(card, dict)]


def add_cards(db, request):
    """Save review cards for a studied topic. A repeated front is not added twice."""
    slug, topic = load_topic(db, request.get("topic"))
    if topic.get("status") not in STUDIED:
        raise Refused("Cards can only be made for topics that have been taught.")
    new_cards = [(text(card, "front"), text(card, "back")) for card in object_list(request, "cards")]
    relative = f"cards/{slug}.json"
    deck = db.read(relative, default={"topic": slug, "cards": []})
    deck["cards"] = as_list(deck.get("cards"))
    known_fronts = {card.get("front") for card in deck_cards(deck)}
    added = 0
    for front, back in new_cards:
        if front not in known_fronts:
            deck["cards"].append({"id": new_id(), "front": front, "back": back, "created": str(db.today),
                                  "interval_days": 1, "due": str(db.today), "reviews": 0})
            known_fronts.add(front)
            added += 1
    db.write(relative, deck)
    return {"added": added, "total": len(deck_cards(deck))}


def due_cards(db, request):
    """Cards whose review date has arrived, oldest first, and what comes next."""
    course = course_of(request)
    limit = request.get("limit")
    limit = limit if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0 else 10
    due, later, with_cards = [], [], set()
    for slug, deck in db.records("cards"):
        try:
            topic = db.read(f"topics/{slug}.json", default={})
        except Refused:
            topic = {}
        if not in_course(topic, course):
            continue
        cards = deck_cards(deck)
        if cards:
            with_cards.add(slug)
        for card in cards:
            due_date = parse_date(card.get("due"))
            if due_date is None:
                continue
            if due_date <= db.today:
                due.append({"topic": slug, "topic_name": topic.get("name"), **card})
            else:
                later.append(str(due_date))
    due.sort(key=lambda card: card["due"])
    studied_here = [slug for slug, topic in db.topics()
                    if topic.get("status") in STUDIED and in_course(topic, course)]
    return {
        "total_due": len(due),
        "cards": due[:limit],
        "next_due": min(later) if later else None,
        "topics_without_cards": [slug for slug in studied_here if slug not in with_cards],
    }


def grade_card(db, request):
    """Schedule a card from the student's own grade: again, hard, good or easy."""
    grade = request.get("grade")
    if not isinstance(grade, str) or grade not in CARD_GRADES:
        raise Refused(f"grade must be one of: {', '.join(CARD_GRADES)}.")
    slug = existing_name(request.get("topic"))
    card_id = text(request, "card")
    relative = f"cards/{slug}.json"
    deck = db.read(relative)
    if deck is None:
        raise Refused("That topic has no cards.")
    for card in deck_cards(deck):
        if card.get("id") != card_id:
            continue
        if card.get("last_graded") == str(db.today) and card.get("last_grade") == grade:
            return {"already_recorded": True, "card": card}  # a repeated call, not a second review
        # "again" starts over at one day; the others multiply the interval.
        card["interval_days"] = max(1, interval_days(card.get("interval_days")) * CARD_GRADES[grade])
        card["due"] = str(db.today + datetime.timedelta(days=card["interval_days"]))
        reviews = card.get("reviews")
        card["reviews"] = (reviews if isinstance(reviews, int) and not isinstance(reviews, bool) else 0) + 1
        card["last_grade"] = grade
        card["last_graded"] = str(db.today)
        db.write(relative, deck)
        return {"card": card}
    raise Refused("No such card in that topic's deck.")


def dashboard(db, request):
    """Everything needed to show the student their progress in this course."""
    course = course_of(request)
    if not db.is_set_up():
        return {"set_up": False}
    topics = [(slug, topic) for slug, topic in db.topics() if in_course(topic, course)]
    slugs = {slug for slug, _ in topics}
    finished = [quiz for _, quiz in db.records("quizzes")
                if quiz.get("completed") is not False and (course is None or quiz.get("topic") in slugs)]
    scores = [quiz["score"] for quiz in finished
              if isinstance(quiz.get("score"), (int, float)) and not isinstance(quiz.get("score"), bool)]
    return {
        "set_up": True,
        "today": str(db.today),
        "goals": db.read("student.json").get("goals"),
        "total_quizzes": len(finished),
        "average_score": round(sum(scores) / len(scores)) if scores else 0,
        "topics": [{**describe(slug, topic, db.today),
                    "last_score": (topic.get("quiz_scores") or [None])[-1],
                    "last_reviewed": topic.get("last_reviewed")} for slug, topic in topics],
        "cards_due": due_cards(db, {"course": course, "limit": 1000})["total_due"],
    }


def end_session(db, request):
    """Log the end of a lesson. Logged once per session."""
    session = text(request, "session")
    course = course_of(request)
    db.log(f"{session}:session_end", "session_end", session,
           summary=text(request, "summary", required=False), next_time=text(request, "next_time", required=False))
    refresh_overview(db, course=course)
    return {}


def archive(db, request):
    """Reset: move the whole progress folder aside under a dated name. Nothing is deleted."""
    if request.get("confirm_path") != db.folder:
        raise Refused(f'To reset, send "confirm_path" with exactly this folder: {db.folder}')
    if not os.path.isdir(db.folder) or os.path.islink(db.folder):
        raise Refused("There is no progress folder to archive, or it is a symbolic link.")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")
    destination = f"{db.folder}-archived-{stamp}"
    if not db.dry_run:
        os.rename(db.folder, destination)
    return {"archived_to": destination}


READ_ONLY = {"status": status, "find-topic": find_topic, "due-cards": due_cards, "dashboard": dashboard}
WRITING = {
    "setup": setup, "taught": taught, "plan-topics": plan_topics, "misconception": misconception,
    "start-assessment": start_assessment, "finish-assessment": finish_assessment, "seen": seen,
    "add-cards": add_cards, "grade-card": grade_card, "end-session": end_session,
}


def run(arguments, standard_input):
    dry_run = "--dry-run" in arguments
    values = [argument for argument in arguments if argument != "--dry-run"]
    if not 1 <= len(values) <= 2:
        raise Refused("Usage: progress.py OPERATION 'REQUEST-JSON' [--dry-run]")
    operation = values[0]
    request_text = values[1] if len(values) == 2 else standard_input()
    request = json.loads(request_text or "{}")
    if not isinstance(request, dict):
        raise Refused("The request must be one JSON object.")

    db = Database(progress_folder(), dry_run)
    if operation == "archive":
        return archive(db, request)
    if operation in READ_ONLY:
        return READ_ONLY[operation](db, request)
    if operation not in WRITING:
        raise Refused(f"Unknown operation. Available: {', '.join([*READ_ONLY, *WRITING, 'archive'])}.")
    if operation != "setup" and not db.is_set_up():
        raise Refused("No progress folder yet. Run the setup operation first.")

    if not dry_run and os.path.isdir(db.folder):
        db.lock()
    warnings = []
    try:
        safety_copy_needed = db.needs_safety_copy()
        answer = WRITING[operation](db, request)
        if db.has_changes() and not dry_run:
            if safety_copy_needed:
                db.make_safety_copy()
            db.flush()
            # The save is complete. Housekeeping problems are reported, never
            # turned into a failure that would make Claude save again.
            try:
                db.remove_old_daily_backups()
            except OSError as problem:
                warnings.append(f"Old backup copies could not be tidied ({problem}).")
    finally:
        try:
            db.unlock()
        except OSError as problem:
            warnings.append(f"The lock file could not be removed ({problem}).")
    answer["would_change" if dry_run else "changed"] = db.changed
    if warnings:
        answer["warnings"] = warnings
    return answer


if __name__ == "__main__":
    try:
        result = run(sys.argv[1:], sys.stdin.read)
    except (Refused, ValueError) as problem:
        print(json.dumps({"ok": False, "error": str(problem)}, ensure_ascii=False))
        sys.exit(1)
    except Exception as problem:
        # Changes are only written after an operation succeeds, so nothing was
        # saved. The traceback still goes to standard error for diagnosis.
        print(json.dumps({"ok": False, "error": f"Unexpected problem: {problem!r}. Nothing was changed."}))
        raise
    print(json.dumps({"ok": True, **result}, ensure_ascii=False))

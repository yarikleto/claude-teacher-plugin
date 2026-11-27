"""Exercise scripts/progress.py against throwaway progress folders."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/progress.py'


class ProgressCase(unittest.TestCase):
    """Helpers shared by the test classes below; holds no tests itself."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="teacher's progress $() ")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.db = self.base / 'progress folder'
        self.today = '2026-03-09'

    def run_script(self, operation, request=None, *flags, expect_ok=True):
        env = dict(os.environ, CLAUDE_TEACHER_DB=str(self.db), TEACHER_TODAY=self.today)
        proc = subprocess.run(
            [sys.executable, '-I', '-B', str(SCRIPT), operation, *flags],
            input=json.dumps(request or {}), text=True, capture_output=True, env=env,
            cwd=self.base, timeout=30)
        self.assertEqual(proc.stderr, '')
        answer = json.loads(proc.stdout)
        self.assertEqual(answer['ok'], expect_ok, answer)
        self.assertEqual(proc.returncode, 0 if expect_ok else 1)
        return answer

    def refused(self, operation, request=None, *flags):
        return self.run_script(operation, request, *flags, expect_ok=False)['error']

    def set_up_student(self):
        return self.run_script('setup', {
            'session': 's1', 'profile': {'name': 'Ada', 'interests': ['chess']},
            'course': {'slug': 'python', 'title': 'Python basics', 'starting_point': 'from scratch'}})

    def read(self, relative):
        return json.loads((self.db / relative).read_text())

    def snapshot(self):
        return {str(path.relative_to(self.base)): path.read_bytes()
                for path in sorted(self.base.rglob('*')) if path.is_file()}

    def teach(self, name='Recursion', **extra):
        return self.run_script('taught', {'session': 's1', 'name': name, 'course': 'python', **extra})

    def assess(self, slug='recursion', **result):
        started = self.run_script('start-assessment', {'session': 's1', 'topic': slug, 'kind': 'quiz'})
        return started['id'], self.run_script('finish-assessment', {'id': started['id'], **result})


class ProgressTests(ProgressCase):
    # ── Setup and profile ──────────────────────────────────────────

    def test_setup_creates_profile_and_refuses_fields_it_does_not_know(self):
        self.assertEqual(self.run_script('status'), {'ok': True, 'set_up': False, 'folder': str(self.db)})
        self.set_up_student()
        profile = self.read('student.json')
        self.assertEqual(profile['name'], 'Ada')
        self.assertEqual(profile['courses']['python']['title'], 'Python basics')
        self.assertNotIn('age', profile)
        self.assertIn('Unknown profile field: age', self.refused('setup', {'profile': {'age': 9}}))
        self.assertEqual(self.read('student.json'), profile)

    def test_operations_need_setup_first(self):
        self.assertIn('setup operation first', self.refused('taught', {'name': 'Recursion'}))
        self.assertFalse(self.db.exists())

    # ── Teaching and topic names ───────────────────────────────────

    def test_first_explanation_creates_the_topic_and_schedules_tomorrow(self):
        self.set_up_student()
        answer = self.teach(explain_level=2)
        self.assertTrue(answer['first_explanation'])
        topic = self.read('topics/recursion.json')
        self.assertEqual((topic['status'], topic['depth'], topic['course']), ('learned', 'surface', 'python'))
        self.assertEqual((topic['first_seen'], topic['next_review']), ('2026-03-09', '2026-03-10'))
        self.assertEqual(topic['explain_level'], 2)
        self.assertEqual(self.read('dashboard.json')['stats']['learned'], 1)

    def test_explaining_again_never_moves_the_review_date(self):
        self.set_up_student()
        self.teach()
        self.today = '2026-03-20'
        answer = self.teach()
        self.assertFalse(answer['first_explanation'])
        topic = self.read('topics/recursion.json')
        self.assertEqual((topic['next_review'], topic['first_seen']), ('2026-03-10', '2026-03-09'))
        self.assertEqual(topic['last_seen'], '2026-03-20')

    def test_a_known_name_or_alias_reuses_the_topic_instead_of_duplicating_it(self):
        self.set_up_student()
        self.teach('TCP basics', aliases=['Transmission Control Protocol'])
        self.teach('tcp  BASICS!')
        self.teach('Transmission control protocol')
        self.assertEqual([p.name for p in (self.db / 'topics').iterdir()], ['tcp-basics.json'])
        found = self.run_script('find-topic', {'query': 'TCP congestion'})
        self.assertEqual(found['exact'], [])
        self.assertEqual(found['similar'][0]['slug'], 'tcp-basics')

    def test_names_without_latin_letters_need_an_explicit_slug(self):
        self.set_up_student()
        self.assertIn('ASCII "slug"', self.refused('taught', {'name': 'Рекурсія'}))
        self.teach('Рекурсія', slug='recursion-uk')
        self.assertEqual(self.read('topics/recursion-uk.json')['name'], 'Рекурсія')

    def test_planned_topics_are_not_studied_and_cannot_be_assessed(self):
        self.set_up_student()
        self.run_script('plan-topics', {'course': 'python', 'topics': [{'name': 'Generators'}]})
        topic = self.read('topics/generators.json')
        self.assertEqual((topic['status'], topic['next_review']), ('new', None))
        self.assertIn('not been taught', self.refused('start-assessment', {'topic': 'generators', 'kind': 'quiz'}))
        self.assertEqual(self.run_script('status', {'course': 'python'})['studied_topics'], 0)

    # ── Assessments and the review schedule ────────────────────────

    def test_an_assessment_is_applied_exactly_once(self):
        self.set_up_student()
        self.teach()
        quiz_id, first = self.assess(questions=[{'question': 'q', 'correct': True}] * 4 + [{'correct': False}])
        self.assertEqual(first['score'], 80)
        once = self.read('topics/recursion.json')
        self.assertEqual((once['review_interval_days'], once['next_review'], once['status']),
                         (2, '2026-03-11', 'solid'))
        again = self.run_script('finish-assessment', {'id': quiz_id, 'score': 100})
        self.assertTrue(again['already_recorded'])
        self.assertEqual(self.read('topics/recursion.json'), once)
        self.assertEqual(self.read('dashboard.json')['total_quizzes'], 1)
        log = (self.db / 'sessions/2026-03-09.jsonl').read_text()
        self.assertEqual(log.count(quiz_id), 1)

    def test_scores_drive_the_interval_and_status(self):
        self.set_up_student()
        self.teach()
        self.assess(score=90)
        self.assess(score=65)
        topic = self.read('topics/recursion.json')
        self.assertEqual((topic['review_interval_days'], topic['status']), (2, 'solid'))
        self.assess(score=40)
        topic = self.read('topics/recursion.json')
        self.assertEqual((topic['review_interval_days'], topic['status'], topic['next_review']),
                         (1, 'weak', '2026-03-10'))
        self.assess(result='passed')
        self.assertEqual(self.read('topics/recursion.json')['status'], 'learned')
        self.assertEqual(self.read('dashboard.json')['average_score'], round((90 + 65 + 40 + 100) / 4))

    def test_an_open_misconception_blocks_solid_until_it_is_resolved(self):
        self.set_up_student()
        self.teach()
        _, result = self.assess(score=90, misconceptions=[{'said': 'recursion is always slower', 'correction': 'no'}])
        self.assertEqual(result['topic']['status'], 'learned')
        open_id = result['topic']['open_misconceptions'][0]['id']
        _, result = self.assess(score=90, resolved=[open_id])
        self.assertEqual((result['topic']['status'], result['topic']['open_misconceptions']), ('solid', []))

    def test_depth_rises_one_step_and_only_when_shown(self):
        self.set_up_student()
        self.teach()
        self.assertEqual(self.assess(score=90)[1]['topic']['depth'], 'surface')
        self.assertEqual(self.assess(score=90, depth_shown='deep')[1]['topic']['depth'], 'working')
        self.assertEqual(self.assess(score=30, depth_shown='deep')[1]['topic']['depth'], 'working')

    def test_an_unfinished_assessment_changes_no_schedule(self):
        self.set_up_student()
        self.teach()
        before = self.read('topics/recursion.json')
        started = self.run_script('start-assessment', {'session': 's1', 'topic': 'recursion', 'kind': 'challenge'})
        record = self.read(f"quizzes/2026-03-09_recursion_{started['id']}.json")
        self.assertFalse(record['completed'])
        self.assertEqual(self.read('topics/recursion.json'), before)
        self.assertEqual(self.read('dashboard.json')['total_quizzes'], 0)
        self.assertIn('needs a text field', self.refused('finish-assessment', {'score': 90}))
        self.assertIn('score', self.refused('finish-assessment', {'id': started['id'], 'score': 140}))

    # ── Review cards ───────────────────────────────────────────────

    def test_cards_are_spaced_by_the_students_own_grade(self):
        self.set_up_student()
        self.teach()
        cards = [{'front': 'What is a base case?', 'back': 'The input that stops the recursion.'}]
        self.assertEqual(self.run_script('add-cards', {'topic': 'recursion', 'cards': cards * 2})['added'], 1)
        self.assertEqual(self.run_script('add-cards', {'topic': 'recursion', 'cards': cards})['total'], 1)
        due = self.run_script('due-cards', {'course': 'python'})
        self.assertEqual(due['total_due'], 1)
        card = due['cards'][0]['id']
        for grade, interval in (('good', 2), ('easy', 8), ('hard', 8), ('again', 1)):
            graded = self.run_script('grade-card', {'topic': 'recursion', 'card': card, 'grade': grade})
            self.assertEqual(graded['card']['interval_days'], interval, grade)
        self.assertEqual(self.run_script('due-cards')['total_due'], 0)
        self.assertEqual(self.read('topics/recursion.json')['next_review'], '2026-03-10')
        self.assertIn('grade must be', self.refused('grade-card', {'topic': 'recursion', 'card': card, 'grade': 'ok'}))

    # ── Courses and summaries ──────────────────────────────────────

    def test_status_and_dashboard_are_scoped_to_the_course(self):
        self.set_up_student()
        self.teach('Loops')
        self.run_script('taught', {'name': 'Bonds', 'course': 'finance'})
        self.today = '2026-03-12'
        here = self.run_script('status', {'course': 'python'})
        self.assertEqual([t['slug'] for t in here['due_for_review']], ['loops'])
        self.assertEqual(here['due_for_review'][0]['days_overdue'], 2)
        self.assertEqual((here['due_in_other_courses'], here['student']['name']), (1, 'Ada'))
        self.assertEqual(len(self.run_script('dashboard')['topics']), 2)
        self.assertEqual(len(self.run_script('dashboard', {'course': 'finance'})['topics']), 1)

    def test_ending_a_session_is_logged_once(self):
        self.set_up_student()
        for _ in range(2):
            self.run_script('end-session', {'session': 's1', 'summary': 'Covered recursion.'})
        log = (self.db / 'sessions/2026-03-09.jsonl').read_text()
        self.assertEqual(log.count('session_end'), 2)  # once as event_id, once as event name
        self.assertEqual(len([line for line in log.splitlines() if '"event": "session_end"' in line]), 1)

    # ── Safety ─────────────────────────────────────────────────────

    def test_dry_run_reports_changes_and_writes_nothing(self):
        self.set_up_student()
        before = self.snapshot()
        answer = self.run_script('taught', {'name': 'Recursion'}, '--dry-run')
        self.assertIn('topics/recursion.json', answer['would_change'])
        self.assertNotIn('changed', answer)
        self.assertEqual(self.snapshot(), before)
        fresh = self.base / 'never created'
        self.db = fresh
        self.run_script('setup', {'profile': {'name': 'Ada'}}, '--dry-run')
        self.assertFalse(fresh.exists())

    def test_requests_cannot_reach_outside_the_progress_folder(self):
        self.set_up_student()
        outside = self.base / 'outside.json'
        outside.write_text('{"keep": true}')
        before = self.snapshot()
        for slug in ('../outside', '../../etc/passwd', 'a/b', 'UPPER', 'x;rm -rf', '$(touch pwned)'):
            with self.subTest(slug=slug):
                self.refused('taught', {'name': 'Topic', 'slug': slug})
                self.refused('start-assessment', {'topic': slug, 'kind': 'quiz'})
                self.refused('misconception', {'topic': slug})
                self.refused('grade-card', {'topic': slug, 'card': 'x', 'grade': 'good'})
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(list(self.base.glob('pwned')), [])

    def test_relative_or_root_progress_folders_are_refused(self):
        for folder in ('relative/folder', '/', '//'):
            env = dict(os.environ, CLAUDE_TEACHER_DB=folder)
            proc = subprocess.run([sys.executable, '-I', '-B', str(SCRIPT), 'setup'], input='{}',
                                  text=True, capture_output=True, env=env, cwd=self.base)
            self.assertEqual(proc.returncode, 1, folder)
            self.assertIn('absolute path', json.loads(proc.stdout)['error'])
        self.assertEqual(list(self.base.iterdir()), [])

    def test_a_broken_record_is_reported_and_left_untouched(self):
        self.set_up_student()
        self.teach()
        broken = self.db / 'topics/recursion.json'
        for text in ('{broken', '[]', '"text"'):
            broken.write_text(text)
            self.assertIn('left untouched', self.refused('taught', {'name': 'Recursion'}))
            self.assertIn('left untouched', self.refused('misconception', {'topic': 'recursion'}))
            self.assertEqual(broken.read_text(), text)
        (self.db / 'student.json').write_text('{broken')
        self.assertIn('left untouched', self.refused('setup', {'profile': {'name': 'Eve'}}))
        self.assertEqual((self.db / 'student.json').read_text(), '{broken')

    def test_malformed_requests_are_refused_without_a_traceback(self):
        self.set_up_student()
        env = dict(os.environ, CLAUDE_TEACHER_DB=str(self.db))
        for text in ('{', '[]', 'null', '"x"'):
            proc = subprocess.run([sys.executable, '-I', '-B', str(SCRIPT), 'taught'], input=text,
                                  text=True, capture_output=True, env=env, cwd=self.base)
            self.assertEqual((proc.returncode, proc.stderr), (1, ''), text)
            self.assertFalse(json.loads(proc.stdout)['ok'])
        self.assertIn('Unknown operation', self.refused('delete-everything'))
        self.assertIn('Usage', self.refused('taught', {}, '{}', 'extra'))
        self.assertIn('Expecting', self.refused('taught', {}, 'not json'))

    def test_the_days_first_version_of_a_file_is_backed_up_before_a_change(self):
        self.set_up_student()
        self.teach()
        self.today = '2026-03-10'
        original = (self.db / 'topics/recursion.json').read_text()
        self.assess(score=90)
        self.assess(score=90)
        self.assertEqual((self.db / 'backups/2026-03-10/topics/recursion.json').read_text(), original)

    def test_only_dated_backups_beyond_the_newest_thirty_are_removed(self):
        self.set_up_student()
        for day in range(1, 36):
            (self.db / f'backups/2025-01-{day:02}').mkdir(parents=True) if day <= 31 else \
                (self.db / f'backups/2025-02-{day - 31:02}').mkdir(parents=True)
        (self.db / 'backups/before-2.0').mkdir()
        (self.db / 'backups/my own notes').mkdir()
        self.teach()
        kept = sorted(p.name for p in (self.db / 'backups').iterdir())
        self.assertIn('before-2.0', kept)
        self.assertIn('my own notes', kept)
        # 35 old dated folders plus today's: the six oldest go, the newest thirty stay.
        self.assertNotIn('2025-01-06', kept)
        self.assertIn('2025-01-07', kept)
        self.assertIn('2026-03-09', kept)
        self.assertEqual(len([name for name in kept if name[:2] == '20']), 30)

    def test_reset_moves_the_folder_aside_and_deletes_nothing(self):
        self.set_up_student()
        self.teach()
        files = {name.split('/', 1)[1]: data for name, data in self.snapshot().items()}
        self.assertIn('confirm_path', self.refused('archive', {'confirm_path': str(self.base)}))
        self.assertIn('confirm_path', self.refused('archive'))
        self.assertTrue(self.db.exists())
        planned = self.run_script('archive', {'confirm_path': str(self.db)}, '--dry-run')
        self.assertTrue(self.db.exists())
        self.assertTrue(planned['archived_to'].startswith(str(self.db) + '-archived-'))
        moved = Path(self.run_script('archive', {'confirm_path': str(self.db)})['archived_to'])
        self.assertFalse(self.db.exists())
        self.assertEqual({str(p.relative_to(moved)): p.read_bytes() for p in moved.rglob('*') if p.is_file()}, files)
        self.assertFalse(self.run_script('status')['set_up'])

    def test_a_symlinked_progress_folder_is_not_archived(self):
        self.set_up_student()
        link = self.base / 'link'
        link.symlink_to(self.db)
        real = self.db
        self.db = link
        self.assertIn('symbolic link', self.refused('archive', {'confirm_path': str(link)}))
        self.assertTrue(real.exists())


class UpgradeFromVersionOneTests(ProgressCase):
    """A progress folder written by 1.x keeps every record and keeps working."""

    def set_up_student(self):
        self.db.mkdir()
        self.write('student.json', {'name': 'Ada', 'age': 14, 'level': 'beginner', 'interests': ['chess'],
                                    'custom_field': 'kept'})
        self.write('dashboard.json', {
            'last_session': '2026-03-01', 'current_topic': 'Sorting', 'total_quizzes': 1, 'average_score': 70,
            'stats': {'new': 0, 'weak': 0, 'learned': 2, 'solid': 0},
            'topics': {'sorting': {'status': 'learned'}, 'only-in-overview': {'status': 'learned', 'name': 'Kept'}}})
        self.write('topics/sorting.json', {
            'name': 'Sorting', 'slug': 'sorting', 'status': 'learned', 'depth': 'surface',
            'first_seen': '2026-03-01', 'last_reviewed': '2026-03-01', 'next_review': '2026-03-03',
            'review_interval_days': 2, 'quiz_scores': [70], 'teacher_note': 'kept',
            'misconceptions': ['thinks quicksort is always fastest',
                               {'misconception': 'bubble sort is O(n)', 'resolved': False},
                               {'student_answer': 'old one', 'resolved': True}]})
        self.write('quizzes/2026-03-01_sorting_abc.json', {'quiz_id': 'abc', 'topic': 'sorting', 'score': 70})
        return self.run_script('setup', {'session': 's1', 'course': {'slug': 'python', 'title': 'Python basics'}})

    def write(self, relative, value):
        path = self.db / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    def test_profile_fields_saved_by_1x_are_kept(self):
        self.set_up_student()
        profile = self.read('student.json')
        self.assertEqual((profile['age'], profile['level'], profile['custom_field']), (14, 'beginner', 'kept'))
        self.assertEqual(profile['courses']['python']['title'], 'Python basics')

    def test_everything_is_copied_once_before_the_first_write(self):
        self.db.mkdir()
        self.write('student.json', {'name': 'Ada', 'age': 14})
        self.write('dashboard.json', {'current_topic': 'Sorting'})
        before = {path.name: path.read_text() for path in self.db.iterdir()}
        self.run_script('setup', {'profile': {'name': 'Ada L.'}})
        copy = self.db / 'backups/before-2.0'
        self.assertEqual({path.name: path.read_text() for path in copy.iterdir()}, before)
        self.run_script('setup', {'profile': {'name': 'Changed again'}})
        self.assertEqual(json.loads((copy / 'student.json').read_text())['name'], 'Ada')

    def test_old_records_keep_their_fields_and_stay_usable(self):
        self.set_up_student()
        overview = self.read('dashboard.json')
        self.assertEqual(overview['topics']['only-in-overview'], {'status': 'learned', 'name': 'Kept'})
        self.assertEqual((overview['total_quizzes'], overview['average_score']), (1, 70))
        status = self.run_script('status', {'course': 'python'})
        said = [m['said'] for m in status['due_for_review'][0]['open_misconceptions']]
        self.assertEqual(said, ['thinks quicksort is always fastest', 'bubble sort is O(n)'])

        _, result = self.assess('sorting', score=90, resolved=said)
        topic = self.read('topics/sorting.json')
        self.assertEqual((topic['teacher_note'], topic['quiz_scores'][0]), ('kept', 70))
        self.assertEqual((topic['review_interval_days'], topic['status']), (4, 'solid'))
        self.assertEqual(result['topic']['open_misconceptions'], [])
        self.assertEqual(self.read('dashboard.json')['total_quizzes'], 2)


if __name__ == '__main__':
    unittest.main()

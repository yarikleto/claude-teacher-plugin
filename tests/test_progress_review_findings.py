"""Regression tests for defects found by an independent review of the save helper."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/progress.py'


class Findings(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="teacher findings ")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.db = self.base / 'progress'
        self.today = '2026-03-09'

    def call(self, operation, request=None, *flags):
        env = dict(os.environ, CLAUDE_TEACHER_DB=str(self.db), TEACHER_TODAY=self.today)
        proc = subprocess.run([sys.executable, '-I', '-B', str(SCRIPT), operation, *flags],
                              input=json.dumps(request or {}), text=True, capture_output=True, env=env, timeout=30)
        self.assertNotIn('Traceback', proc.stderr, f'{operation} {request}')
        return json.loads(proc.stdout)

    def ok(self, operation, request=None, *flags):
        answer = self.call(operation, request, *flags)
        self.assertTrue(answer['ok'], answer)
        return answer

    def refused(self, operation, request=None):
        answer = self.call(operation, request)
        self.assertFalse(answer['ok'], answer)
        return answer['error']

    def write(self, relative, value):
        path = self.db / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value))

    def read(self, relative):
        return json.loads((self.db / relative).read_text())

    def snapshot(self):
        return {str(p.relative_to(self.base)): p.read_bytes() for p in sorted(self.base.rglob('*'))
                if p.is_file() and '.lock' not in p.name}

    def snapshot_readable(self):
        return {str(p.relative_to(self.base)): p.read_bytes() for p in sorted(self.base.rglob('*'))
                if p.is_file() and os.access(p, os.R_OK)}

    def start(self):
        self.ok('setup', {'session': 's', 'course': {'slug': 'python', 'title': 'Python'}})

    # 1
    def test_topics_due_today_are_listed_as_due(self):
        self.start()
        self.ok('taught', {'name': 'Loops', 'course': 'python'})
        self.today = '2026-03-10'
        status = self.ok('status', {'course': 'python'})
        self.assertEqual([t['slug'] for t in status['due_for_review']], ['loops'])
        self.ok('taught', {'name': 'Bonds', 'course': 'finance'})
        self.today = '2026-03-11'
        self.assertEqual(self.ok('status', {'course': 'python'})['due_in_other_courses'], 1)

    # 2
    def test_a_null_or_unknown_reference_resolves_nothing(self):
        self.start()
        self.write('topics/sorting.json', {'name': 'Sorting', 'status': 'learned',
                                           'misconceptions': ['quicksort is always fastest',
                                                              {'misconception': 'bubble sort is O(n)'}]})
        self.refused('misconception', {'topic': 'sorting', 'resolve': [None]})
        self.ok('misconception', {'topic': 'sorting', 'resolve': ['no-such-id']})
        found = self.ok('find-topic', {'query': 'sorting'})['exact'][0]['open_misconceptions']
        self.assertEqual(len(found), 2)
        self.assertTrue(all(isinstance(item['id'], str) and item['id'] for item in found))
        # The id shown for an entry saved before 2.0 resolves exactly that entry.
        self.ok('misconception', {'topic': 'sorting', 'resolve': [found[1]['id']]})
        left = self.ok('find-topic', {'query': 'sorting'})['exact'][0]['open_misconceptions']
        self.assertEqual([item['said'] for item in left], ['quicksort is always fastest'])

    # 3
    def test_planning_never_overwrites_an_existing_or_unreadable_topic(self):
        self.start()
        long_a = 'How the operating system scheduler chooses between processes and threads'
        long_b = 'How the operating system scheduler chooses between processes and fibers'
        first = self.ok('taught', {'name': long_a, 'course': 'python'})['topic']['slug']
        self.ok('plan-topics', {'course': 'python', 'topics': [{'name': long_b}]})
        self.assertEqual(self.read(f'topics/{first}.json')['name'], long_a)
        self.assertEqual(self.read(f'topics/{first}.json')['status'], 'learned')
        self.write('topics/generators.json', '{broken')
        planned = self.ok('plan-topics', {'course': 'python', 'topics': [{'name': 'Generators'}, {'name': 'Closures'}]})
        self.assertEqual((self.db / 'topics/generators.json').read_text(), '{broken')
        self.assertEqual((planned['added'], planned['unreadable_files_left_alone']), (['closures'], ['generators']))
        self.assertIn('left untouched', self.refused('taught', {'name': 'Generators'}))

    # 4
    def test_different_topics_are_not_merged(self):
        self.start()
        self.ok('taught', {'name': 'Циклы', 'slug': 'loops-ru', 'course': 'python'})
        self.assertIn('slug', self.refused('taught', {'name': 'Рекурсия', 'course': 'python'}))
        self.assertTrue(self.ok('taught', {'name': 'Рекурсия', 'slug': 'recursion-ru', 'course': 'python'})['first_explanation'])
        self.assertEqual(self.ok('find-topic', {'query': 'Рекурсия'})['exact'][0]['slug'], 'recursion-ru')
        a = self.ok('taught', {'name': 'C++', 'course': 'python'})['topic']['slug']
        b = self.ok('taught', {'name': 'C#', 'course': 'python'})['topic']['slug']
        c = self.ok('taught', {'name': 'C', 'course': 'python'})['topic']['slug']
        self.assertEqual(len({a, b, c}), 3)
        self.ok('taught', {'name': 'Variables', 'course': 'python'})
        js = self.ok('taught', {'name': 'Variables', 'course': 'javascript'})
        self.assertTrue(js['first_explanation'])
        self.assertEqual(self.read('topics/variables.json')['course'], 'python')
        self.assertEqual(self.ok('status', {'course': 'javascript'})['studied_topics'], 1)

    # 5
    def test_the_file_name_not_the_stored_slug_decides_where_a_topic_lives(self):
        self.start()
        self.write('topics/binary-search.json', {'name': 'Binary search', 'slug': 'binary_search', 'status': 'learned'})
        self.write('topics/no-slug.json', {'name': 'No slug', 'status': 'learned'})
        self.write('topics/null-slug.json', {'name': 'Null slug', 'slug': None, 'status': 'learned'})
        self.write('topics/sneaky.json', {'name': 'Sneaky', 'slug': '../student', 'status': 'learned'})
        profile = (self.db / 'student.json').read_text()
        for slug in ('binary-search', 'no-slug', 'null-slug', 'sneaky'):
            with self.subTest(slug=slug):
                self.ok('misconception', {'topic': slug, 'add': [{'said': 'x'}]})
                started = self.ok('start-assessment', {'topic': slug, 'kind': 'quiz'})
                self.ok('finish-assessment', {'id': started['id'], 'score': 90})
                self.assertEqual(self.read(f'topics/{slug}.json')['review_interval_days'], 2)
        self.ok('taught', {'name': 'Null slug'})
        names = sorted(p.name for p in (self.db / 'topics').iterdir())
        self.assertEqual(names, ['binary-search.json', 'no-slug.json', 'null-slug.json', 'sneaky.json'])
        self.assertEqual((self.db / 'student.json').read_text(), profile)
        self.assertEqual(self.read('topics/binary-search.json')['slug'], 'binary_search')

    # 6
    def test_the_full_safety_copy_is_complete_or_nothing_changes(self):
        self.write('student.json', {'name': 'Ada'})
        self.write('topics/sorting.json', {'name': 'Sorting', 'status': 'learned'})
        self.ok('taught', {'name': 'Loops'})
        self.assertEqual(json.loads((self.db / 'backups/before-2.0/student.json').read_text()), {'name': 'Ada'})
        self.assertTrue((self.db / 'backups/before-2.0/topics/sorting.json').exists())

    def test_a_failed_safety_copy_stops_the_save(self):
        self.write('student.json', {'name': 'Ada'})
        self.write('dashboard.json', {'current_topic': 'x'})
        secret = self.db / 'docs/private.md'
        secret.parent.mkdir(parents=True)
        secret.write_text('notes')
        secret.chmod(0)
        self.addCleanup(secret.chmod, 0o644)
        if os.geteuid() == 0:
            self.skipTest('root can read any file')
        before = {name: data for name, data in self.snapshot_readable().items()}
        self.refused('taught', {'name': 'Loops'})
        self.assertFalse((self.db / 'backups/before-2.0').exists())
        self.assertEqual(self.snapshot_readable(), before)
        self.assertEqual([p.name for p in (self.db / 'backups').iterdir()] if (self.db / 'backups').exists() else [], [])
        secret.chmod(0o644)
        self.ok('taught', {'name': 'Loops'})
        self.assertTrue((self.db / 'backups/before-2.0/docs/private.md').exists())

    def test_a_dangling_link_does_not_block_the_safety_copy(self):
        self.write('student.json', {'name': 'Ada'})
        (self.db / 'docs').mkdir()
        (self.db / 'docs/gone.md').symlink_to(self.base / 'missing.md')
        self.ok('taught', {'name': 'Loops'})
        self.assertTrue((self.db / 'backups/before-2.0/student.json').exists())

    # 7
    def test_odd_shapes_saved_by_1x_keep_working_and_keep_their_data(self):
        self.write('student.json', {'name': 'Ada', 'courses': ['old']})
        self.write('dashboard.json', {'topics': ['sorting'], 'streak': 4, 'current_topic': 'Sorting'})
        self.write('topics/sorting.json', {'name': 'Sorting', 'status': 'Learned', 'depth': 'Deep',
                                           'misconceptions': 'thinks it is O(n)', 'quiz_scores': 70,
                                           'aliases': None, 'review_interval_days': '8'})
        self.write('topics/heaps.json', {'name': 'Heaps', 'status': 'learned', 'review_interval_days': 8.0,
                                         'misconceptions': None, 'quiz_scores': {'score': 50}})
        self.write('topics/odd.json', {'name': 'Odd', 'status': 'mastered', 'first_seen': '2025-01-01',
                                       'next_review': '2025-02-01'})
        self.ok('setup', {'course': {'slug': 'python', 'title': 'Python'}})
        self.ok('taught', {'name': 'Sorting', 'aliases': ['sort']})
        self.ok('misconception', {'topic': 'heaps', 'add': [{'said': 'heaps are sorted'}]})
        for slug in ('sorting', 'heaps'):
            started = self.ok('start-assessment', {'topic': slug, 'kind': 'quiz'})
            self.ok('finish-assessment', {'id': started['id'], 'score': 90})
            self.assertEqual(self.read(f'topics/{slug}.json')['review_interval_days'], 16, slug)
        self.assertEqual(self.read('topics/sorting.json')['depth'], 'deep')
        self.assertEqual(self.read('topics/sorting.json')['quiz_scores'][0], 70)
        self.ok('taught', {'name': 'Odd'})
        odd = self.read('topics/odd.json')
        self.assertEqual((odd['status'], odd['first_seen'], odd['next_review']), ('mastered', '2025-01-01', '2025-02-01'))
        overview = self.read('dashboard.json')
        self.assertEqual(overview['streak'], 4)
        self.assertEqual(overview['topics_before_2_0'], ['sorting'])
        self.assertEqual(self.read('student.json')['courses_before_2_0'], ['old'])

    # 8 and 9
    def test_wrong_types_are_refused_and_change_nothing(self):
        self.start()
        self.ok('taught', {'name': 'Recursion', 'course': 'python'})
        started = self.ok('start-assessment', {'topic': 'recursion', 'kind': 'quiz'})
        before = self.snapshot()
        for operation, request in (
            ('status', {'course': ['python']}), ('taught', {'name': 'X', 'course': {'a': 1}}),
            ('end-session', {'session': 's', 'course': 5}), ('setup', {'course': 'python'}),
            ('setup', {'profile': ['name']}), ('plan-topics', {'topics': 'Generators'}),
            ('plan-topics', {'topics': [{'name': 'Fine'}, {'name': 5}]}), ('plan-topics', {'topics': {'name': 'x'}}),
            ('misconception', {'topic': 'recursion', 'add': 'wrong'}), ('misconception', {'topic': 'recursion', 'add': [1]}),
            ('finish-assessment', {'id': started['id'], 'questions': ['q1']}),
            ('finish-assessment', {'id': started['id'], 'questions': [{'correct': 'true'}]}),
            ('finish-assessment', {'id': started['id'], 'score': True}),
            ('add-cards', {'topic': 'recursion', 'cards': 'front'}), ('taught', {'name': 'Recursion', 'aliases': 5}),
            ('taught', {'name': 'Recursion', 'aliases': 'abc'}), ('seen', {'topics': 'recursion', 'activity': 'demo'}),
            ('seen', {'topics': ['recursion']}), ('taught', {'name': 'Recursion', 'course': '<course id>'}),
            ('grade-card', {'topic': 5, 'card': 'x', 'grade': 'good'}), ('find-topic', {'query': 7}),
        ):
            with self.subTest(operation=operation, request=request):
                self.refused(operation, request)
        self.assertEqual(self.snapshot(), before)

    # 10
    def test_answers_carry_what_the_skills_read(self):
        self.start()
        self.ok('taught', {'name': 'Loops', 'course': 'python'})
        self.ok('taught', {'name': 'Lists', 'course': 'python'})
        status = self.ok('status', {'course': 'python'})
        self.assertEqual(sorted(t['slug'] for t in status['studied']), ['lists', 'loops'])
        self.assertIn('depth', status['studied'][0])
        self.ok('add-cards', {'topic': 'loops', 'cards': [{'front': 'f', 'back': 'b'}]})
        card = self.ok('due-cards', {'course': 'python'})['cards'][0]
        self.ok('grade-card', {'topic': 'loops', 'card': card['id'], 'grade': 'good'})
        due = self.ok('due-cards', {'course': 'python'})
        self.assertEqual((due['total_due'], due['next_due']), (0, '2026-03-11'))
        self.assertEqual(due['topics_without_cards'], ['lists'])
        self.ok('taught', {'name': 'Bonds', 'course': 'finance'})
        started = self.ok('start-assessment', {'topic': 'bonds', 'kind': 'quiz'})
        self.ok('finish-assessment', {'id': started['id'], 'score': 40})
        python = self.ok('dashboard', {'course': 'python'})
        self.assertEqual((python['total_quizzes'], python['average_score']), (0, 0))
        self.assertEqual(self.ok('dashboard', {'course': 'finance'})['total_quizzes'], 1)

    # 11
    def test_links_inside_the_folder_cannot_lead_writes_outside(self):
        self.start()
        outside = self.base / 'outside'
        outside.mkdir()
        (self.db / 'topics').rmdir() if (self.db / 'topics').exists() else None
        (self.db / 'topics').symlink_to(outside)
        self.refused('taught', {'name': 'Loops'})
        self.assertEqual(list(outside.iterdir()), [])

    def test_a_planted_temporary_file_link_is_not_followed(self):
        self.start()
        self.ok('taught', {'name': 'Recursion'})
        target = self.base / 'target.txt'
        target.write_text('keep me')
        cards = self.db / 'cards'
        cards.mkdir()
        (cards / 'recursion.json.tmp').symlink_to(target)
        self.ok('add-cards', {'topic': 'recursion', 'cards': [{'front': 'f', 'back': 'b'}]})
        self.assertEqual(target.read_text(), 'keep me')
        self.assertFalse((cards / 'recursion.json').is_symlink())

    # 12
    def test_retries_do_not_count_twice(self):
        self.start()
        self.ok('taught', {'name': 'Loops'})
        self.ok('add-cards', {'topic': 'loops', 'cards': [{'front': 'f', 'back': 'b'}]})
        card = self.ok('due-cards')['cards'][0]['id']
        self.ok('grade-card', {'topic': 'loops', 'card': card, 'grade': 'good'})
        again = self.ok('grade-card', {'topic': 'loops', 'card': card, 'grade': 'good'})
        self.assertTrue(again['already_recorded'])
        self.assertEqual(self.read('cards/loops.json')['cards'][0]['interval_days'], 2)

    def test_a_result_already_in_the_topic_is_not_applied_again(self):
        self.start()
        self.ok('taught', {'name': 'Loops'})
        started = self.ok('start-assessment', {'topic': 'loops', 'kind': 'quiz'})
        self.ok('finish-assessment', {'id': started['id'], 'score': 90})
        # Simulate a crash after the topic was written but before the quiz record was.
        quiz = next((self.db / 'quizzes').iterdir())
        record = json.loads(quiz.read_text())
        record['completed'] = False
        quiz.write_text(json.dumps(record))
        again = self.ok('finish-assessment', {'id': started['id'], 'score': 90})
        self.assertTrue(again['already_recorded'])
        self.assertEqual(self.read('topics/loops.json')['review_interval_days'], 2)
        self.assertTrue(json.loads(quiz.read_text())['completed'])

    def test_a_second_writer_waits_its_turn(self):
        self.start()
        lock = self.db / '.lock'
        lock.write_text('another session')
        self.assertIn('still running', self.refused('taught', {'name': 'Loops'}))
        self.assertFalse((self.db / 'topics/loops.json').exists())
        old = 1_000_000_000
        os.utime(lock, (old, old))
        self.ok('taught', {'name': 'Loops'})
        self.assertFalse(lock.exists())


class SecondReviewFindings(Findings):
    """Defects found when the rewritten helper was reviewed again."""

    def call_with_argument(self, operation, request):
        env = dict(os.environ, CLAUDE_TEACHER_DB=str(self.db), TEACHER_TODAY=self.today)
        proc = subprocess.run([sys.executable, '-I', '-B', str(SCRIPT), operation, json.dumps(request)],
                              stdin=subprocess.DEVNULL, text=True, capture_output=True, env=env, timeout=30)
        self.assertNotIn('Traceback', proc.stderr)
        return json.loads(proc.stdout)

    def test_the_request_can_be_one_argument(self):
        answer = self.call_with_argument('setup', {'profile': {'name': "O'Brien"}, 'course': {'slug': 'python', 'title': 'Python'}})
        self.assertTrue(answer['ok'], answer)
        self.assertEqual(self.read('student.json')['name'], "O'Brien")
        self.assertTrue(self.call_with_argument('taught', {'name': "Ohm's law", 'course': 'python'})['ok'])
        self.assertEqual(self.read('topics/ohm-s-law.json')['name'], "Ohm's law")

    def test_long_generated_names_stay_usable(self):
        self.start()
        name = 'A very long topic name that keeps going well past the sixty character limit for slugs'
        course = 'a-course-id-that-is-itself-quite-long-indeed-yes'
        self.ok('setup', {'course': {'slug': course, 'title': 'Long'}})
        for this_course in ('python', course):
            slug = self.ok('taught', {'name': name, 'course': this_course})['topic']['slug']
            started = self.ok('start-assessment', {'topic': slug, 'kind': 'quiz'})
            self.ok('finish-assessment', {'id': started['id'], 'score': 90})
            self.assertEqual(self.ok('status', {'course': this_course})['studied_topics'], 1, this_course)

    def test_housekeeping_problems_after_a_save_are_warnings(self):
        self.start()
        self.ok('taught', {'name': 'Loops'})
        for day in range(1, 32):
            (self.db / f'backups/2025-01-{day:02}/inner').mkdir(parents=True)
        stuck = self.db / 'backups/2025-01-01'
        stuck.chmod(0o500)
        self.addCleanup(stuck.chmod, 0o755)
        if os.geteuid() == 0:
            self.skipTest('root can delete anything')
        answer = self.ok('misconception', {'topic': 'loops', 'add': [{'said': 'loops never end'}]})
        self.assertIn('warnings', answer)
        self.assertEqual(len(self.read('topics/loops.json')['misconceptions']), 1)

    def test_topic_files_with_looser_names_from_1x_are_found(self):
        self.write('student.json', {'name': 'Ada'})
        for file_name, name in (('node.js', 'Node.js'), ('binary search', 'Binary search'), ('ψ', 'Psi')):
            self.write(f'topics/{file_name}.json', {'name': name, 'status': 'learned', 'next_review': '2026-03-09'})
        status = self.ok('status')
        self.assertEqual(status['studied_topics'], 3)
        self.assertEqual(self.ok('find-topic', {'query': 'Node.js'})['exact'][0]['slug'], 'node.js')
        self.assertFalse(self.ok('taught', {'name': 'Node.js'})['first_explanation'])
        started = self.ok('start-assessment', {'topic': 'binary search', 'kind': 'quiz'})
        self.ok('finish-assessment', {'id': started['id'], 'score': 90})
        self.assertEqual(sorted(p.name for p in (self.db / 'topics').iterdir()),
                         ['binary search.json', 'node.js.json', 'ψ.json'])
        for bad in ('../student', '.hidden', 'a/b', 'x.tmp'):
            self.refused('start-assessment', {'topic': bad, 'kind': 'quiz'})

    def test_parallel_saves_wait_for_each_other(self):
        self.start()
        env = dict(os.environ, CLAUDE_TEACHER_DB=str(self.db), TEACHER_TODAY=self.today)
        runs = [subprocess.Popen([sys.executable, '-I', '-B', str(SCRIPT), 'taught', json.dumps({'name': f'Topic {n}'})],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
                for n in range(8)]
        answers = [json.loads(run.communicate(timeout=60)[0]) for run in runs]
        self.assertTrue(all(answer['ok'] for answer in answers), answers)
        self.assertEqual(len(list((self.db / 'topics').iterdir())), 8)
        self.assertEqual(len(self.read('dashboard.json')['topics']), 8)
        self.assertFalse((self.db / '.lock').exists())

    def test_a_linked_backups_folder_pauses_saving_with_a_clear_reason(self):
        self.start()
        elsewhere = self.base / 'elsewhere'
        elsewhere.mkdir()
        (self.db / 'backups').symlink_to(elsewhere)
        self.assertIn('replace the link with a normal folder', self.refused('taught', {'name': 'Loops'}))
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_a_lock_held_by_someone_else_is_never_removed(self):
        self.start()
        lock = self.db / '.lock'
        lock.write_text('another-owner')
        self.refused('taught', {'name': 'Loops'})
        self.assertEqual(lock.read_text(), 'another-owner')

    def test_a_topic_saved_without_a_course_keeps_belonging_to_every_course(self):
        self.write('student.json', {'name': 'Ada'})
        self.write('topics/sorting.json', {'name': 'Sorting', 'status': 'learned', 'next_review': '2026-03-09'})
        self.ok('taught', {'name': 'Sorting', 'course': 'python'})
        self.assertNotIn('course', self.read('topics/sorting.json'))
        self.assertEqual(self.ok('status', {'course': 'finance'})['studied_topics'], 1)

    def test_a_misconception_map_keeps_each_entry(self):
        self.write('student.json', {'name': 'Ada'})
        self.write('topics/heaps.json', {'name': 'Heaps', 'status': 'learned',
                                         'misconceptions': {'m1': 'heaps are sorted', 'm2': {'said': 'heaps are trees only'}}})
        found = self.ok('find-topic', {'query': 'Heaps'})['exact'][0]['open_misconceptions']
        self.assertEqual([item['said'] for item in found], ['heaps are sorted', 'heaps are trees only'])

    def test_list_values_where_text_is_expected_are_refused(self):
        self.start()
        self.ok('taught', {'name': 'Loops'})
        started = self.ok('start-assessment', {'topic': 'loops', 'kind': 'quiz'})
        before = self.snapshot()
        for operation, request in (('finish-assessment', {'id': started['id'], 'result': ['passed']}),
                                   ('grade-card', {'topic': 'loops', 'card': 'x', 'grade': ['good']}),
                                   ('start-assessment', {'topic': 'loops', 'kind': ['quiz']}),
                                   ('finish-assessment', {'id': started['id'], 'score': 90, 'depth_shown': ['deep']}),
                                   ('setup', {'profile': {'name': ['a']}}), ('setup', {'profile': {'goals': 'text'}})):
            with self.subTest(operation=operation, request=request):
                self.refused(operation, request)
        self.assertEqual(self.snapshot(), before)


if __name__ == '__main__':
    unittest.main()

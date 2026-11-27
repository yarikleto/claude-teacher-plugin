"""Rules that keep the plugin easy to inspect and safe to install.

Everything a student installs must be readable source. These checks fail the
build when something opaque, networked or command-driven slips in.
"""
import ast
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKIPPED_FOLDERS = {'.git', '__pycache__', 'node_modules', 'results', '.codegraph'}

# The only files that are not plain text. Each needs a reason.
IMAGES = {
    '.claude-plugin/icon.png',  # listing icon; Claude Code accepts PNG or JPEG only. Source: assets/icon.svg
}
CODE_SUFFIXES = {'.py', '.sh', '.jq', '.html', '.js', '.cjs', '.json', '.yml', '.yaml'}
LONGEST_CODE_LINE = 200

# Python that ships to students may import these standard modules and no others.
ALLOWED_IMPORTS = {'datetime', 'json', 'os', 're', 'shutil', 'sys', 'time', 'pathlib'}
# Built-in functions that run text as code, and os functions that start programs.
FORBIDDEN_BUILTINS = {'eval', 'exec', 'compile', '__import__'}
FORBIDDEN_METHOD_PREFIXES = ('system', 'popen', 'spawn', 'fork', 'exec', 'startfile')
SHIPPED_PYTHON = ['scripts/progress.py', 'hooks/lib/json_fallback.py']
FORBIDDEN_SHELL_WORDS = {'curl', 'wget', 'nc', 'ssh', 'scp', 'eval', 'base64', 'sudo', 'rm', 'chmod', 'mv', 'cp'}


def repository_files():
    for path in sorted(ROOT.rglob('*')):
        if path.is_file() and not SKIPPED_FOLDERS & set(path.relative_to(ROOT).parts):
            yield path


def relative(path):
    return path.relative_to(ROOT).as_posix()


class RepositoryRules(unittest.TestCase):
    def test_every_file_is_readable_text_except_listed_images(self):
        for path in repository_files():
            if relative(path) in IMAGES or path.name == '.DS_Store':
                continue
            with self.subTest(file=relative(path)):
                data = path.read_bytes()
                self.assertNotIn(b'\x00', data, 'binary content')
                data.decode('utf-8')

    def test_no_bin_folder_and_no_executables_shipped(self):
        for path in ROOT.rglob('*'):
            if SKIPPED_FOLDERS & set(path.relative_to(ROOT).parts):
                continue
            self.assertNotEqual(path.name, 'bin', relative(path))
            self.assertNotIn(path.suffix, {'.exe', '.dll', '.so', '.dylib', '.pyc', '.wasm', '.jar', '.node'},
                             relative(path))

    def test_code_is_not_minified(self):
        for path in repository_files():
            if path.suffix not in CODE_SUFFIXES:
                continue
            self.assertNotRegex(path.name, r'\.min\.', relative(path))
            for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
                self.assertLessEqual(len(line), LONGEST_CODE_LINE, f'{relative(path)}:{number}')

    def test_shipped_python_uses_only_allowed_modules_and_no_dynamic_code(self):
        for name in SHIPPED_PYTHON:
            tree = ast.parse((ROOT / name).read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                with self.subTest(file=name, line=getattr(node, 'lineno', 0)):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertIn(alias.name.split('.')[0], ALLOWED_IMPORTS)
                    elif isinstance(node, ast.ImportFrom):
                        self.assertIn((node.module or '').split('.')[0], ALLOWED_IMPORTS)
                    elif isinstance(node, ast.Call):
                        if isinstance(node.func, ast.Name):
                            self.assertNotIn(node.func.id, FORBIDDEN_BUILTINS)
                        elif isinstance(node.func, ast.Attribute):
                            self.assertFalse(node.func.attr.startswith(FORBIDDEN_METHOD_PREFIXES), node.func.attr)

    def test_python_shipped_to_students_is_exactly_the_checked_list(self):
        shipped = {relative(p) for p in repository_files() if p.suffix == '.py' and p.parts[-2] != 'tests'}
        self.assertEqual(shipped, set(SHIPPED_PYTHON))

    def test_hook_scripts_run_no_network_or_file_changing_commands(self):
        scripts = sorted((ROOT / 'hooks').rglob('*.sh'))
        self.assertTrue(scripts)
        for path in scripts:
            for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
                code = line.split('#', 1)[0]
                words = set(re.findall(r'[A-Za-z0-9_]+', code))
                self.assertFalse(words & FORBIDDEN_SHELL_WORDS, f'{relative(path)}:{number}: {line.strip()}')
                # A redirect to a file is "> name" or ">> name" at the end of a command.
                # ">/dev/null", "2>&1" and "<placeholder>" text inside a message are not.
                self.assertNotRegex(code, r'(^|[^<\w-])>>?\s*(?!/dev/null|&)["$\w./~]+\s*$',
                                    f'{relative(path)}:{number} writes a file')

    def test_one_hook_is_registered_in_exec_form(self):
        hooks = json.loads((ROOT / 'hooks/hooks.json').read_text())['hooks']
        self.assertEqual(list(hooks), ['SessionStart'])
        handlers = [handler for group in hooks['SessionStart'] for handler in group['hooks']]
        self.assertEqual(len(handlers), 1)
        self.assertEqual(handlers[0]['command'], 'bash')
        self.assertEqual(handlers[0]['args'], ['${CLAUDE_PLUGIN_ROOT}/hooks/session-start.sh'])
        self.assertTrue((ROOT / 'hooks/session-start.sh').is_file())

    def test_no_plugin_file_adds_permissions_or_extra_servers(self):
        for name in ('.mcp.json', '.lsp.json', 'settings.json', 'monitors'):
            self.assertFalse((ROOT / name).exists(), name)
        manifest = json.loads((ROOT / '.claude-plugin/plugin.json').read_text())
        for key in ('mcpServers', 'lspServers', 'monitors', 'channels', 'network', 'userConfig'):
            self.assertNotIn(key, manifest)


class SkillRules(unittest.TestCase):
    def setUp(self):
        self.skills = sorted((ROOT / 'skills').glob('*/SKILL.md'))

    def frontmatter(self, path):
        text = path.read_text(encoding='utf-8')
        self.assertTrue(text.startswith('---\n'), relative(path))
        block = text.split('---\n', 2)[1]
        return dict(line.split(': ', 1) for line in block.splitlines() if ': ' in line)

    def test_students_never_need_to_type_a_command(self):
        for path in self.skills:
            with self.subTest(skill=path.parent.name):
                fields = self.frontmatter(path)
                self.assertEqual(fields.get('name'), path.parent.name)
                self.assertEqual(fields.get('user-invocable'), 'false')
                self.assertNotIn('disable-model-invocation', fields)
                self.assertLessEqual(len(fields['description']), 600)

    def test_only_the_save_skill_grants_a_permission_and_it_is_narrow(self):
        expected = ('Bash(python3 -I -B "${CLAUDE_PLUGIN_ROOT}/scripts/progress.py" *) '
                    'Read(/${CLAUDE_PLUGIN_ROOT}/**)')
        for path in self.skills:
            fields = self.frontmatter(path)
            with self.subTest(skill=path.parent.name):
                if path.parent.name == 'save-progress':
                    self.assertEqual(fields.get('allowed-tools'), expected)
                else:
                    self.assertNotIn('allowed-tools', fields)
                    self.assertIn('load the save-progress skill', path.read_text(encoding='utf-8'))

    def test_no_instruction_sends_the_save_request_on_standard_input(self):
        for path in list(self.skills) + sorted((ROOT / 'references').glob('*.md')) + [ROOT / 'output-styles/tutor.md',
                                                                                     ROOT / 'hooks/session-start.sh']:
            self.assertNotIn('TEACHER_REQUEST', path.read_text(encoding='utf-8'), relative(path))

    def test_instructions_never_send_the_student_to_a_slash_command(self):
        allowed = {
            # Examples of commands from 1.x that the tutor should understand as plain requests.
            'output-styles/tutor.md': ['/claude-teacher:quiz-me'],
        }
        texts = [p for p in repository_files()
                 if p.suffix == '.md' and p.parts[len(ROOT.parts)] in ('skills', 'references', 'output-styles')]
        texts += sorted((ROOT / 'hooks').rglob('*.sh')) + sorted((ROOT / 'hooks/lib').glob('*'))
        for path in texts:
            text = path.read_text(encoding='utf-8')
            for example in allowed.get(relative(path), []):
                text = text.replace(example, '')
            self.assertNotRegex(text, r'/(claude-)?teacher:[a-z]', relative(path))

    def test_skills_do_not_call_the_network_themselves_or_ask_for_age(self):
        for path in self.skills + sorted((ROOT / 'references').glob('*.md')) + [ROOT / 'output-styles/tutor.md']:
            text = path.read_text(encoding='utf-8')
            with self.subTest(file=relative(path)):
                self.assertNotRegex(text, r'\b(curl|wget)\b')
                self.assertNotRegex(text, r'"age"')

    def test_every_skill_in_the_tutor_table_exists_and_none_is_missing(self):
        style = (ROOT / 'output-styles/tutor.md').read_text(encoding='utf-8')
        routed = set(re.findall(r'^\| .+ \| ([a-z][a-z-]+) \|$', style, flags=re.MULTILINE))
        self.assertEqual(routed, {path.parent.name for path in self.skills})

    def test_readme_and_developer_guide_state_the_real_counts(self):
        skill_count = len(self.skills)
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        guide = (ROOT / '.claude/CLAUDE.md').read_text(encoding='utf-8')
        self.assertIn(f'skills-{skill_count}-', readme)
        self.assertIn('hooks-1-', readme)
        self.assertIn(f'{skill_count} skills', guide)

    def test_the_version_has_one_source_and_a_changelog_entry(self):
        version = json.loads((ROOT / '.claude-plugin/plugin.json').read_text())['version']
        marketplace = json.loads((ROOT / '.claude-plugin/marketplace.json').read_text())
        self.assertNotIn('version', marketplace['plugins'][0])
        self.assertIn(f'## {version}', (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8'))

    def test_installs_made_under_the_old_name_are_carried_over(self):
        marketplace = json.loads((ROOT / '.claude-plugin/marketplace.json').read_text())
        plugin = json.loads((ROOT / '.claude-plugin/plugin.json').read_text())
        self.assertEqual(marketplace['renames'], {'claude-teacher': plugin['name']})
        self.assertEqual(marketplace['plugins'][0]['name'], plugin['name'])


if __name__ == '__main__':
    unittest.main()

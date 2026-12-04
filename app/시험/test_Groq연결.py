import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from app.공통 import run_stage, groq실행


def _답(content=None, tool_calls=None):
    return {'choices': [{'message': {'role': 'assistant', 'content': content, 'tool_calls': tool_calls}}]}


class Groq반복시험(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.root = Path(self.folder.name)
        (self.root / '지침').mkdir()
        (self.root / '지침' / '예시.md').write_text('대구 치킨 이야기', encoding='utf-8')

    def tearDown(self):
        self.folder.cleanup()

    def test_도구_요청을_코드가_실행하고_결과를_대화에_붙여_다시_부른다(self):
        보낸것 = []
        답들 = [
            _답(tool_calls=[{'id': 'c1', 'type': 'function', 'function': {
                'name': 'read_repository_file', 'arguments': json.dumps({'relative_path': '지침/예시.md'})}}]),
            _답(content='{"결과": "끝"}'),
        ]

        def 보내기(본문, key, 제한초):
            보낸것.append(json.loads(json.dumps(본문)))
            return 답들.pop(0)

        글 = groq실행.실행('지침', '입력', 'm', 'test-key', ['Read'], self.root, 30, 보내기)
        self.assertEqual(글, '{"결과": "끝"}')
        self.assertEqual(len(보낸것), 2)
        self.assertEqual([t['function']['name'] for t in 보낸것[0]['tools']], ['read_repository_file'])
        도구답 = 보낸것[1]['messages'][-1]
        self.assertEqual((도구답['role'], 도구답['tool_call_id']), ('tool', 'c1'))
        self.assertIn('대구 치킨', 도구답['content'])

    def test_허락_안된_도구와_비밀파일은_실행하지_않는다(self):
        (self.root / '.env').write_text('GROQ_API_KEY=secret', encoding='utf-8')
        _, 실행표 = groq실행.도구목록(['Read'], self.root)
        self.assertIn('허락되지 않은', groq실행.도구_실행(실행표, {'function': {'name': 'list_repository_files', 'arguments': '{}'}}))
        결과 = groq실행.도구_실행(실행표, {'function': {'name': 'read_repository_file', 'arguments': '{"relative_path": ".env"}'}})
        self.assertIn('도구 오류', 결과)
        self.assertNotIn('secret', 결과)

    def test_도구가_없으면_tools를_보내지_않는다(self):
        보낸것 = []
        groq실행.실행('지침', '입력', 'm', 'k', [], self.root, 30, lambda 본문, *a: 보낸것.append(본문) or _답(content='답'))
        self.assertNotIn('tools', 보낸것[0])

    def test_도구를_끝없이_요청하면_멈춘다(self):
        계속 = _답(tool_calls=[{'id': 'c', 'function': {'name': 'list_repository_files', 'arguments': '{"pattern": "지침/*.md"}'}}])
        with self.assertRaisesRegex(ValueError, '멈췄습니다'):
            groq실행.실행('지침', '입력', 'm', 'k', ['Glob'], self.root, 30, lambda *a: 계속)


class 제미나이_예비연결시험(unittest.TestCase):
    config = {'AI_PROVIDER': 'gemini', 'GEMINI_MODEL': 'g', 'GEMINI_API_KEY': 'gk', 'GROQ_MODEL': 'q', 'GROQ_API_KEY': 'qk'}

    def _실행(self, config, 제미나이오류):
        with mock.patch.object(run_stage, '설정_읽기', return_value=config), \
             mock.patch.object(run_stage, '에이전트_읽기', return_value=('지침', [])), \
             mock.patch.object(run_stage, '_제미나이_실행', new_callable=mock.AsyncMock, side_effect=제미나이오류), \
             mock.patch.object(run_stage, '_groq_실행', new_callable=mock.AsyncMock, return_value='groq 결과') as groq:
            return asyncio.run(run_stage.단계_실행('agent.md', '입력')), groq

    def test_제미나이_한도초과면_groq로_넘긴다(self):
        결과, groq = self._실행(self.config, RuntimeError('429 RESOURCE_EXHAUSTED'))
        self.assertEqual(결과, 'groq 결과')
        self.assertEqual(groq.await_args.args[2:4], ('q', 'qk'))

    def test_groq도_실패하면_원래_제미나이_오류를_올려_재시도되게_한다(self):
        with mock.patch.object(run_stage, '설정_읽기', return_value=self.config), \
             mock.patch.object(run_stage, '에이전트_읽기', return_value=('지침', [])), \
             mock.patch.object(run_stage, '_제미나이_실행', new_callable=mock.AsyncMock, side_effect=RuntimeError('429 RESOURCE_EXHAUSTED')), \
             mock.patch.object(run_stage, '_groq_실행', new_callable=mock.AsyncMock, side_effect=groq실행.Groq호출오류(413, 'too large')):
            with self.assertRaisesRegex(RuntimeError, 'RESOURCE_EXHAUSTED') as 잡음:
                asyncio.run(run_stage.단계_실행('agent.md', '입력'))
        self.assertIsInstance(잡음.exception.__cause__, groq실행.Groq호출오류)

    def _예비키_실행(self, 예비키동작):
        async def 제미나이(본문, 입력, model, key, *a):
            if key == 'gk':raise RuntimeError('429 RESOURCE_EXHAUSTED')
            return 예비키동작()
        config = {**self.config, 'GEMINI_API_KEY_2': 'gk2'}
        with mock.patch.object(run_stage, '설정_읽기', return_value=config), \
             mock.patch.object(run_stage, '에이전트_읽기', return_value=('지침', [])), \
             mock.patch.object(run_stage, '_제미나이_실행', side_effect=제미나이) as gemini, \
             mock.patch.object(run_stage, '_groq_실행', new_callable=mock.AsyncMock, return_value='groq 결과') as groq:
            return asyncio.run(run_stage.단계_실행('agent.md', '입력')), gemini, groq

    def test_첫_키가_한도초과면_예비_제미나이_키를_먼저_쓴다(self):
        결과, gemini, groq = self._예비키_실행(lambda: '예비키 결과')
        self.assertEqual(결과, '예비키 결과')
        self.assertEqual([c.args[3] for c in gemini.call_args_list], ['gk', 'gk2'])
        groq.assert_not_awaited()

    def test_예비_키도_실패하면_groq로_넘긴다(self):
        def 실패():raise RuntimeError('429 RESOURCE_EXHAUSTED')
        결과, gemini, groq = self._예비키_실행(실패)
        self.assertEqual(결과, 'groq 결과')
        self.assertEqual(gemini.call_count, 2)

    def test_주_모델이_붐비면_예비_모델로_넘긴다(self):
        async def 제미나이(본문, 입력, model, key, *a):
            if model == 'g':raise RuntimeError('503 UNAVAILABLE')
            return f'{model} 결과'
        config = {**self.config, 'GEMINI_API_KEY_2': 'gk2', 'GEMINI_MODEL_2': 'g2'}
        with mock.patch.object(run_stage, '설정_읽기', return_value=config), \
             mock.patch.object(run_stage, '에이전트_읽기', return_value=('지침', [])), \
             mock.patch.object(run_stage, '_제미나이_실행', side_effect=제미나이) as gemini, \
             mock.patch.object(run_stage, '_groq_실행', new_callable=mock.AsyncMock) as groq:
            결과 = asyncio.run(run_stage.단계_실행('agent.md', '입력'))
        self.assertEqual(결과, 'g2 결과')
        self.assertEqual([c.args[2:4] for c in gemini.call_args_list], [('g', 'gk'), ('g', 'gk2'), ('g2', 'gk')])
        groq.assert_not_awaited()

    def test_키_오류_같은_다른_실패는_넘기지_않는다(self):
        with self.assertRaisesRegex(ValueError, 'API key'):
            self._실행(self.config, ValueError('API key not valid'))

    def test_groq_키가_없으면_예전처럼_제미나이_오류를_올린다(self):
        with self.assertRaisesRegex(RuntimeError, '429'):
            self._실행({**self.config, 'GROQ_API_KEY': ''}, RuntimeError('429 RESOURCE_EXHAUSTED'))

    def test_groq만_고르면_키가_없을때_호출전에_멈춘다(self):
        with self.assertRaisesRegex(ValueError, 'GROQ_API_KEY'):
            self._실행({'AI_PROVIDER': 'groq', 'GROQ_MODEL': 'q'}, None)

    def test_groq_429는_혼잡으로_판정해_재시도된다(self):
        from app.공통.에이전트실행 import 혼잡오류인가
        self.assertTrue(혼잡오류인가(groq실행.Groq호출오류(429, 'rate limit')))
        self.assertFalse(혼잡오류인가(groq실행.Groq호출오류(401, 'invalid key')))


if __name__ == '__main__':
    unittest.main()

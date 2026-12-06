import tseslint from 'typescript-eslint'
import hooks from 'eslint-plugin-react-hooks'

export default [
  { ignores: ['dist/**', '.venv/**', '.pytest_cache/**', 'artifacts/**'] },
  ...tseslint.configs.recommended,
  { files: ['frontend/**/*.tsx'], plugins: { 'react-hooks': hooks }, rules: hooks.configs.recommended.rules },
]

import '@astryxdesign/core/reset.css';
import '@astryxdesign/core/astryx.css';
import 'pretendard/dist/web/variable/pretendardvariable.css';

import {createRoot} from 'react-dom/client';
import {InternationalizationProvider} from '@astryxdesign/core/i18n';
import koKR from '@astryxdesign/core/locales/ko-KR.generated.js';
import {Theme, defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

import App from './App.jsx';

const family = {
  family: 'Pretendard Variable',
  fallbacks: '-apple-system, "Segoe UI", "Malgun Gothic", sans-serif',
};
// neutral 테마에서 글꼴, 글자 크기, 누르는 크기, 입력 테두리 대비를 바꾼다
const theme = defineTheme({
  name: 'minwon',
  extends: neutralTheme,
  tokens: {
    '--size-element-sm': '32px',
    '--size-element-md': '40px',
    '--size-element-lg': '44px',
    '--color-border-emphasized': 'light-dark(#848D99, #6E747D)', // 입력 테두리 3:1 이상
  },
  typography: {
    scale: {base: 15, ratio: 1.2},
    body: family,
    heading: {...family, weights: {1: 'bold', 2: 'bold', 3: 'semibold', 4: 'semibold'}},
  },
});

createRoot(document.getElementById('root')).render(
  <Theme theme={theme} mode="system">
    <InternationalizationProvider locale="ko-KR" messages={{'ko-KR': koKR}}
      overrides={{'ko-KR': {'@astryx.kbd.key.left': '왼쪽 화살표', '@astryx.kbd.key.right': '오른쪽 화살표'}}}>
      <App />
    </InternationalizationProvider>
  </Theme>,
);

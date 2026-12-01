import '@astryxdesign/core/reset.css';
import '@astryxdesign/core/astryx.css';
import 'pretendard/dist/web/variable/pretendardvariable.css';

import {createRoot} from 'react-dom/client';
import {Theme, defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

import App from './App.jsx';

const family = {
  family: 'Pretendard Variable',
  fallbacks: '-apple-system, "Segoe UI", "Malgun Gothic", sans-serif',
};
// neutral 테마에서 글꼴과 크기만 바꾼다
const theme = defineTheme({
  name: 'minwon',
  extends: neutralTheme,
  typography: {
    scale: {base: 15, ratio: 1.2},
    body: family,
    heading: {...family, weights: {1: 'bold', 2: 'bold', 3: 'semibold', 4: 'semibold'}},
  },
});

createRoot(document.getElementById('root')).render(
  <Theme theme={theme} mode="system">
    <App />
  </Theme>,
);
